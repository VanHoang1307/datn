"""Đánh giá độ chính xác của hệ thống trên tập TEST PUCPR+ (ảnh không dùng khi huấn luyện).

Hai mức đánh giá:
1. Đếm xe: sai số tuyệt đối trung bình (MAE) và RMSE giữa số xe YOLOv8m phát hiện và nhãn gốc.
2. Trạng thái ô đỗ: so trạng thái tính từ hộp YOLOv8m với trạng thái tính từ hộp nhãn gốc
   (cùng thuật toán gán ô) => Accuracy, Precision, Recall, F1 cho lớp "có xe".

Chạy từ thư mục đồ án:
    python tools/evaluate_slots.py [--conf 0.35]
    python tools/evaluate_slots.py --compare   (so sánh COCO gốc với fine-tune)
Kết quả in ra màn hình và ghi vào reports/evaluation.json.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from app import config  # noqa: E402
from app.occupancy import compute_slot_status  # noqa: E402

DATASET = PROJECT_DIR / "datasets" / "PUCPR+_YOLO"
SLOTS_FILE = PROJECT_DIR / "data" / "slots_pucpr.json"
OUTPUT = PROJECT_DIR / "reports" / "evaluation.json"


def gt_boxes(label_file: Path, width: int, height: int):
    boxes = []
    for line in label_file.read_text(encoding="utf-8").splitlines():
        v = line.split()
        if len(v) == 5:
            cx, cy, w, h = (float(x) for x in v[1:])
            boxes.append(((
                (cx - w / 2) * width, (cy - h / 2) * height,
                (cx + w / 2) * width, (cy + h / 2) * height), 1.0))
    return boxes


def metrics(tp: int, fp: int, fn: int, tn: int) -> dict:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "slot_accuracy": round((tp + tn) / max(1, tp + fp + fn + tn), 4),
        "slot_precision": round(precision, 4),
        "slot_recall": round(recall, 4),
        "slot_f1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0,
    }


def evaluate(model_path: Path, classes: list[int] | None, conf: float, verbose: bool = True) -> dict:
    """Chạy mô hình trên 25 ảnh test, so trạng thái ô với nhãn gốc."""
    from app import detector
    config.MODEL_PATH, config.DETECT_CLASSES, config.DETECT_CONF = model_path, classes, conf
    detector._model = None  # nạp lại mô hình theo cấu hình mới

    slots_data = json.loads(SLOTS_FILE.read_text(encoding="utf-8"))
    slots = [(s["code"], s["polygon"]) for s in slots_data["slots"]]
    images = sorted((DATASET / "images" / "val").glob("*.jpg"))

    totals = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    by_weather: dict[str, dict] = {}
    count_errors, times, per_image = [], [], []
    for path in images:
        image = detector.read_image(path)
        h, w = image.shape[:2]
        truth = gt_boxes(DATASET / "labels" / "val" / f"{path.stem}.txt", w, h)
        start = time.perf_counter()
        cars, _ = detector.detect_cars(image)
        times.append((time.perf_counter() - start) * 1000)

        expected = compute_slot_status(slots, truth, w, h, config.SLOT_OVERLAP_THRESHOLD)
        predicted = compute_slot_status(slots, cars, w, h, config.SLOT_OVERLAP_THRESHOLD)
        c = {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
        for e, p in zip(expected, predicted):
            c["TP" if p.occupied and e.occupied else "FP" if p.occupied else "FN" if e.occupied else "TN"] += 1
        weather = path.stem.split("_")[-1]  # Cloudy / Sunny / Rainy
        bucket = by_weather.setdefault(weather, {"images": 0, "TP": 0, "FP": 0, "FN": 0, "TN": 0, "abs_err": 0})
        bucket["images"] += 1
        bucket["abs_err"] += abs(len(cars) - len(truth))
        for key in c:
            totals[key] += c[key]
            bucket[key] += c[key]
        count_errors.append(len(cars) - len(truth))
        per_image.append({
            "image": path.name, "gt_cars": len(truth), "pred_cars": len(cars),
            "gt_occupied": c["TP"] + c["FN"], "pred_occupied": c["TP"] + c["FP"],
            "slot_errors": c["FP"] + c["FN"],
        })
        if verbose:
            print(f"{path.name:22s} xe: nhãn {len(truth):3d} / YOLO {len(cars):3d}   "
                  f"ô sai: {c['FP'] + c['FN']:2d}/{len(slots)}")

    summary = {
        "model": model_path.name if model_path.parent == PROJECT_DIR else str(model_path.relative_to(PROJECT_DIR)),
        "classes": classes,
        "images": len(images),
        "slots_per_image": len(slots),
        "conf_threshold": conf,
        "slot_overlap_threshold": config.SLOT_OVERLAP_THRESHOLD,
        "car_count_MAE": round(sum(abs(e) for e in count_errors) / len(count_errors), 2),
        "car_count_RMSE": round(math.sqrt(sum(e * e for e in count_errors) / len(count_errors)), 2),
        **metrics(totals["TP"], totals["FP"], totals["FN"], totals["TN"]),
        "confusion": totals,
        "avg_inference_ms_cpu": round(sum(times[1:]) / max(1, len(times) - 1), 1),  # bỏ lần khởi động
        "by_weather": {
            name: {"images": b["images"], "car_count_MAE": round(b["abs_err"] / b["images"], 2),
                   **metrics(b["TP"], b["FP"], b["FN"], b["TN"])}
            for name, b in sorted(by_weather.items())
        },
    }
    return {"summary": summary, "per_image": per_image}


def compare() -> None:
    """So sánh mô hình COCO gốc với mô hình fine-tune ở nhiều ngưỡng tin cậy."""
    runs = []
    for label, model, classes in (("YOLOv8m COCO gốc (lớp car)", PROJECT_DIR / "yolov8m.pt", [2]),
                                  ("YOLOv8m fine-tune PUCPR+", Path(config.MODEL_PATH), None)):
        for conf in (0.25, 0.35, 0.5):
            result = evaluate(model, classes, conf, verbose=False)["summary"]
            result["label"] = label
            runs.append(result)
            print(f"{label:28s} conf={conf:.2f}  acc={result['slot_accuracy']:.4f}  "
                  f"F1={result['slot_f1']:.4f}  MAE={result['car_count_MAE']}")
    out = PROJECT_DIR / "reports" / "model_comparison.json"
    out.write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Đã ghi {out}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--conf", type=float, default=config.DETECT_CONF)
    parser.add_argument("--compare", action="store_true", help="so sánh COCO gốc với fine-tune, nhiều ngưỡng")
    args = parser.parse_args()
    if args.compare:
        compare()
        return
    result = evaluate(Path(config.MODEL_PATH), config.DETECT_CLASSES, args.conf)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print()
    print(json.dumps(result["summary"], ensure_ascii=False, indent=1))
    print(f"Đã ghi {OUTPUT}")


if __name__ == "__main__":
    main()
