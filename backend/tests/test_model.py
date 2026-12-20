import torch
from PIL import Image

from backend.app.labels import CLASS_NAMES
from backend.app.model import DiseasePredictor, ScratchCNN


def test_predictor_loads_a_canonical_class_subset(tmp_path):
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    checkpoint_path = tmp_path / "subset.pt"
    torch.save(
        {
            "classes": classes,
            "model_state_dict": ScratchCNN(len(classes)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )

    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    assert predictor.ready is True
    assert predictor.classification_ready is True
    assert predictor.class_coverage_complete is False
    assert predictor.rejection_ready is False
    assert predictor.prediction_ready is False
    assert predictor.classes == classes
    assert predictor.load_error is None


def test_full_canonical_checkpoint_is_classification_ready(tmp_path):
    checkpoint_path = tmp_path / "full.pt"
    torch.save(
        {
            "classes": list(CLASS_NAMES),
            "model_state_dict": ScratchCNN(len(CLASS_NAMES)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    assert predictor.ready is True
    assert predictor.classification_ready is True
    assert predictor.class_coverage_complete is True
    assert predictor.rejection_ready is False
    assert predictor.prediction_ready is False


def test_partial_model_abstains_instead_of_guessing_an_unsupported_class(tmp_path):
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    checkpoint_path = tmp_path / "partial.pt"
    torch.save(
        {
            "classes": classes,
            "model_state_dict": ScratchCNN(len(classes)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    image = Image.new("RGB", (160, 160), (245, 245, 245))
    for x in range(0, 160, 16):
        for y in range(0, 160, 16):
            if (x + y) % 32 == 0:
                for px in range(x, min(x + 8, 160)):
                    for py in range(y, min(y + 8, 160)):
                        image.putpixel((px, py), (20, 140, 50))

    result = predictor.predict(image)

    assert result["status"] == "uncertain"
    assert result["predicted_class"] is None
    assert result["confidence"] is None
    assert predictor.classification_ready is True
    assert predictor.class_coverage_complete is False
    assert predictor.rejection_ready is False
    assert predictor.prediction_ready is False
    assert "no validated rejection mechanism" in result["uncertainty_reason"]


def test_predictor_rejects_noncanonical_checkpoint_classes(tmp_path):
    checkpoint_path = tmp_path / "invalid.pt"
    torch.save(
        {
            "classes": ["Rice Blast", "Unverified Label"],
            "model_state_dict": {},
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )

    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    assert predictor.ready is False
    assert predictor.load_error is not None
    assert "canonical classes" in predictor.load_error


def test_non_finite_model_smoke_output_does_not_mark_classification_ready(tmp_path):
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    model = ScratchCNN(len(classes))
    with torch.no_grad():
        next(model.parameters()).fill_(float("nan"))
    checkpoint_path = tmp_path / "non-finite.pt"
    torch.save(
        {
            "classes": classes,
            "model_state_dict": model.state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    assert predictor.ready is False
    assert predictor.classification_ready is False
    assert predictor.load_error == "Checkpoint failed the model inference smoke check."


def test_runtime_inference_failure_clears_classification_readiness(tmp_path):
    classes = ["Rice Blast", "Brown Spot", "Bacterial Leaf Blight"]
    checkpoint_path = tmp_path / "runtime-failure.pt"
    torch.save(
        {
            "classes": classes,
            "model_state_dict": ScratchCNN(len(classes)).state_dict(),
            "confidence_threshold": 0.5,
        },
        checkpoint_path,
    )
    predictor = DiseasePredictor(checkpoint_path)
    predictor.load()

    def fail_inference(_inputs):
        raise RuntimeError("forced inference failure")

    predictor.model.forward = fail_inference
    image = Image.new("RGB", (160, 160), (245, 245, 245))
    for x in range(0, 160, 16):
        for y in range(0, 160, 16):
            if (x + y) % 32 == 0:
                for px in range(x, min(x + 8, 160)):
                    for py in range(y, min(y + 8, 160)):
                        image.putpixel((px, py), (20, 140, 50))

    result = predictor.predict(image)

    assert result["status"] == "uncertain"
    assert result["uncertainty_reason"] == "The model failed while running inference."
    assert predictor.classification_ready is False
    assert predictor.prediction_ready is False
