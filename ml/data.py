"""Dataset loading, image transforms, and classification metrics."""

from pathlib import Path
import random

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageOps
from torch.utils.data import Dataset

from backend.app.image_validation import image_tensor
from backend.app.labels import CLASS_NAMES


class PaddyDataset(Dataset):
    def __init__(self, root: Path, classes: list[str], augment: bool = False):
        self.root = root
        self.classes = classes
        self.class_to_index = {name: index for index, name in enumerate(classes)}
        self.augment = augment
        self.samples = [
            (path, self.class_to_index[class_name])
            for class_name in classes
            for path in sorted((root / class_name).glob("*"))
            if path.is_file()
        ]
        if not self.samples:
            raise ValueError(f"No images found under {root}.")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int):
        path, label = self.samples[index]
        with Image.open(path) as opened:
            image = opened.convert("RGB")
        if self.augment:
            if random.random() < 0.5:
                image = ImageOps.mirror(image)
            if random.random() < 0.15:
                image = ImageOps.flip(image)
            if random.random() < 0.4:
                image = image.rotate(random.uniform(-12, 12), resample=Image.Resampling.BILINEAR)
            if random.random() < 0.4:
                image = ImageEnhance.Color(image).enhance(random.uniform(0.85, 1.15))
            if random.random() < 0.4:
                image = ImageEnhance.Brightness(image).enhance(random.uniform(0.85, 1.15))
        return image_tensor(image), torch.tensor(label, dtype=torch.long)


def class_names_from_split(root: Path) -> list[str]:
    train_root = root / "train"
    if not train_root.is_dir():
        raise ValueError(f"Missing required split directory: {train_root}")
    found_classes = {path.name for path in train_root.iterdir() if path.is_dir()}
    unexpected = found_classes - set(CLASS_NAMES)
    classes = [name for name in CLASS_NAMES if name in found_classes]
    if unexpected or len(classes) < 2:
        details = []
        if unexpected:
            details.append("unexpected: " + ", ".join(sorted(unexpected)))
        if len(classes) < 2:
            details.append("at least two canonical classes are required")
        raise ValueError(
            "Training data must contain a subset of at least two canonical classes ("
            + "; ".join(details)
            + ")."
        )
    for split in ("val", "test"):
        split_root = root / split
        if not split_root.is_dir():
            raise ValueError(f"Missing required split directory: {split_root}")
        missing = [name for name in classes if not list((split_root / name).glob("*"))]
        if missing:
            raise ValueError(f"Classes missing images in {split}: {', '.join(missing)}")
    missing_train = [name for name in classes if not list((train_root / name).glob("*"))]
    if missing_train:
        raise ValueError(f"Classes missing images in train: {', '.join(missing_train)}")
    return classes


def calculate_metrics(targets: list[int], predictions: list[int], classes: list[str]) -> dict:
    count = len(classes)
    matrix = [[0 for _ in range(count)] for _ in range(count)]
    for target, predicted in zip(targets, predictions):
        matrix[target][predicted] += 1
    per_class = {}
    for index, class_name in enumerate(classes):
        true_positive = matrix[index][index]
        false_positive = sum(matrix[row][index] for row in range(count) if row != index)
        false_negative = sum(matrix[index][col] for col in range(count) if col != index)
        precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0
        recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        per_class[class_name] = {
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "false_positives": false_positive,
            "false_negatives": false_negative,
            "support": sum(matrix[index]),
        }
    accuracy = sum(matrix[index][index] for index in range(count)) / max(1, len(targets))
    return {
        "samples": len(targets),
        "accuracy": accuracy,
        "macro_precision": sum(item["precision"] for item in per_class.values()) / count,
        "macro_recall": sum(item["recall"] for item in per_class.values()) / count,
        "macro_f1": sum(item["f1"] for item in per_class.values()) / count,
        "classes": classes,
        "confusion_matrix": matrix,
        "per_class": per_class,
    }


def choose_abstention_threshold(confidences: list[float], correct: list[bool]) -> float:
    """Choose the lowest validation threshold reaching 90% precision; else abstain."""
    candidates = sorted(set(confidences), reverse=True)
    best_threshold = 1.01
    best_coverage = 0
    for threshold in candidates:
        accepted = [is_correct for score, is_correct in zip(confidences, correct) if score >= threshold]
        precision = sum(accepted) / len(accepted)
        if precision >= 0.90 and len(accepted) > best_coverage:
            best_threshold = threshold
            best_coverage = len(accepted)
    return best_threshold
