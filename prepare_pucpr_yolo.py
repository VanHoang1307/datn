"""Convert PUCPR+ DevKit pixel boxes to a one-class Ultralytics YOLO dataset.

Source files are left untouched. The default output is datasets/PUCPR+_YOLO.
Run from the project root with the project's Python environment.
"""

from __future__ import annotations

import json
import random
import shutil
from pathlib import Path

from PIL import Image


PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "datasets" / "datasets" / "PUCPR+_devkit" / "data"
OUTPUT_DIR = PROJECT_DIR / "datasets" / "PUCPR+_YOLO"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}
RANDOM_SEED = 42


def get_official_split(image_ids: set[str]) -> tuple[set[str], set[str]] | None:
    """Use ImageSets train/test lists when present; otherwise caller makes a split."""
    image_sets = DATA_DIR / "ImageSets"
    if not image_sets.is_dir():
        return None

    split_files = list(image_sets.rglob("*.txt"))
    ids_by_name: dict[str, set[str]] = {}
    for file in split_files:
        key = file.stem.lower()
        if key not in {"train", "trainval", "val", "test"}:
            continue
        ids: set[str] = set()
        for line in file.read_text(encoding="utf-8-sig").splitlines():
            parts = line.strip().split()
            if parts:
                ids.add(Path(parts[0]).stem)
        ids_by_name[key] = ids & image_ids

    train_ids = ids_by_name.get("train") or ids_by_name.get("trainval")
    val_ids = ids_by_name.get("test") or ids_by_name.get("val")
    if train_ids and val_ids and train_ids.isdisjoint(val_ids):
        return train_ids, val_ids
    return None


def convert_annotation(annotation_path: Path, image_path: Path) -> tuple[list[str], int]:
    """Convert x_min y_min x_max y_max source rows to normalized YOLO rows."""
    with Image.open(image_path) as image:
        image_width, image_height = image.size

    yolo_rows: list[str] = []
    skipped_boxes = 0
    for line_number, line in enumerate(annotation_path.read_text(encoding="utf-8-sig").splitlines(), 1):
        values = line.split()
        if not values:
            continue
        if len(values) != 5:
            raise ValueError(f"{annotation_path.name}:{line_number}: expected 5 numbers, got {len(values)}")

        x_min, y_min, x_max, y_max = map(float, values[:4])
        # Every object in this project is an automobile, so use YOLO class 0.
        # The source's last field is retained as a source label but is not a YOLO class id.
        float(values[4])

        x_min = min(max(x_min, 0.0), float(image_width))
        x_max = min(max(x_max, 0.0), float(image_width))
        y_min = min(max(y_min, 0.0), float(image_height))
        y_max = min(max(y_max, 0.0), float(image_height))
        if x_max <= x_min or y_max <= y_min:
            # Degenerate source boxes have no area and cannot be trained by YOLO.
            skipped_boxes += 1
            continue

        center_x = ((x_min + x_max) / 2) / image_width
        center_y = ((y_min + y_max) / 2) / image_height
        width = (x_max - x_min) / image_width
        height = (y_max - y_min) / image_height
        yolo_rows.append(f"0 {center_x:.6f} {center_y:.6f} {width:.6f} {height:.6f}")
    return yolo_rows, skipped_boxes


def main() -> None:
    images_dir = DATA_DIR / "Images"
    annotations_dir = DATA_DIR / "Annotations"
    if not images_dir.is_dir() or not annotations_dir.is_dir():
        raise SystemExit(
            "Could not find PUCPR+ data/Images and data/Annotations. "
            f"Expected dataset at: {DATA_DIR}"
        )

    annotations = {p.stem: p for p in annotations_dir.glob("*.txt")}
    image_by_id = {
        p.stem: p for p in images_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    }
    matched_ids = sorted(set(annotations) & set(image_by_id))
    if not matched_ids:
        raise SystemExit("No matching image/annotation filename pairs were found.")

    split = get_official_split(set(matched_ids))
    if split:
        train_ids, val_ids = split
        split_note = "used ImageSets train/test or train/val lists"
    else:
        shuffled = matched_ids.copy()
        random.Random(RANDOM_SEED).shuffle(shuffled)
        train_count = max(1, round(len(shuffled) * 0.8))
        train_ids, val_ids = set(shuffled[:train_count]), set(shuffled[train_count:])
        split_note = f"made deterministic 80/20 split (seed {RANDOM_SEED})"

    if not train_ids or not val_ids:
        raise SystemExit("The split produced an empty train or validation set.")

    if OUTPUT_DIR.exists():
        raise SystemExit(
            f"Output already exists: {OUTPUT_DIR}\n"
            "If this is the incomplete output from the previous failed attempt, remove that "
            "PUCPR+_YOLO folder before converting again. Source dataset files are preserved."
        )

    # Parse/validate every label before creating output, so malformed rows do not leave a partial dataset.
    prepared_labels: dict[str, list[str]] = {}
    skipped_total = 0
    for image_id in matched_ids:
        rows, skipped = convert_annotation(annotations[image_id], image_by_id[image_id])
        prepared_labels[image_id] = rows
        skipped_total += skipped

    for split_name, ids in (("train", train_ids), ("val", val_ids)):
        image_out = OUTPUT_DIR / "images" / split_name
        label_out = OUTPUT_DIR / "labels" / split_name
        image_out.mkdir(parents=True, exist_ok=True)
        label_out.mkdir(parents=True, exist_ok=True)
        for image_id in sorted(ids):
            source_image = image_by_id[image_id]
            shutil.copy2(source_image, image_out / source_image.name)
            rows = prepared_labels[image_id]
            (label_out / f"{image_id}.txt").write_text(
                "\n".join(rows) + ("\n" if rows else ""), encoding="utf-8"
            )

    data_yaml = OUTPUT_DIR / "data.yaml"
    data_yaml.write_text(
        "path: " + json.dumps(OUTPUT_DIR.as_posix(), ensure_ascii=False) + "\n"
        "train: images/train\n"
        "val: images/val\n"
        "names:\n"
        "  0: car\n",
        encoding="utf-8",
    )
    print(f"Converted {len(matched_ids)} image/annotation pairs.")
    print(f"Train: {len(train_ids)} | Validation: {len(val_ids)} ({split_note}).")
    print(f"Skipped degenerate boxes with zero area: {skipped_total}.")
    print(f"YOLO dataset: {OUTPUT_DIR}")
    print(f"Dataset config: {data_yaml}")


if __name__ == "__main__":
    main()
