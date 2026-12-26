"""Đánh giá nhận diện biển số (2 mô hình YOLOv8n) -> reports/plate_evaluation.json

1. Mô hình phát hiện biển số: Precision, Recall, mAP50, mAP50-95 trên TOÀN BỘ tập val LP_detection.
2. Mô hình đọc ký tự: mAP trên tập val OCR (biển số Việt Nam) và độ chính xác đọc CẢ CHUỖI biển số
   trên ảnh biển số đã cắt sẵn (đáp án lấy từ nhãn ký tự).
3. Toàn luồng như máy chủ chạy (ảnh camera cổng -> tìm biển -> đọc ký tự -> chuỗi biển số), trên ảnh val
   LP_detection có đáp án từ bộ OCR mà mô hình ký tự CHƯA học (ô tô và xe máy, báo cáo riêng).

Chạy:  python tools/evaluate_plates.py
"""
import json
import re
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import config, detector, plate_reader  # noqa: E402
from app.gate import edit_distance  # noqa: E402
from app.plate_text import Char, is_valid, normalize, read_chars  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from train_plates import CHAR_NAMES, DATA_ROOT  # noqa: E402

LP, OCR = DATA_ROOT / "LP_detection", DATA_ROOT / "OCR"

# Đáp án toàn luồng lấy từ nhãn bộ OCR; một số nhãn sai so với biển số nhìn thấy trên ảnh gốc.
# Các ảnh dưới đây đã được đối chiếu bằng mắt (ảnh val LP_detection) và sửa đáp án cho đúng.
SUA_DAP_AN = {
    "CarLongPlate757": "51G-491.60",   # nhãn OCR: 16G-9160
    "xemay870": "59E1-001.79",          # nhãn OCR: 55E1-001.15
    "xemay1943": "53V9-7976",           # nhãn OCR: 53Y9-7976
    "xemay2031": "86H7-9591",           # nhãn OCR: 86H-7991
    "xemay2093": "51V4-4579",           # nhãn OCR: 51V4-4549
    "xemay377": "59M1-217.04",          # nhãn OCR: 59H1-217.04
}


def gt_text(label_file: Path) -> str:
    chars = []
    for line in label_file.read_text().splitlines():
        if line.strip():
            c, x, y, w, h = map(float, line.split()[:5])
            chars.append(Char((x - w / 2, y - h / 2, x + w / 2, y + h / 2), CHAR_NAMES[int(c)], 1.0))
    return read_chars(chars)[0]


def label_of(image: Path) -> Path:
    return image.parent.parent.parent / "labels" / image.parent.name / f"{image.stem}.txt"


def box_metrics(model_path: Path, data_yaml: Path, imgsz: int) -> dict:
    from ultralytics import YOLO
    m = YOLO(str(model_path)).val(data=str(data_yaml), imgsz=imgsz, batch=16, workers=0, device="cpu",
                                  plots=False, verbose=False, project=tempfile.gettempdir(), name="tlu_val_bien_so",
                                  exist_ok=True)
    return {"precision": round(float(m.box.mp), 4), "recall": round(float(m.box.mr), 4),
            "mAP50": round(float(m.box.map50), 4), "mAP50_95": round(float(m.box.map), 4),
            "images": int(m.seen) if hasattr(m, "seen") else None}


def score(pairs: list[tuple[str, str, str]]) -> dict:
    """pairs: (tên ảnh, đáp án, kết quả) -> độ chính xác cả chuỗi và theo ký tự."""
    if not pairs:
        return {"images": 0}
    exact = sum(normalize(g) == normalize(p) for _, g, p in pairs)
    char_acc = sum(max(0.0, 1 - edit_distance(normalize(g), normalize(p)) / len(normalize(g))) for _, g, p in pairs)
    return {"images": len(pairs), "exact_match": round(exact / len(pairs), 4),
            "char_accuracy": round(char_acc / len(pairs), 4),
            "valid_format": round(sum(is_valid(p) for _, _, p in pairs) / len(pairs), 4)}


