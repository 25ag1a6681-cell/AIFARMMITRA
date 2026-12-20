"""Validate, deduplicate, and split a user-provided class-folder dataset."""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from pathlib import Path
import random
import shutil

from PIL import Image, UnidentifiedImageError

from backend.app.labels import CLASS_NAMES
from ml.labels import map_class

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
SPLIT_RATIOS = {"train": 0.70, "val": 0.15, "test": 0.15}


def load_metadata(path: Path | None) -> dict[str, str]:
    if path is None:
        raise ValueError("Group metadata is required for leakage-resistant splits.")
    with path.open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not {"filename", "group_id"}.issubset(reader.fieldnames or []):
            raise ValueError("Metadata CSV must contain filename and group_id columns.")
        metadata = {}
        for row in reader:
            filename = (row.get("filename") or "").strip().replace("\\", "/")
            group_id = (row.get("group_id") or "").strip()
            if not filename or not group_id:
                raise ValueError("Every metadata row must include filename and group_id.")
            if filename in metadata and metadata[filename] != group_id:
                raise ValueError(f"Conflicting group_id values for {filename}.")
            metadata[filename] = group_id
        return metadata


def read_samples(source: Path, metadata: dict[str, str]):
    records = []
    seen_hashes: dict[str, str] = {}
    conflicting_hashes: set[str] = set()
    skipped = 0
    unknown_classes = []
    for folder in sorted(path for path in source.iterdir() if path.is_dir()):
        class_name = map_class(folder.name)
        if class_name is None:
            unknown_classes.append(folder.name)
            continue
        for path in sorted(folder.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            try:
                digest_builder = hashlib.sha256()
                with path.open("rb") as image_file:
                    for block in iter(lambda: image_file.read(1024 * 1024), b""):
                        digest_builder.update(block)
                digest = digest_builder.hexdigest()
                if digest in seen_hashes:
                    skipped += 1
                    if seen_hashes[digest] != class_name:
                        conflicting_hashes.add(digest)
                    continue
                with Image.open(path) as image:
                    image.verify()
            except (
                OSError,
                UnidentifiedImageError,
                ValueError,
                Image.DecompressionBombError,
                Image.DecompressionBombWarning,
            ):
                skipped += 1
                continue
            seen_hashes[digest] = class_name
            relative_name = path.relative_to(source).as_posix()
            group_id = metadata.get(relative_name)
            if not group_id:
                raise ValueError(
                    f"Missing group_id for {relative_name}; "
                    "refusing to create potentially leaky splits."
                )
            records.append(
                {"path": path, "class": class_name, "group": group_id, "digest": digest}
            )
    if conflicting_hashes:
        records = [record for record in records if record["digest"] not in conflicting_hashes]
        skipped += len(conflicting_hashes)
    if not records:
        raise ValueError("No readable images in recognized class folders.")
    if unknown_classes:
        print("Skipped unrecognized class folders: " + ", ".join(unknown_classes))
    return records, skipped


def validate_class_coverage(records) -> list[str]:
    present = {record["class"] for record in records}
    unexpected = present - set(CLASS_NAMES)
    if unexpected or len(present) < 2:
        details = []
        if unexpected:
            details.append("unexpected: " + ", ".join(sorted(unexpected)))
        if len(present) < 2:
            details.append("at least two canonical classes are required")
        raise ValueError(
            "Dataset must contain a subset of at least two canonical classes ("
            + "; ".join(details)
            + ")."
        )
    return [name for name in CLASS_NAMES if name in present]


def assign_groups(records, seed: int):
    grouped = defaultdict(list)
    for record in records:
        grouped[record["group"]].append(record)
    class_totals = Counter(record["class"] for record in records)
    targets = {
        split: {name: total * ratio for name, total in class_totals.items()}
        for split, ratio in SPLIT_RATIOS.items()
    }
    counts = {split: Counter() for split in SPLIT_RATIOS}
    groups = list(grouped.values())
    random.Random(seed).shuffle(groups)
    groups.sort(key=len, reverse=True)
    assignments = {}
    for group in groups:
        group_counts = Counter(record["class"] for record in group)
        best_split = None
        best_cost = None
        for candidate in SPLIT_RATIOS:
            cost = 0.0
            for split in SPLIT_RATIOS:
                for class_name in class_totals:
                    after = counts[split][class_name]
                    if split == candidate:
                        after += group_counts[class_name]
                    target = targets[split][class_name]
                    cost += ((after - target) / max(1.0, target)) ** 2
            if best_cost is None or cost < best_cost:
                best_split, best_cost = candidate, cost
        assignments[group[0]["group"]] = best_split
        counts[best_split].update(group_counts)
    for split in SPLIT_RATIOS:
        for name in class_totals:
            if counts[split][name] == 0:
                raise ValueError(
                    f"Cannot place class '{name}' into {split}; provide more independent "
                    "plants/fields or images."
                )
    return assignments


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--metadata",
        type=Path,
        required=True,
        help="CSV with filename (relative to source) and a group_id for related images.",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    if not args.source.is_dir():
        parser.error(f"Source directory does not exist: {args.source}")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error(f"Output directory is not empty; refusing to overwrite: {args.output}")
    metadata = load_metadata(args.metadata)
    records, skipped = read_samples(args.source, metadata)
    validate_class_coverage(records)
    assignments = assign_groups(records, args.seed)
    args.output.mkdir(parents=True, exist_ok=True)
    for record in records:
        split = assignments[record["group"]]
        destination = args.output / split / record["class"] / (
            record["digest"][:16] + record["path"].suffix.lower()
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(record["path"], destination)
    print(
        f"Prepared {len(records)} unique images; skipped {skipped} corrupt, duplicate, "
        "or conflicting-label images. "
        f"Group metadata: {'provided' if metadata else 'not provided'}."
    )
    for split in SPLIT_RATIOS:
        count = sum(1 for record in records if assignments[record["group"]] == split)
        print(f"{split}: {count}")


if __name__ == "__main__":
    main()
