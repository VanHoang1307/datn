"""Sinh danh sách vị trí đỗ (ROI) cho camera PUCPR+ từ dữ liệu lịch sử.

Camera PUCPR+ cố định nên ô tô đỗ ở cùng một ô sẽ có hộp bao gần như trùng nhau
qua các ảnh. Script gom các hộp trong tập TRAIN theo IoU; mỗi cụm xuất hiện đủ
nhiều lần được coi là một vị trí đỗ. Tập TEST không được dùng, để còn đánh giá
độ chính xác xác định trạng thái ô đỗ một cách khách quan.

Chạy từ thư mục đồ án:
    python tools/generate_slots_pucpr.py
Kết quả: data/slots_pucpr.json (toạ độ chuẩn hoá 0..1).
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_DIR / "datasets" / "datasets" / "PUCPR+_devkit" / "data"
OUTPUT = PROJECT_DIR / "data" / "slots_pucpr.json"

IOU_MATCH = 0.5        # hộp thuộc cụm nếu IoU với tâm cụm >= ngưỡng này
MIN_SHARE = 0.08       # cụm phải xuất hiện trong >= 8% số ảnh train
MIN_ROW_SIZE = 4      # nhóm ít hơn số ô này được gộp vào hàng gần nhất



def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def read_boxes(path: Path) -> list[tuple[float, float, float, float]]:
    boxes = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        v = line.split()
        if len(v) == 5:
            x1, y1, x2, y2 = map(float, v[:4])
            if x2 > x1 and y2 > y1:
                boxes.append((x1, y1, x2, y2))
    return boxes


def main() -> None:
    train_ids = [s.strip() for s in (DATA_DIR / "ImageSets" / "train.txt").read_text().split() if s.strip()]
    first_image = next((DATA_DIR / "Images").glob(f"{train_ids[0]}.*"))
    with Image.open(first_image) as im:
        width, height = im.size

    clusters: list[dict] = []  # {sum:[4], n:int}
    for image_id in train_ids:
        for box in read_boxes(DATA_DIR / "Annotations" / f"{image_id}.txt"):
            best, best_iou = None, IOU_MATCH
            for c in clusters:
                center = [s / c["n"] for s in c["sum"]]
                score = iou(box, center)
                if score >= best_iou:
                    best, best_iou = c, score
            if best is None:
                clusters.append({"sum": list(box), "n": 1})
            else:
                best["sum"] = [s + b for s, b in zip(best["sum"], box)]
                best["n"] += 1

    min_hits = max(2, round(len(train_ids) * MIN_SHARE))
    rects = [[s / c["n"] for s in c["sum"]] for c in clusters if c["n"] >= min_hits]

    # Bỏ cụm trùng lặp (hai cụm chồng nhiều lên nhau) - giữ cụm xuất hiện nhiều hơn.
    rects.sort(key=lambda r: (r[2] - r[0]) * (r[3] - r[1]), reverse=True)
    kept: list[list[float]] = []
    for r in rects:
        if all(iou(r, k) < 0.3 for k in kept):
            kept.append(r)

    # Gom ô thành hàng: do phối cảnh camera, các hàng bị nghiêng nên không thể cắt
    # theo toạ độ y. Thay vào đó nối mỗi ô với ô láng giềng gần nhất bên phải
    # (cách nhau ít, lệch dọc ít); mỗi thành phần liên thông là một hàng.
    norm = [[r[0] / width, r[1] / height, r[2] / width, r[3] / height] for r in kept]
    parent = list(range(len(norm)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(norm):
        aw, ah, acy = a[2] - a[0], a[3] - a[1], (a[1] + a[3]) / 2
        best, best_gap = None, None
        for j, b in enumerate(norm):
            gap = b[0] - a[2]
            if j == i or b[0] <= a[0] or not (-0.6 * aw <= gap <= 2.0 * aw):
                continue
            if abs((b[1] + b[3]) / 2 - acy) > 0.7 * ah:
                continue
            if best_gap is None or gap < best_gap:
                best, best_gap = j, gap
        if best is not None:
            parent[find(i)] = find(best)

    groups: dict[int, list[list[float]]] = {}
    for i, r in enumerate(norm):
        groups.setdefault(find(i), []).append(r)
    big = [g for g in groups.values() if len(g) >= MIN_ROW_SIZE]
    # Ô lẻ (rìa ảnh, bị che) gộp vào hàng có ô gần tâm nhất.
    for g in groups.values():
        if len(g) >= MIN_ROW_SIZE:
            continue
        for r in g:
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            nearest = min(big, key=lambda row: min(
                ((o[0] + o[2]) / 2 - cx) ** 2 + ((o[1] + o[3]) / 2 - cy) ** 2 for o in row))
            nearest.append(r)
    rows = sorted(big, key=lambda g: sum((r[1] + r[3]) / 2 for r in g) / len(g))

    slots = []
    for row_index, row in enumerate(rows):
        row_letter = chr(ord("A") + row_index) if row_index < 26 else f"R{row_index}"
        for col_index, r in enumerate(sorted(row, key=lambda r: r[0]), 1):
            x1, y1, x2, y2 = (round(v, 5) for v in r)
            slots.append({
                "code": f"{row_letter}{col_index:02d}",
                "polygon": [[x1, y1], [x2, y1], [x2, y2], [x1, y2]],
            })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps({
        "source": "PUCPR+ train annotations",
        "frame_width": width,
        "frame_height": height,
        "train_images": len(train_ids),
        "min_hits": min_hits,
        "slots": slots,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Ảnh train: {len(train_ids)}, cụm thô: {len(clusters)}, vị trí đỗ: {len(slots)} trong {len(rows)} hàng")
    print(f"Đã ghi {OUTPUT}")


if __name__ == "__main__":
    main()