def main() -> None:
    report = {"generated_at": datetime.now().isoformat(timespec="seconds"),
              "plate_model": str(config.PLATE_MODEL_PATH.relative_to(ROOT)),
              "char_model": str(config.CHAR_MODEL_PATH.relative_to(ROOT)),
              "conf": {"plate": config.PLATE_CONF, "char": config.CHAR_CONF},
              "imgsz": {"plate": config.PLATE_IMGSZ, "char": config.CHAR_IMGSZ}}

    # 1. Phát hiện biển số - toàn bộ tập val
    full_val = LP / "data_val_full.yaml"
    full_val.write_text(f"path: {LP.as_posix()}\ntrain: images/train\nval: images/val\nnames:\n  0: 'bien_so'\n",
                        encoding="utf-8")
    print("1/4 Đánh giá mô hình phát hiện biển số...")
    report["plate_detector"] = box_metrics(config.PLATE_MODEL_PATH, full_val, config.PLATE_IMGSZ)
    report["plate_detector"]["dataset"] = "LP_detection val (toàn bộ 1.652 ảnh: ô tô, xe máy, biển đặc biệt)"

    # 2. Đọc ký tự - tập val OCR biển Việt Nam
    print("2/4 Đánh giá mô hình ký tự...")
    report["char_detector"] = box_metrics(config.CHAR_MODEL_PATH, OCR / "data_tlu.yaml", config.CHAR_IMGSZ)
    report["char_detector"]["dataset"] = "OCR val, biển số Việt Nam (bỏ nhóm biển số Séc)"

    from ultralytics import YOLO
    char_model = YOLO(str(config.CHAR_MODEL_PATH))
    pairs = []
    print("3/4 Đọc cả chuỗi trên ảnh biển số đã cắt...")
    for line in (OCR / "val_tlu.txt").read_text(encoding="utf-8").split():
        image = Path(line)
        gt = gt_text(label_of(image))
        if not is_valid(gt):
            continue  # nhãn thiếu ký tự -> không dùng làm đáp án
        r = char_model.predict(detector.read_image(image), conf=config.CHAR_CONF, imgsz=config.CHAR_IMGSZ,
                               agnostic_nms=True, verbose=False)[0]
        chars = [Char(tuple(b), CHAR_NAMES[int(c)], float(s))
                 for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist())]
        pairs.append((image.name, gt, read_chars(chars)[0]))
    report["plate_reading_on_crops"] = score(pairs)

    # 3. Toàn luồng trên ảnh camera cổng chưa học
    print("4/4 Toàn luồng trên ảnh camera cổng...")
    used = {Path(x).stem for x in (OCR / "train_tlu.txt").read_text(encoding="utf-8").split()}
    report["end_to_end"], failures, times, corrections = {}, [], [], []
    for group, key in (("CarLongPlate", "car"), ("xemay", "motorbike")):
        answers = {}
        for split in ("train", "val"):
            for p in (OCR / "images" / split).glob(f"*{group}*.jpg"):
                m = re.fullmatch(rf"\d+{group}(\d+)", p.stem)
                if m and p.stem not in used:
                    answers.setdefault(m.group(1), set()).add(p.stem)
        # bỏ số ảnh mà một bản cắt khác của nó nằm trong dữ liệu huấn luyện ký tự
        trained = {re.fullmatch(rf"\d+{group}(\d+)", s).group(1) for s in used if re.fullmatch(rf"\d+{group}\d+", s)}
        results = []
        for image in sorted((LP / "images" / "val").glob(f"{group}*.jpg")):
            n = image.stem[len(group):]
            if not n.isdigit() or n not in answers or n in trained:
                continue
            stem = sorted(answers[n])[0]
            split = "val" if (OCR / "images" / "val" / f"{stem}.jpg").is_file() else "train"
            gt = gt_text(OCR / "labels" / split / f"{stem}.txt")
            if image.stem in SUA_DAP_AN:
                corrections.append({"image": image.name, "label_ocr": gt, "corrected": SUA_DAP_AN[image.stem]})
                gt = SUA_DAP_AN[image.stem]
            if not is_valid(gt):
                continue
            start = time.perf_counter()
            reads, _ = plate_reader.read_plates(detector.read_image(image))
            times.append((time.perf_counter() - start) * 1000)
            best = plate_reader.best(reads)
            pred = best.text if best else ""
            results.append((image.name, gt, pred))
            if normalize(pred) != normalize(gt):
                failures.append({"image": image.name, "group": key, "expected": gt, "predicted": pred or "(không có)"})
        report["end_to_end"][key] = score(results)
    report["end_to_end"]["avg_ms_cpu"] = round(sum(times) / len(times), 1) if times else None
    report["end_to_end"]["note"] = ("Ảnh val LP_detection (mô hình biển số chưa học) có đáp án từ nhãn bộ OCR "
                                    "và bản cắt biển số không nằm trong dữ liệu huấn luyện mô hình ký tự.")
    report["end_to_end"]["label_corrections"] = corrections
    report["failures"] = failures

    out = ROOT / "reports" / "plate_evaluation.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "failures"}, ensure_ascii=False, indent=2))
    print(f"{len(failures)} ảnh đọc sai -> chi tiết trong {out}")


if __name__ == "__main__":
    main()
