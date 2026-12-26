"""Nhận diện biển số cho camera cổng: YOLOv8n tìm biển số -> cắt vùng biển -> YOLOv8n tìm ký tự -> ghép chuỗi.

Hai mô hình do đồ án tự huấn luyện (tools/train_plates.py), dữ liệu biển số Việt Nam.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass

import cv2
import numpy as np

from . import config
from .plate_text import Char, is_valid, read_chars

_models: dict[str, object] = {}
_lock = threading.Lock()  # mô hình dùng chung giữa các request -> suy luận tuần tự

Box = tuple[float, float, float, float]


@dataclass
class PlateRead:
    box: Box            # vùng biển số trên ảnh (pixel)
    plate_conf: float   # độ tin cậy phát hiện biển số
    text: str           # biển số dạng hiển thị, ví dụ 51G-290.34 ("" nếu không đọc được ký tự nào)
    char_conf: float    # độ tin cậy thấp nhất trong các ký tự

    @property
    def valid(self) -> bool:
        return is_valid(self.text)

    @property
    def confidence(self) -> float:
        return min(self.plate_conf, self.char_conf)

    def to_dict(self) -> dict:
        return {"box": [round(v, 1) for v in self.box], "text": self.text, "valid": self.valid,
                "plate_conf": round(self.plate_conf, 3), "char_conf": round(self.char_conf, 3)}


def available() -> bool:
    return config.PLATE_MODEL_PATH.is_file() and config.CHAR_MODEL_PATH.is_file()


def _model(name: str, path):
    if name not in _models:
        if not path.is_file():
            raise FileNotFoundError(f"Không tìm thấy trọng số mô hình {name}: {path}")
        from ultralytics import YOLO  # import chậm, chỉ nạp khi cần
        _models[name] = YOLO(str(path), task="detect")
    return _models[name]


def read_plates(image: np.ndarray, max_plates: int = 3) -> tuple[list[PlateRead], float]:
    """Tìm tối đa max_plates biển số trên ảnh và đọc ký tự. Trả về (danh sách, thời gian ms)."""
    with _lock:
        plate_model = _model("biển số", config.PLATE_MODEL_PATH)
        char_model = _model("ký tự", config.CHAR_MODEL_PATH)
        start = time.perf_counter()
        result = plate_model.predict(image, conf=config.PLATE_CONF, imgsz=config.PLATE_IMGSZ, verbose=False)[0]
        h, w = image.shape[:2]
        found = sorted(zip(result.boxes.xyxy.tolist(), result.boxes.conf.tolist()), key=lambda b: -b[1])
        reads = []
        for (x1, y1, x2, y2), plate_conf in found[:max_plates]:
            # Nới vùng cắt một chút để không mất nét chữ sát viền biển số.
            mx, my = (x2 - x1) * 0.06, (y2 - y1) * 0.12
            crop = image[max(0, int(y1 - my)):min(h, int(y2 + my) + 1), max(0, int(x1 - mx)):min(w, int(x2 + mx) + 1)]
            if crop.size == 0:
                continue
            chars_result = char_model.predict(crop, conf=config.CHAR_CONF, imgsz=config.CHAR_IMGSZ,
                                              agnostic_nms=True, verbose=False)[0]
            names = chars_result.names
            chars = [Char(tuple(box), str(names[int(cls)]), float(conf)) for box, cls, conf in zip(
                chars_result.boxes.xyxy.tolist(), chars_result.boxes.cls.tolist(), chars_result.boxes.conf.tolist())]
            text, char_conf = read_chars(chars)
            reads.append(PlateRead((x1, y1, x2, y2), float(plate_conf), text, char_conf))
        elapsed_ms = (time.perf_counter() - start) * 1000
    return reads, elapsed_ms


def best(reads: list[PlateRead]) -> PlateRead | None:
    """Biển số dùng để ghi lượt vào/ra: ưu tiên chuỗi đúng định dạng, sau đó độ tin cậy cao nhất."""
    if not reads:
        return None
    return max(reads, key=lambda r: (r.valid, r.plate_conf))


def draw(image: np.ndarray, reads: list[PlateRead]) -> np.ndarray:
    """Vẽ khung biển số (xanh: đọc được, cam: chưa đúng định dạng) và chuỗi đọc được."""
    canvas = image.copy()
    scale = max(0.5, min(canvas.shape[:2]) / 600)
    thickness = max(1, int(round(2 * scale)))
    for r in reads:
        x1, y1, x2, y2 = map(int, r.box)
        color = (60, 170, 60) if r.valid else (0, 165, 255)
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)
        label = f"{r.text or '?'} {r.confidence:.2f}"
        (tw, th), base = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6 * scale, thickness)
        ty = y1 - 6 if y1 - th - base - 6 > 0 else y2 + th + 6
        cv2.rectangle(canvas, (x1, ty - th - base), (x1 + tw + 6, ty + base), color, -1)
        cv2.putText(canvas, label, (x1 + 3, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.6 * scale, (255, 255, 255),
                    thickness, cv2.LINE_AA)
    return canvas
