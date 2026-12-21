"""FastAPI application for AI FARM MITRA."""

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from typing import Any
from uuid import UUID

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.database import (
    build_engine,
    create_session_factory,
    find_prediction,
    initialize_database,
    save_prediction,
    verified_treatments,
)
from backend.app.image_validation import InvalidImage, decode_image
from backend.app.labels import (
    CLASS_NAMES,
    TREATMENT_UNAVAILABLE,
    TELUGU_LABELS,
    UNCERTAIN_EN,
    UNCERTAIN_TE,
)
from backend.app.model import DiseasePredictor

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger(__name__)


def configured_frontend_origins() -> list[str]:
    configured = os.getenv("FRONTEND_ORIGINS")
    if configured is None:
        configured = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    origins = list(dict.fromkeys(
        origin.strip().rstrip("/")
        for origin in configured.split(",")
        if origin.strip()
    ))
    if "*" in origins:
        raise ValueError("Configure explicit frontend origins; wildcard CORS is disabled.")
    return origins


class RequestBodyTooLarge(Exception):
    pass


class RequestBodyLimitMiddleware:
    def __init__(self, app, max_body_bytes: int):
        self.app = app
        self.max_body_bytes = max_body_bytes + 64 * 1024

    async def __call__(self, scope, receive, send):
        if (
            scope["type"] != "http"
            or scope["method"] != "POST"
            or scope["path"] != "/api/predict"
        ):
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        content_length = headers.get(b"content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.max_body_bytes:
                    response = JSONResponse(
                        status_code=413,
                        content={"detail": "Image request body exceeds the upload size limit."},
                    )
                    await response(scope, receive, send)
                    return
            except ValueError:
                pass

        received_bytes = 0

        async def receive_with_limit():
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request":
                received_bytes += len(message.get("body", b""))
                if received_bytes > self.max_body_bytes:
                    raise RequestBodyTooLarge
            return message

        try:
            await self.app(scope, receive_with_limit, send)
        except RequestBodyTooLarge:
            response = JSONResponse(
                status_code=413,
                content={"detail": "Image request body exceeds the upload size limit."},
            )
            await response(scope, receive, send)


def create_app(
    database_url: str | None = None,
    model_path: str | Path | None = None,
    max_upload_bytes: int | None = None,
) -> FastAPI:
    db_url = database_url or os.getenv(
        "DATABASE_URL", "sqlite:///./data/ai_farm_mitra.db"
    )
    checkpoint_path = model_path or os.getenv("MODEL_PATH", "models/best.pt")
    upload_limit = (
        max_upload_bytes
        if max_upload_bytes is not None
        else int(os.getenv("MAX_UPLOAD_BYTES", "10485760"))
    )
    if upload_limit < 1:
        raise ValueError("MAX_UPLOAD_BYTES must be positive.")
    engine = build_engine(db_url)
    session_factory = create_session_factory(engine)
    predictor = DiseasePredictor(checkpoint_path)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        initialize_database(engine)
        predictor.load()
        yield
        engine.dispose()

    app = FastAPI(
        title="AI FARM MITRA API",
        description="Cautious paddy-leaf screening and verified treatment lookup.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.predictor = predictor
    app.state.max_upload_bytes = upload_limit

    app.add_middleware(
        CORSMiddleware,
        allow_origins=configured_frontend_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )
    app.add_middleware(RequestBodyLimitMiddleware, max_body_bytes=upload_limit)

    def get_session(request: Request):
        session: Session = request.app.state.session_factory()
        try:
            yield session
        finally:
            session.close()

    @app.get("/api/health")
    def health(request: Request) -> dict[str, Any]:
        database_ok = False
        try:
            with request.app.state.engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_ok = True
        except Exception as exc:
            logger.exception("Database health check failed")
            raise HTTPException(status_code=503, detail="Database is unavailable.") from exc
        model = request.app.state.predictor
        supported_classes = list(model.classes)
        unsupported_classes = [
            name for name in CLASS_NAMES if name not in model.classes
        ]
        classification_ready = model.classification_ready
        class_coverage_complete = model.class_coverage_complete
        rejection_ready = model.rejection_ready
        prediction_ready = model.prediction_ready
        return {
            "status": "ok" if prediction_ready else "degraded",
            "database_ready": database_ok,
            "model_ready": model.ready,
            "classification_ready": classification_ready,
            "class_coverage_complete": class_coverage_complete,
            "rejection_ready": rejection_ready,
            "prediction_ready": prediction_ready,
            "supported_classes": supported_classes,
            "unsupported_classes": unsupported_classes,
            "message": (
                "The model can run inference for its supported classes, but predictions "
                "are disabled because no validated rejection mechanism is available."
                if classification_ready and not prediction_ready
                else (
                    "Service is ready for image screening."
                    if prediction_ready
                    else (
                        "A model checkpoint is loaded, but inference has not been verified."
                        if model.ready
                        else "No trained model is available; predictions will be uncertain."
                    )
                )
            ),
        }

    @app.post("/api/predict")
    async def predict(
        request: Request,
        file: UploadFile = File(...),
        session: Session = Depends(get_session),
    ) -> dict[str, Any]:
        data = bytearray()
        try:
            while True:
                chunk = await file.read(64 * 1024)
                if not chunk:
                    break
                data.extend(chunk)
                if len(data) > request.app.state.max_upload_bytes:
                    raise HTTPException(
                        status_code=413, detail="Image exceeds the upload size limit."
                    )
            image = decode_image(bytes(data))
        except InvalidImage as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            await file.close()

        result = await run_in_threadpool(request.app.state.predictor.predict, image)
        record = await run_in_threadpool(save_prediction, session, result)
        supported_classes = list(request.app.state.predictor.classes)
        unsupported_classes = [
            name for name in CLASS_NAMES if name not in supported_classes
        ]
        return {
            "prediction_id": record.id,
            "status": result["status"],
            "predicted_class": result["predicted_class"],
            "label_te": TELUGU_LABELS.get(result["predicted_class"], None),
            "confidence": result["confidence"],
            "probabilities": result["probabilities"],
            "uncertainty_reason": result["uncertainty_reason"],
            "message_te": result.get("message_te", "ఇది ప్రాథమిక స్క్రీనింగ్ ఫలితం మాత్రమే; నిపుణుడిని సంప్రదించండి."),
            "message_en": result.get("message_en", "This is a screening result only; consult an expert."),
            "disclaimer": "Screening aid only; not a confirmed diagnosis.",
            "classification_ready": request.app.state.predictor.classification_ready,
            "class_coverage_complete": request.app.state.predictor.class_coverage_complete,
            "rejection_ready": request.app.state.predictor.rejection_ready,
            "prediction_ready": request.app.state.predictor.prediction_ready,
            "supported_classes": supported_classes,
            "unsupported_classes": unsupported_classes,
        }

    @app.get("/api/predictions/{prediction_id}")
    def get_prediction(
        prediction_id: str, session: Session = Depends(get_session)
    ) -> dict[str, Any]:
        try:
            parsed_id = str(UUID(prediction_id))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid prediction ID.") from exc
        record = find_prediction(session, parsed_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Prediction not found.")
        return {
            "prediction_id": record.id,
            "status": record.status,
            "predicted_class": record.predicted_class,
            "label_te": TELUGU_LABELS.get(record.predicted_class),
            "confidence": record.confidence,
            "probabilities": record.probabilities,
            "uncertainty_reason": record.uncertainty_reason,
            "message_te": UNCERTAIN_TE if record.status == "uncertain" else None,
            "message_en": UNCERTAIN_EN if record.status == "uncertain" else None,
            "disclaimer": "Screening aid only; not a confirmed diagnosis.",
        }

    @app.get("/api/treatments")
    def treatments(
        disease: str, session: Session = Depends(get_session)
    ) -> dict[str, Any]:
        if disease not in CLASS_NAMES:
            raise HTTPException(status_code=422, detail="Unsupported disease category.")
        records = verified_treatments(session, disease)
        if not records:
            return {
                "disease": disease,
                "verified": False,
                "message": TREATMENT_UNAVAILABLE,
                "treatments": [],
            }
        return {
            "disease": disease,
            "verified": True,
            "message": None,
            "treatments": [
                {
                    "disease_name": record.disease_name,
                    "crop_applicability": record.crop_applicability,
                    "product_name": record.product_name,
                    "active_ingredient": record.active_ingredient,
                    "formulation_concentration": record.formulation_concentration,
                    "verified_dosage": record.verified_dosage,
                    "application_method": record.application_method,
                    "application_timing": record.application_timing,
                    "safety_precautions": record.safety_precautions,
                    "pre_harvest_interval": record.pre_harvest_interval,
                    "official_source": record.official_source,
                    "verification_date": (
                        record.verification_date.isoformat()
                        if record.verification_date
                        else None
                    ),
                }
                for record in records
            ],
        }

    frontend_dist = Path(
        os.getenv("FRONTEND_DIST_DIR", "frontend/dist")
    ).resolve()
    if (frontend_dist / "index.html").is_file():
        app.mount(
            "/",
            StaticFiles(directory=str(frontend_dist), html=True),
            name="frontend",
        )

    return app


app = create_app()
