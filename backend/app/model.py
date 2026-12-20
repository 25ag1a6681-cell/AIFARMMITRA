"""Scratch CNN model loading and cautious prediction abstention."""

import logging
import math
from pathlib import Path
from typing import Any

import torch
from torch import nn

from backend.app.image_validation import image_quality_issue, image_tensor
from backend.app.labels import CLASS_NAMES, UNCERTAIN_EN, UNCERTAIN_TE

logger = logging.getLogger(__name__)


class ConvBlock(nn.Module):
    def __init__(self, in_channels: int, out_channels: int, dropout: float):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2),
            nn.Dropout2d(dropout),
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.layers(inputs)


class ScratchCNN(nn.Module):
    def __init__(self, num_classes: int):
        super().__init__()
        self.features = nn.Sequential(
            ConvBlock(3, 32, 0.05),
            ConvBlock(32, 64, 0.10),
            ConvBlock(64, 128, 0.15),
            ConvBlock(128, 192, 0.20),
            nn.AdaptiveAvgPool2d((1, 1)),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(192, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.35),
            nn.Linear(128, num_classes),
        )

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        return self.classifier(self.features(inputs))


class DiseasePredictor:
    def __init__(self, checkpoint_path: str | Path):
        self.checkpoint_path = Path(checkpoint_path)
        self.model: ScratchCNN | None = None
        self.classes: list[str] = []
        self.confidence_threshold = 1.01
        self.load_error: str | None = None
        self._inference_verified = False
        self._rejection_verified = False

    @property
    def ready(self) -> bool:
        return self.model is not None

    @property
    def classification_ready(self) -> bool:
        return self.ready and self._inference_verified

    @property
    def class_coverage_complete(self) -> bool:
        return self.ready and set(self.classes) == set(CLASS_NAMES)

    @property
    def rejection_ready(self) -> bool:
        return self._rejection_verified

    @property
    def prediction_ready(self) -> bool:
        return self.classification_ready and self.rejection_ready

    def load(self) -> None:
        if not self.checkpoint_path.is_file():
            logger.info("No trained checkpoint at %s; predictions will abstain.", self.checkpoint_path)
            return
        try:
            self._inference_verified = False
            self._rejection_verified = False
            checkpoint: dict[str, Any] = torch.load(
                self.checkpoint_path, map_location="cpu", weights_only=True
            )
            classes = checkpoint.get("classes")
            state_dict = checkpoint.get("model_state_dict")
            threshold = checkpoint.get("confidence_threshold")
            if (
                not isinstance(classes, list)
                or len(classes) < 2
                or len(set(classes)) != len(classes)
                or classes != [name for name in CLASS_NAMES if name in classes]
                or not isinstance(state_dict, dict)
                or not isinstance(threshold, (float, int))
                or not 0 <= threshold <= 1.01
            ):
                raise ValueError(
                    "Checkpoint must contain at least two unique canonical classes "
                    "in project order, model weights, and validation calibration."
                )
            model = ScratchCNN(len(classes))
            model.load_state_dict(state_dict)
            model.eval()
            with torch.inference_mode():
                probe_logits = model(torch.zeros((1, 3, 224, 224)))
            if (
                probe_logits.shape != (1, len(classes))
                or not bool(torch.isfinite(probe_logits).all())
            ):
                raise ValueError("Checkpoint failed the model inference smoke check.")
            self.model = model
            self.classes = classes
            self.confidence_threshold = float(threshold)
            self._inference_verified = True
            self.load_error = None
        except (OSError, RuntimeError, ValueError, TypeError, KeyError) as exc:
            self.model = None
            self._inference_verified = False
            self._rejection_verified = False
            self.load_error = str(exc)
            logger.exception("Could not load model checkpoint %s", self.checkpoint_path)

    def predict(self, image) -> dict[str, Any]:
        if self.model is None:
            return self._uncertain("No reviewed model checkpoint is available.")
        quality_issue = image_quality_issue(image)
        if quality_issue:
            return self._uncertain(quality_issue)
        try:
            with torch.inference_mode():
                logits = self.model(image_tensor(image).unsqueeze(0))
        except RuntimeError:
            self._inference_verified = False
            logger.exception("Model inference failed.")
            return self._uncertain("The model failed while running inference.")
        if (
            logits.shape != (1, len(self.classes))
            or not bool(torch.isfinite(logits).all())
        ):
            self._inference_verified = False
            return self._uncertain("The model returned an invalid inference result.")
        self._inference_verified = True
        if not self.prediction_ready:
            return self._uncertain(
                "Inference works for the checkpoint's supported classes, but no "
                "validated rejection mechanism can safely reject unsupported conditions."
            )

        probabilities = torch.softmax(logits, dim=1)[0]
        entropy = float(
            -(probabilities * torch.log(probabilities.clamp_min(1e-12))).sum().item()
        )
        index = int(probabilities.argmax().item())
        confidence = float(probabilities[index].item())
        if confidence < self.confidence_threshold:
            return self._uncertain(
                "The result did not meet the model's conservative validation threshold.",
                confidence=confidence,
                probabilities=dict(zip(self.classes, probabilities.tolist())),
            )
        if entropy > 0.85 * math.log(len(self.classes)):
            return self._uncertain(
                "The model output was ambiguous across several categories.",
                confidence=confidence,
                probabilities=dict(zip(self.classes, probabilities.tolist())),
            )
        return {
            "status": "prediction",
            "predicted_class": self.classes[index],
            "confidence": confidence,
            "probabilities": dict(zip(self.classes, probabilities.tolist())),
            "uncertainty_reason": None,
        }

    @staticmethod
    def _uncertain(
        reason: str,
        confidence: float | None = None,
        probabilities: dict[str, float] | None = None,
    ) -> dict[str, Any]:
        return {
            "status": "uncertain",
            "predicted_class": None,
            "confidence": confidence,
            "probabilities": probabilities,
            "uncertainty_reason": reason,
            "message_te": UNCERTAIN_TE,
            "message_en": UNCERTAIN_EN,
        }
