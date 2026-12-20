"""Evaluate a trained checkpoint on the held-out test split."""

import argparse
import json
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from backend.app.model import ScratchCNN
from ml.data import PaddyDataset, calculate_metrics, class_names_from_split


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("datasets/split"))
    parser.add_argument("--checkpoint", type=Path, default=Path("models/best.pt"))
    parser.add_argument("--output", type=Path, default=Path("reports/evaluation.json"))
    args = parser.parse_args()
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    classes = checkpoint["classes"]
    if classes != class_names_from_split(args.data):
        parser.error("Checkpoint classes do not match the dataset split.")
    model = ScratchCNN(len(classes))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    loader = DataLoader(PaddyDataset(args.data / "test", classes), batch_size=16)
    loss_fn = nn.CrossEntropyLoss()
    targets, predictions = [], []
    loss_total = 0.0
    with torch.inference_mode():
        for inputs, labels in loader:
            logits = model(inputs)
            loss_total += loss_fn(logits, labels).item() * labels.size(0)
            predictions.extend(logits.argmax(dim=1).tolist())
            targets.extend(labels.tolist())
    metrics = calculate_metrics(targets, predictions, classes)
    metrics["loss"] = loss_total / max(1, len(loader.dataset))
    report = {
        **metrics,
        "training_samples": checkpoint.get("training_samples"),
        "training_config": checkpoint.get("training_config"),
        "validation_metrics": checkpoint.get("validation_metrics"),
        "training_history": checkpoint.get("history"),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"Saved test metrics to {args.output}")


if __name__ == "__main__":
    main()
