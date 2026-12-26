"""Ghép các ký tự do YOLOv8 phát hiện trên ảnh biển số thành chuỗi biển số Việt Nam.

Không phụ thuộc mô hình hay CSDL, để kiểm thử độc lập.

Biển số Việt Nam: 2 số tỉnh + sê-ri (1-2 chữ cái, có thể kèm 1 số) + 4-5 số thứ tự.
  Biển 1 dòng (ô tô, biển dài):   51G-290.34
  Biển 2 dòng (biển vuông):        30A      |  29D1      -> dòng trên = tỉnh + sê-ri,
                                   123.45   |  635.16       dòng dưới = số thứ tự
Mô hình đọc ký tự trả về từng ký tự kèm hộp bao; thứ tự đọc: dòng trên rồi dòng dưới,
trong mỗi dòng từ trái sang phải.
So khớp với bảng Ô tô dùng chuỗi đã chuẩn hoá (bỏ gạch, chấm): 51G-290.34 -> 51G29034.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from statistics import median

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 (pixel)

# Sê-ri: 1-2 chữ cái, có thể kèm 1 số; "??" (lười) để ưu tiên sê-ri ngắn: 51G29034 -> 51G + 29034.
PLATE_RE = re.compile(r"^(\d{2})([A-Z]{1,2}\d??)(\d{4,5})$")

# Nhầm lẫn hay gặp giữa chữ và số có hình dạng giống nhau.
LETTER_TO_DIGIT = {"D": "0", "O": "0", "Q": "0", "U": "0", "I": "1", "T": "1", "L": "1", "Z": "2",
                   "B": "8", "S": "5", "G": "6", "A": "4"}
DIGIT_TO_LETTER = {"0": "D", "1": "T", "2": "Z", "4": "A", "5": "S", "6": "G", "8": "B"}


@dataclass
class Char:
    box: Box
    label: str
    conf: float

    @property
    def cx(self) -> float:
        return (self.box[0] + self.box[2]) / 2

    @property
    def cy(self) -> float:
        return (self.box[1] + self.box[3]) / 2

    @property
    def height(self) -> float:
        return self.box[3] - self.box[1]


def remove_duplicates(chars: list[Char], iou_limit: float = 0.6) -> list[Char]:
    """Bỏ ký tự trùng vị trí (hai lớp khác nhau cùng một chỗ): giữ ký tự tin cậy hơn."""
    kept: list[Char] = []
    for c in sorted(chars, key=lambda c: -c.conf):
        if all(_iou(c.box, k.box) < iou_limit for k in kept):
            kept.append(c)
    return kept


def split_lines(chars: list[Char]) -> list[list[Char]]:
    """Chia ký tự thành 1 hoặc 2 dòng theo toạ độ y; mỗi dòng sắp từ trái sang phải."""
    if not chars:
        return []
    by_y = sorted(chars, key=lambda c: c.cy)
    h = median(c.height for c in chars)
    gaps = [(by_y[i + 1].cy - by_y[i].cy, i) for i in range(len(by_y) - 1)]
    if gaps:
        gap, at = max(gaps)
        if gap > 0.5 * h:  # khoảng cách dọc lớn hơn nửa chiều cao ký tự: biển 2 dòng
            return [sorted(by_y[:at + 1], key=lambda c: c.cx), sorted(by_y[at + 1:], key=lambda c: c.cx)]
    return [sorted(chars, key=lambda c: c.cx)]


def normalize(text: str) -> str:
    """Bỏ dấu gạch, chấm, khoảng trắng: '30A-123.45' -> '30A12345' (dùng để so khớp)."""
    return re.sub(r"[^0-9A-Z]", "", (text or "").upper().replace("Đ", "D"))


def correct(text: str) -> str:
    """Sửa nhầm chữ/số theo vị trí: ký tự 1-2 là số (mã tỉnh), ký tự 3 là chữ (sê-ri),
    từ ký tự 5 trở đi là số. Ký tự 4 giữ nguyên (chữ thứ hai của sê-ri hoặc là số)."""
    t = list(normalize(text))
    if len(t) < 7:
        return "".join(t)
    for i in range(len(t)):
        if i in (0, 1) or i >= 4:
            t[i] = LETTER_TO_DIGIT.get(t[i], t[i])
        elif i == 2:
            t[i] = DIGIT_TO_LETTER.get(t[i], t[i])
    return "".join(t)


def is_valid(text: str) -> bool:
    return PLATE_RE.match(normalize(text)) is not None


def display(text: str, top_len: int | None = None) -> str:
    """Định dạng hiển thị: '51G29034' -> '51G-290.34'; '29D163516' (dòng trên 4 ký tự) -> '29D1-635.16'.

    top_len: số ký tự dòng trên của biển 2 dòng (nếu biết) để tách đúng sê-ri và số thứ tự.
    Chuỗi không đúng định dạng biển số: trả về dạng chuẩn hoá.
    """
    t = normalize(text)
    parts = None
    if top_len and 3 <= top_len <= 4 and len(t) - top_len in (4, 5):
        province, series, number = t[:2], t[2:top_len], t[top_len:]
        if province.isdigit() and series[0].isalpha() and number.isdigit():
            parts = province, series, number
    if parts is None:
        m = PLATE_RE.match(t)
        if not m:
            return t
        parts = m.groups()
    province, series, number = parts
    if len(number) == 5:
        number = f"{number[:3]}.{number[3:]}"
    return f"{province}{series}-{number}"


def read_chars(chars: list[Char]) -> tuple[str, float]:
    """Chuỗi biển số đã sửa và định dạng + độ tin cậy (thấp nhất trong các ký tự)."""
    kept = remove_duplicates(chars)
    if not kept:
        return "", 0.0
    lines = split_lines(kept)
    text = correct("".join(c.label for line in lines for c in line))
    top_len = len(lines[0]) if len(lines) == 2 else None
    return display(text, top_len), min(c.conf for c in kept)


def _iou(a: Box, b: Box) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0
