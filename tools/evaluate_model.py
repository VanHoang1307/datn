"""Đánh giá mô hình phát hiện ô tô YOLOv8m trên tập test PUCPR+ bằng Ultralytics val.

Chỉ số: Precision, Recall, mAP@0.5, mAP@0.5:0.95 (IoU), cùng các biểu đồ PR/F1/confusion matrix.
Chạy từ thư mục đồ án:
    python tools/evaluate_model.py
Kết quả: reports/model_metrics.json và reports/model_val/ (biểu đồ cho báo cáo).
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from app.config import MODEL_PATH  # noqa: E402

DATA_YAML = PROJECT_DIR / "datasets" / "PUCPR+_YOLO" / "data.yaml"
REPORT_DIR = PROJECT_DIR / "reports"
PLOTS = ["BoxPR_curve.png", "BoxF1_curve.png", "BoxP_curve.png", "BoxR_curve.png",
         "confusion_matrix.png", "confusion_matrix_normalized.png", "val_batch0_pred.jpg", "val_batch0_labels.jpg"]


def main() -> None:
    from ultralytics import YOLO

    work = Path(tempfile.mkdtemp(prefix="tlu_val_"))
    model = YOLO(str(MODEL_PATH))
    metrics = model.val(data=str(DATA_YAML), split="val", imgsz=640, batch=4, conf=0.001, iou=0.6,
                        device="cpu", project=str(work), name="val", plots=True, verbose=False)
    box = metrics.box
    result = {
        "model": str(MODEL_PATH.relative_to(PROJECT_DIR)),
        "dataset": "PUCPR+ (tập test chính thức, 25 ảnh)",
        "images": int(metrics.seen) if hasattr(metrics, "seen") else 25,
        "precision": round(float(box.mp), 4),
        "recall": round(float(box.mr), 4),
        "mAP50": round(float(box.map50), 4),
        "mAP50_95": round(float(box.map), 4),
        "speed_ms_per_image": {k: round(v, 1) for k, v in metrics.speed.items()},
        "note": "Tập test cũng là tập validation khi huấn luyện (chọn best.pt theo tập này).",
    }
    out_dir = REPORT_DIR / "model_val"
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in PLOTS:
        source = work / "val" / name
        if source.is_file():
            shutil.copy2(source, out_dir / name)
    shutil.rmtree(work, ignore_errors=True)
    (REPORT_DIR / "model_metrics.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
