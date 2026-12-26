"""Bọc mô hình YOLOv8m (Ultralytics) + vẽ kết quả bằng OpenCV."""
from __future__ import annotations

import threading
import time
from pathlib import Path

import cv2
import numpy as np

from . import config
from .occupancy import Box, SlotResult, polygon_to_rect

_model = None
_lock = threading.Lock()  # mô hình dùng chung giữa các request -> suy luận tuần tự


def get_model():
    global _model
    with _lock:
        if _model is None:
            from ultralytics import YOLO  # import chậm, chỉ nạp khi cần
            path = Path(config.MODEL_PATH)
            if not path.is_file():
                raise FileNotFoundError(f"Không tìm thấy trọng số mô hình: {path}")
            _model = YOLO(str(path), task="detect")
    return _model


def warm_up() -> None:
    """Nạp mô hình và suy luận thử 1 lần lúc khởi động, để lần nhận diện thật đầu tiên không chậm."""
    get_model()
    detect_cars(np.zeros((config.DETECT_IMGSZ, config.DETECT_IMGSZ, 3), np.uint8))


def model_name() -> str:
    path = Path(config.MODEL_PATH)
    return f"YOLOv8m ({path.parent.parent.name}/{path.name})"


def read_image(source: str | Path | bytes) -> np.ndarray:
    if isinstance(source, bytes):
        image = cv2.imdecode(np.frombuffer(source, np.uint8), cv2.IMREAD_COLOR)
    else:
        # imdecode + fromfile để đọc được đường dẫn có dấu tiếng Việt trên Windows.
        image = cv2.imdecode(np.fromfile(str(source), np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Không đọc được ảnh đầu vào")
    return image


def detect_cars(image: np.ndarray) -> tuple[list[tuple[Box, float]], float]:
    """Trả về danh sách (hộp, độ tin cậy) và thời gian suy luận (ms)."""
    model = get_model()
    with _lock:
        start = time.perf_counter()
        result = model.predict(image, conf=config.DETECT_CONF, imgsz=config.DETECT_IMGSZ,
                               classes=config.DETECT_CLASSES, verbose=False)[0]
        elapsed_ms = (time.perf_counter() - start) * 1000
    cars = [
        (tuple(float(v) for v in box), float(conf))
        for box, conf in zip(result.boxes.xyxy.tolist(), result.boxes.conf.tolist())
    ]
    return cars, elapsed_ms


def draw_result(
    image: np.ndarray,
    slots: list[tuple[str, list[list[float]]]],
    slot_results: list[SlotResult],
    cars: list[tuple[Box, float]],
) -> np.ndarray:
    """Vẽ ô đỗ (xanh = trống, đỏ = có xe) và hộp xe phát hiện được."""
    canvas = image.copy()
    h, w = canvas.shape[:2]
    overlay = canvas.copy()
    for (code, polygon), res in zip(slots, slot_results):
        color = (60, 60, 220) if res.occupied else (80, 170, 60)
        pts = np.array([[int(x * w), int(y * h)] for x, y in polygon], np.int32)
        cv2.fillPoly(overlay, [pts], color)
        cv2.polylines(canvas, [pts], True, color, 2)
        x1, y1, _, _ = polygon_to_rect(polygon, w, h)
        cv2.putText(canvas, code, (int(x1) + 2, int(y1) + 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
    canvas = cv2.addWeighted(overlay, 0.25, canvas, 0.75, 0)
    for box, conf in cars:
        x1, y1, x2, y2 = map(int, box)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), (0, 215, 255), 1)
    return canvas


def save_image(image: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    if not ok:
        raise ValueError("Không mã hoá được ảnh kết quả")
    buf.tofile(str(path))
