"""Train the custom CNN from scratch on a prepared dataset."""

import argparse
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from backend.app.model import ScratchCNN
from ml.data import PaddyDataset, calculate_metrics, class_names_from_split, choose_abstention_threshold


def run_epoch(model, loader, loss_fn, device, optimizer=None):
    training = optimizer is not None
    model.train(training)
    loss_total = 0.0
    targets, predictions, confidences, correct = [], [], [], []
    for inputs, labels in loader:
        inputs, labels = inputs.to(device), labels.to(device)
        if training:
            optimizer.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(training):
            logits = model(inputs)
            loss = loss_fn(logits, labels)
            if training:
                loss.backward()
                optimizer.step()
        probabilities = torch.softmax(logits.detach(), dim=1)
        scores, predicted = probabilities.max(dim=1)
        targets.extend(labels.cpu().tolist())
        predictions.extend(predicted.cpu().tolist())
        confidences.extend(scores.cpu().tolist())
        correct.extend((predicted == labels).cpu().tolist())
        loss_total += loss.item() * labels.size(0)
    metrics = calculate_metrics(targets, predictions, loader.dataset.classes)
    metrics["loss"] = loss_total / max(1, len(loader.dataset))
    metrics["confidences"] = confidences
    metrics["correct"] = correct
    return metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("datasets/split"))
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--learning-rate", type=float, default=0.0005)
    parser.add_argument("--output", type=Path, default=Path("models/best.pt"))
    args = parser.parse_args()
    if args.epochs < 1 or args.batch_size < 1 or args.learning_rate <= 0:
        parser.error("epochs, batch-size, and learning-rate must be positive.")

    torch.manual_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    classes = class_names_from_split(args.data)
    train_set = PaddyDataset(args.data / "train", classes, augment=True)
    val_set = PaddyDataset(args.data / "val", classes)
    train_loader = DataLoader(train_set, batch_size=args.batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_set, batch_size=args.batch_size, shuffle=False, num_workers=0)
    model = ScratchCNN(len(classes)).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss()
    best_accuracy = -1.0
    best_state = None
    best_validation = None
    history = []

    print(f"Training from scratch on {device}; {len(train_set)} train / {len(val_set)} validation images.")
    for epoch in range(1, args.epochs + 1):
        train_metrics = run_epoch(model, train_loader, loss_fn, device, optimizer)
        val_metrics = run_epoch(model, val_loader, loss_fn, device)
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_metrics["loss"],
                "train_accuracy": train_metrics["accuracy"],
                "validation_loss": val_metrics["loss"],
                "validation_accuracy": val_metrics["accuracy"],
            }
        )
        print(
            f"epoch={epoch}/{args.epochs} "
            f"train_loss={train_metrics['loss']:.4f} "
            f"val_loss={val_metrics['loss']:.4f} "
            f"val_accuracy={val_metrics['accuracy']:.4f}"
        )
        if val_metrics["accuracy"] > best_accuracy:
            best_accuracy = val_metrics["accuracy"]
            best_validation = val_metrics
            best_state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}

    if best_state is None or best_validation is None:
        raise RuntimeError("Training completed without a validation checkpoint.")
    threshold = choose_abstention_threshold(
        best_validation["confidences"], best_validation["correct"]
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state_dict": best_state,
            "classes": classes,
            "confidence_threshold": threshold,
            "validation_metrics": {
                key: value
                for key, value in best_validation.items()
                if key not in {"confidences", "correct"}
            },
            "training_samples": len(train_set),
            "training_config": {
                "device": str(device),
                "epochs": args.epochs,
                "batch_size": args.batch_size,
                "learning_rate": args.learning_rate,
                "seed": 42,
            },
            "history": history,
        },
        args.output,
    )
    print(f"Saved best validation checkpoint to {args.output}; abstention threshold={threshold:.4f}")
    if threshold > 1:
        print("No validation threshold reached 90% precision; inference will abstain for all images.")


if __name__ == "__main__":
    main()
