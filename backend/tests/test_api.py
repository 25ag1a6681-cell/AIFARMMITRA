from datetime import datetime, timezone
from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
import pytest
import torch

from backend.app.database import Treatment
from backend.app.main import configured_frontend_origins, create_app
from backend.app.model import ScratchCNN


@pytest.fixture
def client(tmp_path):
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        model_path=tmp_path / "missing-checkpoint.pt",
        max_upload_bytes=1024 * 1024,
    )
    with TestClient(app) as test_client:
        yield test_client


def image_bytes() -> bytes:
    image = Image.new("RGB", (160, 160), "white")
    for x in range(0, 160, 16):
        for y in range(0, 160, 16):
            if (x + y) % 32 == 0:
                for px in range(x, min(x + 8, 160)):
                    for py in range(y, min(y + 8, 160)):
                        image.putpixel((px, py), (20, 140, 50))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_health_reports_database_and_missing_model(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["database_ready"] is True
    assert response.json()["model_ready"] is False
    assert response.json()["classification_ready"] is False
    assert response.json()["class_coverage_complete"] is False
    assert response.json()["rejection_ready"] is False
    assert response.json()["prediction_ready"] is False
    assert response.json()["supported_classes"] == []
    assert len(response.json()["unsupported_classes"]) == 9


def test_health_lists_classes_in_partial_model(tmp_path):
    checkpoint_path = tmp_path / "subset.pt"
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    torch.save(
        {
            "classes": classes,
            "model_state_dict": ScratchCNN(len(classes)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'subset.db').as_posix()}",
        model_path=checkpoint_path,
    )
    with TestClient(app) as test_client:
        health = test_client.get("/api/health").json()

    assert health["model_ready"] is True
    assert health["classification_ready"] is True
    assert health["class_coverage_complete"] is False
    assert health["rejection_ready"] is False
    assert health["prediction_ready"] is False
    assert health["supported_classes"] == classes
    assert health["unsupported_classes"] == [
        "Healthy Paddy",
        "Sheath Blight",
        "Nutrient Deficiency",
        "Insect Damage",
        "Water or Environmental Stress",
        "Unknown or Other",
    ]


def test_frontend_origins_support_multiple_explicit_origins(monkeypatch):
    monkeypatch.setenv(
        "FRONTEND_ORIGINS",
        "https://app.example, https://localhost,https://app.example/",
    )
    assert configured_frontend_origins() == ["https://app.example", "https://localhost"]


def test_frontend_origins_reject_wildcard(monkeypatch):
    monkeypatch.setenv("FRONTEND_ORIGINS", "*")
    with pytest.raises(ValueError, match="wildcard CORS is disabled"):
        configured_frontend_origins()


def test_app_serves_built_frontend_when_configured(tmp_path, monkeypatch):
    frontend_dist = tmp_path / "dist"
    frontend_dist.mkdir()
    (frontend_dist / "index.html").write_text("<main>AI FARM MITRA</main>")
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(frontend_dist))
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'static.db').as_posix()}",
        model_path=tmp_path / "missing-checkpoint.pt",
    )
    with TestClient(app) as test_client:
        response = test_client.get("/")
    assert response.status_code == 200
    assert "AI FARM MITRA" in response.text


def test_partial_model_upload_abstains_instead_of_returning_a_disease_label(tmp_path):
    checkpoint_path = tmp_path / "subset.pt"
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    torch.save(
        {
            "classes": classes,
            "model_state_dict": ScratchCNN(len(classes)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    app = create_app(
        database_url=f"sqlite:///{(tmp_path / 'subset-upload.db').as_posix()}",
        model_path=checkpoint_path,
    )
    with TestClient(app) as test_client:
        response = test_client.post(
            "/api/predict",
            files={"file": ("leaf.png", image_bytes(), "image/png")},
        )

    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "uncertain"
    assert result["predicted_class"] is None
    assert result["confidence"] is None
    assert result["classification_ready"] is True
    assert result["class_coverage_complete"] is False
    assert result["rejection_ready"] is False
    assert result["prediction_ready"] is False
    assert "no validated rejection mechanism" in result["uncertainty_reason"]


def test_upload_without_trained_model_is_uncertain_and_retrievable(client):
    response = client.post(
        "/api/predict",
        files={"file": ("leaf.png", image_bytes(), "image/png")},
    )
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "uncertain"
    assert result["predicted_class"] is None
    assert result["classification_ready"] is False
    assert result["class_coverage_complete"] is False
    assert result["rejection_ready"] is False
    assert result["prediction_ready"] is False
    assert result["supported_classes"] == []
    assert len(result["unsupported_classes"]) == 9
    assert result["prediction_id"]
    saved = client.get(f"/api/predictions/{result['prediction_id']}")
    assert saved.status_code == 200
    assert saved.json()["status"] == "uncertain"


@pytest.mark.parametrize(
    ("name", "content", "expected_status"),
    [
        ("bad.png", b"not an image", 400),
        ("large.png", None, 413),
    ],
)
def test_rejects_invalid_or_oversized_upload(client, name, content, expected_status):
    if content is None:
        content = b"x" * (1024 * 1024 + 1)
    response = client.post(
        "/api/predict", files={"file": (name, content, "image/png")}
    )
    assert response.status_code == expected_status


def test_rejects_excessive_request_body_before_parsing_multipart(client):
    response = client.post(
        "/api/predict",
        files={"file": ("large.png", b"x" * (2 * 1024 * 1024), "image/png")},
    )
    assert response.status_code == 413
    assert response.json()["detail"] == (
        "Image request body exceeds the upload size limit."
    )


def test_treatment_lookup_returns_safe_fallback_and_hides_unverified_rows(client):
    response = client.get("/api/treatments", params={"disease": "Rice Blast"})
    assert response.status_code == 200
    body = response.json()
    assert body["verified"] is False
    assert body["treatments"] == []
    assert "consult your local agricultural officer" in body["message"]

    session_factory = client.app.state.session_factory
    with session_factory() as session:
        session.add(
            Treatment(
                disease_name="Rice Blast",
                crop_applicability="Paddy",
                product_name="Unverified product",
                official_source="unverified",
                expert_verified=False,
            )
        )
        session.add(
            Treatment(
                disease_name="Rice Blast",
                crop_applicability="Paddy",
                product_name="Unverified source",
                official_source="   ",
                expert_verified=True,
                verification_date=datetime.now(timezone.utc),
            )
        )
        session.commit()
    assert client.get("/api/treatments", params={"disease": "Rice Blast"}).json()["treatments"] == []


def test_rejects_unknown_treatment_category(client):
    response = client.get("/api/treatments", params={"disease": "Unknown pesticide"})
    assert response.status_code == 422


def test_rejects_malformed_prediction_identifier(client):
    response = client.get("/api/predictions/not-a-uuid")
    assert response.status_code == 400
