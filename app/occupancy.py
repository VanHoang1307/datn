"""Xác định trạng thái từng vị trí đỗ từ các hộp ô tô do YOLOv8m phát hiện.

Không phụ thuộc CSDL hay mô hình, để kiểm thử và đánh giá độc lập.

Quy tắc: mỗi ô tô được gán cho tối đa MỘT ô đỗ - ô có điểm chồng lấn cao nhất.
Điểm chồng lấn = diện tích giao(hộp xe, ô đỗ) / diện tích ô đỗ. Ô tô được gán
khi điểm >= ngưỡng hoặc tâm hộp xe nằm trong ô. Ô có ít nhất một xe => "occupied".
"""
from __future__ import annotations

from dataclasses import dataclass

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 (pixel)


@dataclass
class SlotResult:
    code: str
    occupied: bool
    confidence: float | None   # độ tin cậy của xe được gán (nếu có)
    car_index: int | None      # chỉ số xe trong danh sách phát hiện


def polygon_to_rect(polygon: list[list[float]], width: int, height: int) -> Box:
    """Đổi đa giác chuẩn hoá (0..1) thành hình chữ nhật bao theo pixel."""
    xs = [p[0] * width for p in polygon]
    ys = [p[1] * height for p in polygon]
    return min(xs), min(ys), max(xs), max(ys)


def point_in_polygon(x: float, y: float, polygon: list[tuple[float, float]]) -> bool:
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        xi, yi = polygon[i]
        xj, yj = polygon[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
            inside = not inside
        j = i
    return inside


def overlap_ratio(slot: Box, car: Box) -> float:
    ix = max(0.0, min(slot[2], car[2]) - max(slot[0], car[0]))
    iy = max(0.0, min(slot[3], car[3]) - max(slot[1], car[1]))
    area = (slot[2] - slot[0]) * (slot[3] - slot[1])
    return ix * iy / area if area > 0 else 0.0


def compute_slot_status(
    slots: list[tuple[str, list[list[float]]]],
    cars: list[tuple[Box, float]],
    width: int,
    height: int,
    threshold: float = 0.3,
) -> list[SlotResult]:
    """slots: [(code, polygon chuẩn hoá)], cars: [((x1,y1,x2,y2), conf)]."""
    rects = [polygon_to_rect(poly, width, height) for _, poly in slots]
    pixel_polys = [[(p[0] * width, p[1] * height) for p in poly] for _, poly in slots]
    assigned: dict[int, tuple[int, float]] = {}  # slot index -> (car index, conf)

    for car_index, (box, conf) in enumerate(cars):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        best_slot, best_score = None, 0.0
        for slot_index, rect in enumerate(rects):
            score = overlap_ratio(rect, box)
            if point_in_polygon(cx, cy, pixel_polys[slot_index]):
                score += 1.0  # ưu tiên ô chứa tâm xe
            if score > best_score:
                best_slot, best_score = slot_index, score
        if best_slot is not None and best_score >= threshold:
            previous = assigned.get(best_slot)
            if previous is None or conf > previous[1]:
                assigned[best_slot] = (car_index, conf)

    results = []
    for slot_index, (code, _) in enumerate(slots):
        hit = assigned.get(slot_index)
        results.append(SlotResult(
            code=code,
            occupied=hit is not None,
            confidence=round(hit[1], 4) if hit else None,
            car_index=hit[0] if hit else None,
        ))
    return results
