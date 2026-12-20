from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from backend.app.labels import CLASS_NAMES
from ml.data import calculate_metrics, choose_abstention_threshold, class_names_from_split
from ml.prepare_dataset import assign_groups, read_samples, validate_class_coverage


def test_metrics_include_per_class_false_positives_and_negatives():
    metrics = calculate_metrics([0, 1, 1], [0, 0, 1], ["healthy", "blast"])
    assert metrics["accuracy"] == 2 / 3
    assert metrics["confusion_matrix"] == [[1, 0], [1, 1]]
    assert metrics["per_class"]["healthy"]["false_positives"] == 1
    assert metrics["per_class"]["blast"]["false_negatives"] == 1


def test_validation_threshold_requires_minimum_precision():
    assert choose_abstention_threshold([0.95, 0.8, 0.7], [True, False, True]) == 0.95
    assert choose_abstention_threshold([0.95, 0.8], [False, False]) == 1.01


def test_group_assignments_keep_all_records_from_a_plant_together():
    records = [
        {"group": f"plant-{index}", "class": label}
        for index in range(8)
        for label in ("healthy", "blast")
    ]
    assignments = assign_groups(records, seed=42)
    assert set(assignments.values()) == {"train", "val", "test"}
    for record in records:
        assert assignments[record["group"]] in {"train", "val", "test"}
    for split in ("train", "val", "test"):
        assert {
            record["class"]
            for record in records
            if assignments[record["group"]] == split
        } == {"healthy", "blast"}


def test_prepare_omits_exact_images_assigned_to_conflicting_classes(tmp_path: Path):
    source = tmp_path / "raw"
    healthy = source / "Healthy Paddy"
    blast = source / "Rice Blast"
    healthy.mkdir(parents=True)
    blast.mkdir(parents=True)

    def png(color):
        image = Image.new("RGB", (128, 128), color)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        return buffer.getvalue()

    duplicate = png((20, 120, 40))
    (healthy / "same.png").write_bytes(duplicate)
    (blast / "same.png").write_bytes(duplicate)
    (healthy / "healthy.png").write_bytes(png((20, 180, 60)))
    (blast / "blast.png").write_bytes(png((150, 40, 35)))

    metadata = {
        "Healthy Paddy/same.png": "field-1",
        "Rice Blast/same.png": "field-1",
        "Healthy Paddy/healthy.png": "field-2",
        "Rice Blast/blast.png": "field-3",
    }
    records, skipped = read_samples(source, metadata)
    assert {record["class"] for record in records} == {"Healthy Paddy", "Rice Blast"}
    assert len(records) == 2
    assert skipped == 2


def test_prepare_requires_a_group_id_for_every_image(tmp_path: Path):
    source = tmp_path / "raw"
    healthy = source / "Healthy Paddy"
    healthy.mkdir(parents=True)
    Image.new("RGB", (128, 128), (20, 120, 40)).save(healthy / "healthy.png")

    with pytest.raises(ValueError, match="Missing group_id"):
        read_samples(source, {})


def test_prepare_accepts_a_canonical_class_subset():
    records = [{"class": "Healthy Paddy"}]
    records.append({"class": "Rice Blast"})
    assert validate_class_coverage(records) == ["Healthy Paddy", "Rice Blast"]


def test_prepare_rejects_unknown_or_single_class_datasets():
    with pytest.raises(ValueError, match="at least two canonical classes"):
        validate_class_coverage([{"class": "Healthy Paddy"}])
    with pytest.raises(ValueError, match="unexpected: Unverified Label"):
        validate_class_coverage(
            [{"class": "Healthy Paddy"}, {"class": "Unverified Label"}]
        )


def test_model_split_classes_are_canonical_subset(tmp_path: Path):
    for split in ("train", "val", "test"):
        for class_name in CLASS_NAMES[:3]:
            class_dir = tmp_path / split / class_name
            class_dir.mkdir(parents=True)
            (class_dir / "sample.jpg").touch()

    assert class_names_from_split(tmp_path) == list(CLASS_NAMES[:3])


def test_model_split_rejects_a_class_missing_from_a_split(tmp_path: Path):
    for split in ("train", "val", "test"):
        for class_name in CLASS_NAMES[:2]:
            class_dir = tmp_path / split / class_name
            class_dir.mkdir(parents=True)
            (class_dir / "sample.jpg").touch()

    (tmp_path / "test" / CLASS_NAMES[1] / "sample.jpg").unlink()
    with pytest.raises(ValueError, match="Classes missing images in test"):
        class_names_from_split(tmp_path)
