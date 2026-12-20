"""Report metrics and a conservative abstention threshold on the validation split."""

import argparse
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from backend.app.model import ScratchCNN
from ml.data import PaddyDataset, calculate_metrics, class_names_from_split, choose_abstention_threshold


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("datasets/split"))
    parser.add_argument("--checkpoint", type=Path, default=Path("models/best.pt"))
    args = parser.parse_args()
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=True)
    classes = checkpoint["classes"]
    if classes != class_names_from_split(args.data):
        parser.error("Checkpoint classes do not match the dataset split.")
    model = ScratchCNN(len(classes))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()
    loader = DataLoader(PaddyDataset(args.data / "val", classes), batch_size=16)
    targets, predictions, scores, correct = [], [], [], []
    with torch.inference_mode():
        for inputs, labels in loader:
            probabilities = torch.softmax(model(inputs), dim=1)
            confidence, predicted = probabilities.max(dim=1)
            targets.extend(labels.tolist())
            predictions.extend(predicted.tolist())
            scores.extend(confidence.tolist())
            correct.extend((predicted == labels).tolist())
    metrics = calculate_metrics(targets, predictions, classes)
    threshold = choose_abstention_threshold(scores, correct)
    for key, value in metrics.items():
        print(f"{key}: {value}")
    print(f"conservative_abstention_threshold: {threshold:.4f}")
    if threshold > 1:
        print("No validation threshold reached 90% precision; predictions should abstain.")


if __name__ == "__main__":
    main()
