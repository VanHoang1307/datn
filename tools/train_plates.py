"""Huấn luyện 2 mô hình YOLOv8n cho nhận diện biển số xe Việt Nam (camera cổng vào/ra).

  bien_so : phát hiện vùng biển số trên ảnh xe       (bộ LP_detection: 6.607 ảnh train, 1.652 ảnh val)
  ky_tu   : phát hiện từng ký tự trên ảnh biển số    (bộ OCR: 3.066 ảnh train, 767 ảnh val, 30 lớp)

Huấn luyện trên CPU nên dùng một phần dữ liệu (chọn cố định theo seed, ghi ra train_tlu.txt, val_tlu.txt):
  bien_so : ưu tiên ảnh ô tô (đúng phạm vi đề tài), giữ một phần ảnh xe máy để có biển 2 dòng;
            val trong lúc huấn luyện: 400 ảnh (đánh giá cuối cùng trên toàn bộ 1.652 ảnh val).
  ky_tu   : chỉ biển số Việt Nam (bỏ nhóm "iwt" là biển số Séc).

Dữ liệu: repo github.com/trungdinh22/License-Plate-Recognition (dạng YOLO), giải nén vào
TLU_PLATE_DATA (mặc định D:\\datn_data\\bien_so). Trọng số khởi đầu: yolov8n.pt (COCO, Ultralytics).

Chạy:  python tools/train_plates.py bien_so [--epochs 30] [--fraction 1.0] [--name ...]
       python tools/train_plates.py ky_tu   [--epochs 40]
Kết quả: runs/detect/<name>/weights/best.pt
"""

import argparse
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path(os.getenv("TLU_PLATE_DATA", r"D:\datn_data\bien_so"))
# Thứ tự lớp của bộ OCR (đã kiểm tra bằng cách vẽ nhãn lên ảnh): 1-9, chữ cái không có I J O Q R W, 0.
CHAR_NAMES = list("123456789ABCDEFGHKLMNPSTUVXYZ0")

TASKS = {
    "bien_so": {
        "folder": "LP_detection", "names": ["bien_so"], "imgsz": 320, "epochs": 15, "name": "bien_so_yolov8n",
        "fliplr": 0.5,
        # số ảnh lấy từ mỗi nhóm (theo tên file); nhóm không ghi: lấy tất cả
        "train_take": {"CarLongPlateGen": 900, "xemay": 300, "xemayBigPlate": 100},
        "val_total": 400,
    },
    # Không lật ngang ảnh ký tự: lật làm đổi hình dạng chữ, số.
    "ky_tu": {
        "folder": "OCR", "names": CHAR_NAMES, "imgsz": 256, "epochs": 20, "name": "ky_tu_yolov8n",
        "fliplr": 0.0, "exclude": "iwt",
    },
}


def group_of(stem: str) -> str:
    return re.sub(r"\d+$", "", stem)


def select(task: dict, split: str) -> list[Path]:
    images = sorted((DATA_ROOT / task["folder"] / "images" / split).glob("*.jpg"))
    if task.get("exclude"):
        images = [p for p in images if not p.stem.startswith(task["exclude"])]
    rng = random.Random(0)
    if split == "train" and task.get("train_take"):
        groups: dict[str, list[Path]] = {}
        for p in images:
            groups.setdefault(group_of(p.stem), []).append(p)
        images = sorted(q for g, items in groups.items()
                        for q in rng.sample(items, min(len(items), task["train_take"].get(g, len(items)))))
    if split == "val" and task.get("val_total") and len(images) > task["val_total"]:
        images = sorted(rng.sample(images, task["val_total"]))
    return images


def write_yaml(task: dict) -> Path:
    folder = DATA_ROOT / task["folder"]
    if not (folder / "images" / "train").is_dir():
        raise SystemExit(f"Không thấy dữ liệu {folder}. Giải nén {task['folder']}.zip vào {DATA_ROOT}.")
    for split in ("train", "val"):
        files = select(task, split)
        (folder / f"{split}_tlu.txt").write_text("\n".join(str(p) for p in files) + "\n", encoding="utf-8")
        print(f"{task['folder']} {split}: {len(files)} ảnh")
    names = "\n".join(f"  {i}: '{n}'" for i, n in enumerate(task["names"]))
    path = folder / "data_tlu.yaml"
    path.write_text(f"path: {folder.as_posix()}\ntrain: train_tlu.txt\nval: val_tlu.txt\nnames:\n{names}\n",
                    encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("task", choices=TASKS)
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--fraction", type=float, default=1.0, help="dùng một phần tập train (thử nhanh)")
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--name")
    parser.add_argument("--no-val", action="store_true", help="bỏ đánh giá sau mỗi epoch (thử tốc độ)")
    args = parser.parse_args()
    task = TASKS[args.task]

    try:  # hạ mức ưu tiên tiến trình để máy vẫn dùng được trong lúc huấn luyện (vài giờ trên CPU)
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 10)
    except Exception:
        pass

    from ultralytics import YOLO
    model = YOLO(str(ROOT / "yolov8n.pt"))
    model.train(
        data=str(write_yaml(task)), epochs=args.epochs or task["epochs"], imgsz=task["imgsz"],
        batch=args.batch, workers=0, device="cpu", fraction=args.fraction, fliplr=task["fliplr"],
        project=str(ROOT / "runs" / "detect"), name=args.name or task["name"], exist_ok=True,
        patience=5, val=not args.no_val, plots=True, seed=0, verbose=True,
    )


if __name__ == "__main__":
    sys.exit(main())
