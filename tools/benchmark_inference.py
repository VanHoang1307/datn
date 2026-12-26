"""Đo tốc độ suy luận YOLOv8m trên CPU: PyTorch (.pt) so với ONNX Runtime (.onnx).

Chạy từ thư mục đồ án:
    python tools/benchmark_inference.py [--onnx đường/dẫn/best.onnx]
Nếu chưa có file .onnx, script xuất từ best.pt vào thư mục tạm (không ghi vào Google Drive).
Kết quả: reports/benchmark.json
"""
import argparse
import json
import platform
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))

from app import config  # noqa: E402

IMAGES = sorted((PROJECT_DIR / "datasets" / "PUCPR+_YOLO" / "images" / "val").glob("*.jpg"))[:12]


def time_model(model_path: Path) -> dict:
    from app import detector
    config.MODEL_PATH = model_path
    detector._model = None
    start = time.perf_counter()
    detector.get_model()
    load_ms = (time.perf_counter() - start) * 1000
    frames = [detector.read_image(p) for p in IMAGES]
    for frame in frames[:2]:  # khởi động
        detector.detect_cars(frame)
    times = [detector.detect_cars(frame)[1] for frame in frames]
    return {
        "model": model_path.name,
        "load_ms": round(load_ms),
        "mean_ms": round(statistics.mean(times), 1),
        "median_ms": round(statistics.median(times), 1),
        "p95_ms": round(sorted(times)[int(len(times) * 0.95) - 1], 1),
        "fps": round(1000 / statistics.mean(times), 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--onnx", type=Path, help="file .onnx đã xuất sẵn")
    args = parser.parse_args()

    import torch
    from ultralytics import YOLO
    pt_path = Path(config.MODEL_PATH)
    onnx_path = args.onnx
    if onnx_path is None:
        work = Path(tempfile.mkdtemp(prefix="tlu_onnx_"))
        shutil.copy2(pt_path, work / "best.pt")
        onnx_path = Path(YOLO(str(work / "best.pt")).export(format="onnx", imgsz=config.DETECT_IMGSZ, simplify=True))

    results = [time_model(pt_path), time_model(onnx_path)]
    report = {
        "cpu": platform.processor(),
        "threads": torch.get_num_threads(),
        "imgsz": config.DETECT_IMGSZ,
        "images": len(IMAGES),
        "results": results,
        "speedup_onnx_vs_pytorch": round(results[0]["mean_ms"] / results[1]["mean_ms"], 2),
        "onnx_file": str(onnx_path),
    }
    out = PROJECT_DIR / "reports" / "benchmark.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
