"""Tạo ảnh và dữ liệu cho trang minh hoạ "YOLOv8m và YOLOv8n nhìn ảnh như thế nào" (docs/minh_hoa_yolo).

Chạy chính các mô hình của hệ thống trên một ảnh bãi (tập kiểm tra PUCPR+) và một ảnh cổng (data/demo_cong),
lấy đầu ra thô của đầu dự đoán (trước khi lọc ngưỡng và loại hộp trùng) để trang web vẽ lại từng bước.

Chạy:  python tools/make_yolo_explainer.py
Kết quả: docs/minh_hoa_yolo/img/* và docs/minh_hoa_yolo/data.js (trang index.html viết tay, đọc data.js).
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ultralytics import YOLO  # noqa: E402
from ultralytics.data.augment import LetterBox  # noqa: E402
from ultralytics.utils import ops  # noqa: E402

from app import config  # noqa: E402
from app.detector import draw_result  # noqa: E402
from app.occupancy import compute_slot_status  # noqa: E402
from app.plate_text import Char, correct, display, remove_duplicates, split_lines  # noqa: E402

OUT = ROOT / "docs" / "minh_hoa_yolo"
IMG = OUT / "img"
PARK = ROOT / "datasets" / "PUCPR+_YOLO" / "images" / "val" / "1855_Sunny.jpg"
GATE = ROOT / "data" / "demo_cong" / "CarLongPlate405.jpg"
MIN_SCORE = 0.10  # điểm thấp nhất xuất ra cho thanh kéo ngưỡng trên trang
NMS_IOU = 0.5     # ngưỡng loại hộp trùng mặc định khi suy luận của Ultralytics 8.4


def raw_predict(model, image, imgsz, **kw):
    """Chạy predict đúng như hệ thống, đồng thời lấy đầu ra thô của đầu dự đoán (lớp Detect).

    Đầu ra thô: với mỗi điểm dự đoán (mỗi ô của 3 lưới), hộp (cx, cy, w, h) theo điểm ảnh của ảnh đầu vào
    đã co + thêm viền, và điểm của từng lớp (0..1), chưa lọc ngưỡng, chưa loại hộp trùng.
    """
    model.predict(image, imgsz=imgsz, verbose=False, **kw)  # lần đầu: khởi tạo predictor
    head = model.predictor.model.model.model[-1]
    cap = {}

    def hook(_m, inp, out):
        cap["grids"] = [tuple(int(v) for v in t.shape[2:]) for t in inp[0]]
        cap["raw"] = out[0][0].detach().float().cpu().numpy()

    handle = head.register_forward_hook(hook)
    result = model.predict(image, imgsz=imgsz, verbose=False, **kw)[0]
    handle.remove()
    strides = [int(s) for s in head.stride.tolist()]
    in_h, in_w = cap["grids"][0][0] * strides[0], cap["grids"][0][1] * strides[0]
    letterboxed = LetterBox((imgsz, imgsz), auto=True, stride=32)(image=image)
    assert letterboxed.shape[:2] == (in_h, in_w), (letterboxed.shape, in_h, in_w)
    raw = cap["raw"]
    boxes = ops.xywh2xyxy(raw[:4].T.copy())
    scores = raw[4:]
    return result, letterboxed, dict(grids=cap["grids"], strides=strides, boxes=boxes, scores=scores)


def grid_data(info):
    """Điểm cao nhất và lớp của từng ô, tách theo 3 lưới."""
    best, cls = info["scores"].max(0), info["scores"].argmax(0)
    grids, start = [], 0
    for (rows, cols), stride in zip(info["grids"], info["strides"]):
        n = rows * cols
        grids.append({"stride": stride, "rows": rows, "cols": cols,
                      "score": [round(float(v), 3) for v in best[start:start + n]],
                      "cls": [int(c) for c in cls[start:start + n]]})
        start += n
    return grids


def candidates(info):
    """Các hộp có điểm >= MIN_SCORE: [x1, y1, x2, y2, điểm, lớp, lưới], toạ độ trên ảnh đầu vào."""
    best, cls = info["scores"].max(0), info["scores"].argmax(0)
    sizes = [r * c for r, c in info["grids"]]
    edges = np.cumsum([0] + sizes)
    out = []
    for i in np.where(best >= MIN_SCORE)[0]:
        g = int(np.searchsorted(edges, i, side="right") - 1)
        x1, y1, x2, y2 = (round(float(v), 1) for v in info["boxes"][i])
        out.append([x1, y1, x2, y2, round(float(best[i]), 3), int(cls[i]), g])
    out.sort(key=lambda c: -c[4])
    return out


def iou(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def greedy_nms(cands, conf):
    """Cùng thuật toán trang web dùng; để kiểm tra trang cho ra đúng số hộp như hệ thống."""
    kept = []
    for c in (c for c in cands if c[4] >= conf):
        if all(iou(c, k) <= NMS_IOU for k in kept):
            kept.append(c)
    return kept


def architecture(model):
    """Các lớp của phần trích đặc trưng (backbone, lớp 0-9): loại, số kênh ra, số khối lặp."""
    layers = []
    for i, m in enumerate(model.model.model[:10]):
        kind = type(m).__name__
        conv = getattr(m, "cv2", None) or m
        channels = conv.conv.out_channels if hasattr(conv, "conv") else None
        repeats = len(m.m) if hasattr(m, "m") and kind == "C2f" else 1
        layers.append({"i": i, "type": kind, "channels": channels, "repeats": repeats})
    params = sum(p.numel() for p in model.model.parameters())
    return {"layers": layers, "params": params}


FONT_BOLD = "C:/Windows/Fonts/arialbd.ttf"


def pixel_figure(letterboxed, box, path, cells=4, stride=8, scale=18):
    """Hình giải thích điểm ảnh: vùng cells × cells ô lưới quanh một xe (mỗi ô stride × stride điểm ảnh),
    phóng to scale lần; vạch mảnh giữa từng điểm ảnh, vạch trắng dày mỗi stride điểm ảnh (một ô lưới YOLO).
    Ghi thêm vùng đó ở đúng cỡ (tên tệp thêm _goc). Phần chữ giải thích nằm trong trang web."""
    from PIL import Image, ImageDraw, ImageFont
    n = cells * stride
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    x0 = int(min(max(0, round((cx - n / 2) / stride) * stride), letterboxed.shape[1] - n))
    y0 = int(min(max(0, round((cy - n / 2) / stride) * stride), letterboxed.shape[0] - n))
    patch = cv2.cvtColor(letterboxed[y0:y0 + n, x0:x0 + n], cv2.COLOR_BGR2RGB)
    Image.fromarray(patch).save(path.with_name(path.stem + "_goc.png"))
    big, pad = n * scale, 4
    canvas = Image.new("RGB", (big + 2 * pad, big + 2 * pad), (20, 20, 30))
    canvas.paste(Image.fromarray(patch).resize((big, big), Image.NEAREST), (pad, pad))
    draw = ImageDraw.Draw(canvas, "RGBA")
    for k in range(n + 1):  # vạch mảnh giữa từng điểm ảnh
        draw.line([(pad + k * scale, pad), (pad + k * scale, pad + big)], fill=(0, 0, 0, 55), width=1)
        draw.line([(pad, pad + k * scale), (pad + big, pad + k * scale)], fill=(0, 0, 0, 55), width=1)
    for k in range(0, n + 1, stride):  # vạch trắng dày: ranh giới ô lưới stride × stride
        for color, width in (((20, 20, 30), 6), ((255, 255, 255), 3)):
            draw.line([(pad + k * scale, pad), (pad + k * scale, pad + big)], fill=color, width=width)
            draw.line([(pad, pad + k * scale), (pad + big, pad + k * scale)], fill=color, width=width)
    bx1, by1, bx2, by2 = ((v - o) * scale + pad for v, o in zip(box, (x0, y0, x0, y0)))
    draw.rectangle([bx1, by1, bx2, by2], outline=(255, 215, 0), width=6)
    px, py = int(cx), int(cy)  # điểm A: tâm khung xe
    r, g, b = (int(v) for v in patch[py - y0, px - x0])
    ax, ay = pad + (px - x0) * scale, pad + (py - y0) * scale
    blue = (29, 43, 216)
    draw.rectangle([ax - 3, ay - 3, ax + scale + 3, ay + scale + 3], outline=blue, width=5)
    font = ImageFont.truetype(FONT_BOLD, 30)
    for label, (lx, ly) in (("A", (ax + scale + 8, ay - 40)), ("B", (pad + 10, pad + 10))):
        draw.rounded_rectangle([lx, ly, lx + 40, ly + 40], 7, fill=blue)
        draw.text((lx + 20, ly + 20), label, font=font, fill="white", anchor="mm")
    canvas.save(path)
    return {"size": n, "scale": scale, "rgb": [r, g, b], "box": [round(box[2] - box[0]), round(box[3] - box[1])]}


def grid_cell_figure(letterboxed, info, car, path, view=(12, 8), scale=9, top_scale=1.4):
    """Hình "một ô lưới 8 là gì": ảnh đầu vào kẻ lưới 80 × 48 ô, rồi phóng to vùng quanh một xe,
    tô ô chứa tâm xe và vẽ 4 khoảng cách mà ô đó dự đoán tới 4 cạnh khung xe (số liệu thật của mô hình)."""
    from PIL import Image, ImageDraw, ImageFont
    rows, cols = info["grids"][0]
    stride = info["strides"][0]
    n0 = rows * cols
    # Ô (thuộc lưới 8) đã sinh ra đúng khung xe này.
    i = int(np.argmin(np.abs(info["boxes"][:n0] - np.array(car[:4])).sum(1)))
    r, c = divmod(i, cols)
    x1, y1, x2, y2 = (float(v) for v in info["boxes"][i])
    ax, ay = (c + 0.5) * stride, (r + 0.5) * stride  # tâm ô
    dist = {"trai": ax - x1, "tren": ay - y1, "phai": x2 - ax, "duoi": y2 - ay}
    score = float(info["scores"][:, i].max())
    best, boxes = info["scores"].max(0)[:n0], info["boxes"][:n0]
    same = sum(1 for k in np.where(best >= config.DETECT_CONF)[0] if iou(boxes[k], (x1, y1, x2, y2)) >= 0.5)

    H, W = letterboxed.shape[:2]
    vc, vr = view
    c0 = int(min(max(0, c - vc // 2 + 1), cols - vc))
    r0 = int(min(max(0, r - vr // 2 + 1), rows - vr))
    font, fb = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 19), ImageFont.truetype(FONT_BOLD, 20)
    small = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 15)
    tw, th = int(W * top_scale), int(H * top_scale)
    zw, zh = vc * stride * scale, vr * stride * scale
    left, gap = 84, 16
    width = max(tw + 2 * gap, left + zw + gap)
    height = gap + 30 + th + 26 + 30 + 28 + zh + gap
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas, "RGBA")
    ink, blue = (20, 17, 15), (29, 43, 216)

    # 1) Toàn ảnh mô hình nhận, kẻ lưới.
    y = gap
    draw.text((gap, y), f"Ảnh mô hình nhận: {W} × {H} điểm ảnh, kẻ thành {cols} cột × {rows} hàng ô lưới 8",
              font=fb, fill=ink)
    y += 30
    top = Image.fromarray(cv2.cvtColor(letterboxed, cv2.COLOR_BGR2RGB)).resize((tw, th), Image.BILINEAR)
    canvas.paste(top, (gap, y))
    for k in range(cols + 1):
        draw.line([(gap + k * stride * top_scale, y), (gap + k * stride * top_scale, y + th)], fill=(255, 255, 255, 70))
    for k in range(rows + 1):
        draw.line([(gap, y + k * stride * top_scale), (gap + tw, y + k * stride * top_scale)], fill=(255, 255, 255, 70))
    zx0, zy0 = gap + c0 * stride * top_scale, y + r0 * stride * top_scale
    draw.rectangle([zx0, zy0, zx0 + vc * stride * top_scale, zy0 + vr * stride * top_scale], outline=blue, width=4)
    y += th + 26

    # 2) Phóng to vùng khung xanh.
    draw.text((gap, y), "Phóng to vùng khung xanh: mỗi ô có cạnh 8 điểm ảnh", font=fb, fill=ink)
    y += 30
    for k in range(vc):  # số cột (đếm từ 1)
        draw.text((left + (k + 0.5) * stride * scale, y + 12), f"cột {c0 + k + 1}", font=small, fill=(88, 92, 107), anchor="mm")
    y += 28
    patch = cv2.cvtColor(letterboxed[r0 * stride:(r0 + vr) * stride, c0 * stride:(c0 + vc) * stride], cv2.COLOR_BGR2RGB)
    canvas.paste(Image.fromarray(patch).resize((zw, zh), Image.NEAREST), (left, y))
    for k in range(vr):
        draw.text((left - 6, y + (k + 0.5) * stride * scale), f"hàng {r0 + k + 1}", font=small, fill=(88, 92, 107), anchor="rm")
    for k in range(vc + 1):
        draw.line([(left + k * stride * scale, y), (left + k * stride * scale, y + zh)], fill=(255, 255, 255, 200), width=2)
    for k in range(vr + 1):
        draw.line([(left, y + k * stride * scale), (left + zw, y + k * stride * scale)], fill=(255, 255, 255, 200), width=2)
    def to_zoom(px, py):
        return left + (px - c0 * stride) * scale, y + (py - r0 * stride) * scale
    cx1, cy1 = to_zoom(c * stride, r * stride)
    draw.rectangle([cx1, cy1, cx1 + stride * scale, cy1 + stride * scale], fill=blue + (90,), outline=blue, width=5)
    bx1, by1 = to_zoom(x1, y1)
    bx2, by2 = to_zoom(x2, y2)
    draw.rectangle([bx1, by1, bx2, by2], outline=(255, 215, 0), width=5)
    zx, zy = to_zoom(ax, ay)
    for (ex, ey), key, (ox, oy) in (((bx1, zy), "trai", (0, -16)), ((bx2, zy), "phai", (0, -16)),
                                     ((zx, by1), "tren", (30, 0)), ((zx, by2), "duoi", (30, 0))):
        for col, wd in (((255, 255, 255), 7), (blue, 3)):
            draw.line([(zx, zy), (ex, ey)], fill=col, width=wd)
        lx, ly = (zx + ex) / 2 + ox, (zy + ey) / 2 + oy
        label = f"{dist[key]:.0f}".replace(".", ",")
        draw.rounded_rectangle([lx - 17, ly - 13, lx + 17, ly + 13], 5, fill=(255, 255, 255, 235))
        draw.text((lx, ly), label, font=fb, fill=blue, anchor="mm")
    draw.ellipse([zx - 7, zy - 7, zx + 7, zy + 7], fill="white", outline=blue, width=3)
    canvas.save(path)
    return {"row": r + 1, "col": c + 1, "x": [c * stride, c * stride + stride - 1], "y": [r * stride, r * stride + stride - 1],
            "score": round(score, 2), "dist": {k: round(v) for k, v in dist.items()},
            "box": [round(x2 - x1), round(y2 - y1)], "same_car_cells": same, "cells": rows * cols}


def three_grids_figure(letterboxed, car, path, cars=(), size=96, scale=4):
    """Cùng một vùng size × size điểm ảnh quanh một xe, chia theo 3 lưới của YOLOv8 (ô 8, 16, 32) đặt cạnh nhau;
    tô ô chứa tâm xe ở mỗi lưới để thấy ô 8 nhỏ nhất, ô 32 to nhất."""
    from PIL import Image, ImageDraw, ImageFont
    cx, cy = (car[0] + car[2]) / 2, (car[1] + car[3]) / 2
    # Ô 32 chứa tâm xe nằm giữa vùng 3 × 3 ô 32.
    x0 = int(min(max(0, (cx // 32 - 1) * 32), letterboxed.shape[1] - size))
    y0 = int(min(max(0, (cy // 32 - 1) * 32), letterboxed.shape[0] - size))
    patch = cv2.cvtColor(letterboxed[y0:y0 + size, x0:x0 + size], cv2.COLOR_BGR2RGB)
    big = size * scale
    gap, head, foot = 26, 40, 64
    canvas = Image.new("RGB", (3 * big + 4 * gap, head + big + foot), "white")
    draw = ImageDraw.Draw(canvas, "RGBA")
    fb = ImageFont.truetype(FONT_BOLD, 22)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 19)
    blue, ink, mute = (29, 43, 216), (20, 17, 15), (88, 92, 107)
    for j, stride in enumerate((8, 16, 32)):
        left = gap + j * (big + gap)
        draw.text((left + big / 2, head / 2), f"Lưới ô {stride}", font=fb, fill=ink, anchor="mm")
        canvas.paste(Image.fromarray(patch).resize((big, big), Image.NEAREST), (left, head))
        for k in range(0, size + 1, stride):
            for col, wd in (((20, 20, 30), 5), ((255, 255, 255), 3)):
                draw.line([(left + k * scale, head), (left + k * scale, head + big)], fill=col, width=wd)
                draw.line([(left, head + k * scale), (left + big, head + k * scale)], fill=col, width=wd)
        gx, gy = int(cx // stride) * stride - x0, int(cy // stride) * stride - y0
        draw.rectangle([left + gx * scale, head + gy * scale, left + (gx + stride) * scale, head + (gy + stride) * scale],
                       fill=blue + (80,), outline=blue, width=5)
        draw.rectangle([left + (car[0] - x0) * scale, head + (car[1] - y0) * scale,
                        left + (car[2] - x0) * scale, head + (car[3] - y0) * scale], outline=(255, 215, 0), width=4)
        per = (size // stride) ** 2
        draw.text((left + big / 2, head + big + 20), f"mỗi ô {stride} × {stride} = {stride * stride} điểm ảnh",
                  font=font, fill=ink, anchor="mm")
        draw.text((left + big / 2, head + big + 46), f"vùng này có {per} ô · cả ảnh "
                  f"{letterboxed.shape[1] // stride * (letterboxed.shape[0] // stride):,} ô".replace(",", "."),
                  font=font, fill=mute, anchor="mm")
    canvas.save(path)
    # Bao nhiêu ô chứa tâm của từ 2 xe trở lên (một ô chỉ báo được một khung).
    crowded = {}
    for stride in (8, 16, 32):
        cells = {}
        for b in cars:
            key = (int((b[0] + b[2]) / 2 // stride), int((b[1] + b[3]) / 2 // stride))
            cells[key] = cells.get(key, 0) + 1
        crowded[stride] = {"o_co_tu_2_xe": sum(1 for v in cells.values() if v >= 2),
                           "xe_trong_o_do": sum(v for v in cells.values() if v >= 2)}
    return crowded


def learn_vs_run_figure(letterboxed, info, car, truth, path, cars=(), view=6, scale=12):
    """Hình "làm sao ô biết có tâm xe": bên trái là lúc học (khung nhãn do người vẽ; điểm mỗi ô lưới 8 được dạy phải báo,
    tính bằng đúng bộ chia việc TaskAlignedAssigner mà Ultralytics dùng khi huấn luyện), bên phải là lúc chạy
    (điểm thật mỗi ô tự báo). truth, cars: khung nhãn và khung tìm được, xyxy theo toạ độ ảnh đầu vào."""
    import torch
    from PIL import Image, ImageDraw, ImageFont
    from ultralytics.utils.tal import TaskAlignedAssigner
    strides = info["strides"]
    anchors = np.concatenate([np.stack(np.meshgrid((np.arange(w) + .5) * st, (np.arange(h) + .5) * st), -1).reshape(-1, 2)
                              for (h, w), st in zip(info["grids"], strides)])
    nc = info["scores"].shape[0]
    assigner = TaskAlignedAssigner(topk=10, num_classes=nc, alpha=0.5, beta=6.0, stride=list(strides))
    _, _, t_scores, fg, t_idx = assigner(torch.tensor(info["scores"].T, dtype=torch.float32)[None],
                                         torch.tensor(info["boxes"], dtype=torch.float32)[None],
                                         torch.tensor(anchors, dtype=torch.float32), torch.zeros(1, len(truth), 1),
                                         torch.tensor(truth, dtype=torch.float32)[None], torch.ones(1, len(truth), 1))
    fg, t_idx = fg[0].numpy(), t_idx[0].numpy()
    target = np.where(fg, t_scores[0].max(-1).values.numpy(), 0.0)
    g = int(np.argmax([iou(t, car[:4]) for t in truth]))  # khung nhãn của chính chiếc xe này
    edges = np.cumsum([0] + [h * w for h, w in info["grids"]])
    mine = fg & (t_idx == g)
    per_grid = {st: int(mine[edges[k]:edges[k + 1]].sum()) for k, st in enumerate(strides)}

    rows, cols = info["grids"][0]
    st = strides[0]
    n0 = edges[1]
    score8 = info["scores"].max(0)[:n0]
    win = int(np.argmin(np.abs(info["boxes"][:n0] - np.array(car[:4])).sum(1)))  # ô sinh ra khung xe này
    cx, cy = (car[0] + car[2]) / 2, (car[1] + car[3]) / 2
    c0 = int(min(max(0, cx // st - view // 2 + 1), cols - view))
    r0 = int(min(max(0, cy // st - view // 2 + 1), rows - view))
    patch = cv2.cvtColor(letterboxed[r0 * st:(r0 + view) * st, c0 * st:(c0 + view) * st], cv2.COLOR_BGR2RGB)
    big, cell = view * st * scale, st * scale
    gap, head = 26, 70
    canvas = Image.new("RGB", (2 * big + 3 * gap, head + big + gap), "white")
    cdraw = ImageDraw.Draw(canvas)
    fb = ImageFont.truetype(FONT_BOLD, 22)
    font = ImageFont.truetype("C:/Windows/Fonts/arial.ttf", 18)
    num = ImageFont.truetype(FONT_BOLD, 21)
    ink, mute, blue, green, gold = (20, 17, 15), (88, 92, 107), (29, 43, 216), (0, 150, 70), (255, 200, 0)
    vn = lambda v: f"{v:.2f}".replace(".", ",")
    titles = (("1. Lúc học: người đã vẽ khung nhãn (xanh lá)", "Số trong ô: điểm ô đó bị bắt phải báo"),
              ("2. Lúc chạy: không có nhãn, mỗi ô tự chấm", "Số trong ô: điểm ô đó tự báo; khung vàng: xe tìm được"))
    to_panel = lambda box: [(v - o) * scale for v, o in zip(box, (c0 * st, r0 * st, c0 * st, r0 * st))]
    for j in range(2):
        left = gap + j * (big + gap)
        cdraw.text((left, 8), titles[j][0], font=fb, fill=ink)
        cdraw.text((left, 38), titles[j][1], font=font, fill=mute)
        img = Image.fromarray(patch).resize((big, big), Image.NEAREST)
        panel = Image.blend(img, Image.new("RGB", img.size, "white"), 0.3)
        draw = ImageDraw.Draw(panel, "RGBA")
        tint = blue if j == 0 else (235, 160, 0)
        for rr in range(view):
            for cc in range(view):
                k = (r0 + rr) * cols + (c0 + cc)
                v = float(target[k] if j == 0 else score8[k])
                x, y = cc * cell, rr * cell
                if v >= 0.005:
                    draw.rectangle([x, y, x + cell, y + cell], fill=tint + (int(35 + 120 * v),))
                    draw.text((x + cell / 2, y + cell / 2), vn(v), font=num, fill=ink, anchor="mm",
                              stroke_width=3, stroke_fill="white")
                else:
                    draw.text((x + cell / 2, y + cell / 2), "0", font=font, fill=mute, anchor="mm")
        for k in range(view + 1):
            for col, wd in (((20, 20, 30), 4), ((255, 255, 255), 2)):
                draw.line([(k * cell, 0), (k * cell, big)], fill=col, width=wd)
                draw.line([(0, k * cell), (big, k * cell)], fill=col, width=wd)
        for box in (truth if j == 0 else cars):
            draw.rectangle(to_panel(box[:4]), outline=green if j == 0 else gold, width=3)
        draw.rectangle(to_panel(truth[g] if j == 0 else car[:4]), outline=green if j == 0 else gold, width=6)
        if j == 1:
            wr, wc = divmod(win, cols)
            x, y = (wc - c0) * cell, (wr - r0) * cell
            draw.rectangle([x, y, x + cell, y + cell], outline=blue, width=6)
        canvas.paste(panel, (left, head))
    canvas.save(path)
    return {"o_duoc_giao": per_grid, "nhan_wh": [round(truth[g][2] - truth[g][0]), round(truth[g][3] - truth[g][1])],
            "iou_nhan_va_khung": round(iou(truth[g], car[:4]), 2), "diem_o_thang": round(float(score8[win]), 2),
            "diem_day_o_thang": round(float(target[win]), 2), "o_luoi8_duoc_day_khac_0": int((target[:n0] > 0).sum()),
            "o_luoi8_bao_tu_0_35": int((score8 >= 0.35).sum()), "o_luoi8": int(n0)}


# ------------------------------------------------------------------ hình cho tài liệu PDF giải thích thuật toán
ARIAL = "C:/Windows/Fonts/arial.ttf"


def _fonts(*sizes):
    from PIL import ImageFont
    return [ImageFont.truetype(FONT_BOLD if bold else ARIAL, size) for size, bold in sizes]


def _rgb(img):
    from PIL import Image
    return Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))


def heat_figure(letterboxed, info, path, conf, scale=2):
    """Ảnh đầu vào làm tối, tô vàng các ô lưới 8 có điểm >= conf (đậm theo điểm); conf=None: tô mọi ô theo điểm."""
    from PIL import Image, ImageDraw
    rows, cols = info["grids"][0]
    st = info["strides"][0]
    score = info["scores"].max(0)[:rows * cols].reshape(rows, cols)
    H, W = letterboxed.shape[:2]
    img = _rgb(letterboxed).resize((W * scale, H * scale), Image.BILINEAR)
    img = Image.blend(img, Image.new("RGB", img.size, (0, 0, 0)), 0.5)
    draw = ImageDraw.Draw(img, "RGBA")
    for r in range(rows):
        for c in range(cols):
            v = float(score[r, c])
            if conf is None or v >= conf:
                alpha = int(235 * v) if conf is None else int(70 + 160 * v)
                draw.rectangle([c * st * scale, r * st * scale, (c + 1) * st * scale - 1, (r + 1) * st * scale - 1],
                               fill=(255, 215, 0, alpha))
    img.save(path)
    return int((score >= (conf or 0)).sum())


def nms_figure(letterboxed, cands, kept, car, path, conf, size=(160, 96), scale=5):
    """Cùng một vùng ảnh: trái là mọi khung có điểm >= conf, phải là khung còn lại sau NMS."""
    from PIL import Image, ImageDraw
    H, W = letterboxed.shape[:2]
    cx, cy = (car[0] + car[2]) / 2, (car[1] + car[3]) / 2
    x0 = int(min(max(0, cx - size[0] / 2), W - size[0]))
    y0 = int(min(max(0, cy - size[1] / 2), H - size[1]))
    inside = lambda b: x0 <= (b[0] + b[2]) / 2 < x0 + size[0] and y0 <= (b[1] + b[3]) / 2 < y0 + size[1]
    before = [b for b in cands if b[4] >= conf and inside(b)]
    after = [b for b in kept if inside(b)]
    groups = {id(k): 0 for k in after}
    for b in before:  # mỗi khung gán cho xe (khung được giữ) trùng nó nhiều nhất
        if after:
            groups[id(max(after, key=lambda k: iou(b, k)))] += 1
    fb, font = _fonts((24, True), (19, False))
    pw, ph = size[0] * scale, size[1] * scale
    gap, head = 24, 44
    canvas = Image.new("RGB", (2 * pw + 3 * gap, head + ph + gap), "white")
    cd = ImageDraw.Draw(canvas)
    titles = (f"Trước NMS: {len(before)} khung có điểm ≥ {vn2(conf)}", f"Sau NMS: còn {len(after)} khung, mỗi xe một khung")
    patch = _rgb(letterboxed[y0:y0 + size[1], x0:x0 + size[0]]).resize((pw, ph), Image.NEAREST)
    for j, boxes in enumerate((before, after)):
        left = gap + j * (pw + gap)
        cd.text((left, 8), titles[j], font=fb, fill=(20, 17, 15))
        panel = Image.blend(patch, Image.new("RGB", patch.size, "white"), 0.2)
        d = ImageDraw.Draw(panel, "RGBA")
        for b in boxes:
            xy = [(b[0] - x0) * scale, (b[1] - y0) * scale, (b[2] - x0) * scale, (b[3] - y0) * scale]
            d.rectangle(xy, outline=(255, 200, 0, 150 if j == 0 else 255), width=2 if j == 0 else 4)
        for k in after:  # nhãn trên mỗi xe: trái = số khung gần trùng của xe đó, phải = điểm khung được giữ
            label = str(groups[id(k)]) + " khung" if j == 0 else vn2(k[4])
            bx, by = ((k[0] + k[2]) / 2 - x0) * scale, (k[1] - y0) * scale
            tw_ = d.textlength(label, font=font) + 14
            d.rounded_rectangle([bx - tw_ / 2, by - 26, bx + tw_ / 2, by - 2], 6, fill=(29, 43, 216, 235))
            d.text((bx, by - 14), label, font=font, fill="white", anchor="mm")
        canvas.paste(panel, (left, head))
    canvas.save(path)
    return {"truoc": len(before), "sau": len(after), "moi_xe": sorted(groups.values())}


def vn2(v):
    return f"{v:.2f}".replace(".", ",")


def conv_figure(letterboxed, car, path, scale=30):
    """Vùng ảnh xám quanh mép nóc xe, đánh dấu hai cửa sổ 3 × 3: một chỗ phẳng, một chỗ có cạnh."""
    from PIL import Image, ImageDraw
    gray = cv2.cvtColor(letterboxed, cv2.COLOR_BGR2GRAY)
    cy = int((car[1] + car[3]) / 2)
    gray_i = gray.astype(int)
    kernel = np.array([[-1, 0, 1]] * 3)
    row = {x: int((gray_i[cy - 1:cy + 2, x - 1:x + 2] * kernel).sum()) for x in range(int(car[0]) + 3, int(car[2]))}
    edge = min(row, key=lambda x: row[x])          # chỗ đổi màu mạnh nhất (sáng -> tối)
    flat = min((x for x in row if x < edge - 2), key=lambda x: abs(row[x]))  # chỗ phẳng nhất trên nóc xe
    x0, y0, w, h = int(car[0]) - 2, cy - 7, int(car[2]) - int(car[0]) + 5, 15
    img = Image.fromarray(gray[y0:y0 + h, x0:x0 + w]).convert("RGB").resize((w * scale, h * scale), Image.NEAREST)
    d = ImageDraw.Draw(img)
    for k in range(w + 1):
        d.line([(k * scale, 0), (k * scale, h * scale)], fill=(120, 120, 120), width=1)
    for k in range(h + 1):
        d.line([(0, k * scale), (w * scale, k * scale)], fill=(120, 120, 120), width=1)
    fb, = _fonts((30, True))
    for label, x in (("1", flat), ("2", edge)):
        bx, by = (x - 1 - x0) * scale, (cy - 1 - y0) * scale
        for col, wd in (((255, 255, 255), 9), ((29, 43, 216), 5)):
            d.rectangle([bx, by, bx + 3 * scale, by + 3 * scale], outline=col, width=wd)
        d.rounded_rectangle([bx + 3 * scale / 2 - 20, by - 50, bx + 3 * scale / 2 + 20, by - 10], 7, fill=(29, 43, 216))
        d.text((bx + 3 * scale / 2, by - 30), label, font=fb, fill="white", anchor="mm")
    img.save(path)
    win = lambda x: gray_i[cy - 1:cy + 2, x - 1:x + 2].tolist()
    return {"phang": {"x": flat, "o": win(flat), "kq": row[flat]}, "canh": {"x": edge, "o": win(edge), "kq": row[edge]}}


def layers_figure(path, shapes_m, shapes_n):
    """Ảnh co dần, số kênh tăng dần qua phần xương sống (đo trên ảnh bãi 640 × 384)."""
    from PIL import Image, ImageDraw
    fb, font, small = _fonts((28, True), (25, False), (23, False))
    stages = [("Ảnh vào", 640, 384, 3, 3, "")] + [(f"Lớp {a}", w, h, cm, cn, note) for a, w, h, cm, cn, note in shapes_m]
    k = 0.42
    gap = 34
    col = lambda w: max(int(w * k) + 20, 190)
    total_w = sum(col(w) for _, w, *_ in stages) + gap * (len(stages) + 1)
    H = int(384 * k) + 260
    canvas = Image.new("RGB", (total_w, H), "white")
    d = ImageDraw.Draw(canvas)
    x = gap
    mid = 30 + int(384 * k) // 2
    colors = [(200, 205, 230), (168, 178, 235), (136, 150, 240), (100, 118, 240), (64, 84, 232), (29, 43, 216)]
    for i, (name, w, h, cm, cn, note) in enumerate(stages):
        rw, rh = int(w * k), int(h * k)
        depth = 4 + int(14 * np.log2(max(cm, 3)) / np.log2(576))
        for t in range(depth, -1, -2):  # vẽ chồng nhiều lớp mỏng: gợi ý "nhiều kênh"
            d.rectangle([x + t, mid - rh // 2 - t, x + t + rw, mid + rh // 2 - t], fill=colors[i], outline="white")
        d.text((x + rw / 2, mid + int(384 * k) // 2 + 20), name, font=fb, fill=(20, 17, 15), anchor="mm")
        d.text((x + rw / 2, mid + int(384 * k) // 2 + 54), f"{w} × {h}", font=font, fill=(20, 17, 15), anchor="mm")
        d.text((x + rw / 2, mid + int(384 * k) // 2 + 86), f"m: {cm} kênh", font=font, fill=(20, 17, 15), anchor="mm")
        d.text((x + rw / 2, mid + int(384 * k) // 2 + 116), f"n: {cn} kênh", font=small, fill=(88, 92, 107), anchor="mm")
        if note:
            d.text((x + rw / 2, mid + int(384 * k) // 2 + 152), note, font=fb, fill=(29, 43, 216), anchor="mm")
        cw = col(w)
        if i < len(stages) - 1:
            ax = x + cw
            d.line([(ax - 8, mid), (ax + gap - 12, mid)], fill=(88, 92, 107), width=3)
            d.polygon([(ax + gap - 4, mid), (ax + gap - 16, mid - 8), (ax + gap - 16, mid + 8)], fill=(88, 92, 107))
        x += cw + gap
    canvas.save(path)


def pipeline_figure(path, park, letterboxed, heat_all_path, cands, kept, n_cells, conf):
    """Sơ đồ toàn luồng: 6 bước, ảnh thật ở mỗi bước."""
    from PIL import Image, ImageDraw
    fb, font, num = _fonts((22, True), (19, False), (22, True))
    tw, th = 420, 252
    gap, top = 46, 10
    canvas = Image.new("RGB", (3 * tw + 4 * gap, 2 * (th + 120) + top), "white")
    d = ImageDraw.Draw(canvas)
    lb_rgb = _rgb(letterboxed)
    boxes_img = lb_rgb.copy()
    bd = ImageDraw.Draw(boxes_img)
    for b in kept:
        bd.rectangle(b[:4], outline=(255, 215, 0), width=2)
    passed = [b for b in cands if b[4] >= conf]
    many = lb_rgb.copy()
    md = ImageDraw.Draw(many, "RGBA")
    for b in passed:
        md.rectangle(b[:4], outline=(255, 215, 0, 110), width=1)
    net = Image.new("RGB", (tw, th), (244, 245, 250))
    nd = ImageDraw.Draw(net)
    for i, (label, col) in enumerate((("Xương sống", (136, 150, 240)), ("Cổ", (64, 84, 232)), ("Đầu", (29, 43, 216)))):
        y = 26 + i * 76
        nd.rounded_rectangle([60, y, tw - 60, y + 56], 10, fill=col)
        nd.text((tw / 2, y + 28), label, font=fb, fill="white", anchor="mm")
        if i < 2:
            nd.polygon([(tw / 2 - 9, y + 60), (tw / 2 + 9, y + 60), (tw / 2, y + 72)], fill=(88, 92, 107))
    steps = [
        (_rgb(park), "Ảnh camera", "1280 × 720 điểm ảnh"),
        (lb_rgb, "Thu nhỏ, thêm viền", "640 × 384 điểm ảnh"),
        (net, "Mạng YOLOv8m", "trích đặc trưng, trộn, dự đoán"),
        (Image.open(heat_all_path), "Mỗi ô báo điểm và khung", f"{n_cells:,} ô ở 3 lưới".replace(",", ".")),
        (many, f"Giữ khung có điểm ≥ {vn2(conf)}", f"còn {len(passed)} khung"),
        (boxes_img, "Bỏ khung trùng (NMS)", f"còn {len(kept)} xe"),
    ]
    for i, (img, title, sub) in enumerate(steps):
        r, c = divmod(i, 3)
        x, y = gap + c * (tw + gap), top + r * (th + 120)
        im = img.copy()
        im.thumbnail((tw, th))
        canvas.paste(im, (x + (tw - im.width) // 2, y + (th - im.height) // 2))
        d.rounded_rectangle([x - 6, y - 6, x + 30, y + 30], 7, fill=(29, 43, 216))
        d.text((x + 12, y + 12), str(i + 1), font=num, fill="white", anchor="mm")
        d.text((x + tw / 2, y + th + 30), title, font=fb, fill=(20, 17, 15), anchor="mm")
        d.text((x + tw / 2, y + th + 60), sub, font=font, fill=(88, 92, 107), anchor="mm")
        if c < 2:
            ax, ay = x + tw + 8, y + th / 2
            d.line([(ax, ay), (ax + gap - 20, ay)], fill=(88, 92, 107), width=4)
            d.polygon([(ax + gap - 14, ay), (ax + gap - 26, ay - 9), (ax + gap - 26, ay + 9)], fill=(88, 92, 107))
    canvas.save(path)


def chars_figure(plate_input, kept, names, path, scale=4):
    """Ảnh biển số đưa vào mô hình ký tự, mỗi ký tự một khung, ghi nhãn, độ tin cậy và thứ tự đọc."""
    from PIL import Image, ImageDraw
    H, W = plate_input.shape[:2]
    img = _rgb(plate_input).resize((W * scale, H * scale), Image.NEAREST)
    d = ImageDraw.Draw(img, "RGBA")
    fb, font = _fonts((26, True), (18, False))
    chars = [Char(tuple(k[:4]), str(names[int(k[5])]), float(k[4])) for k in kept]
    order = [c for line in split_lines(remove_duplicates(chars)) for c in line]
    for i, ch in enumerate(order, 1):
        x1, y1, x2, y2 = (v * scale for v in ch.box)
        d.rectangle([x1, y1, x2, y2], outline=(255, 200, 0), width=4)
        d.rounded_rectangle([x1, y1 - 34, x1 + 34, y1 - 2], 6, fill=(29, 43, 216))
        d.text((x1 + 17, y1 - 18), str(i), font=fb, fill="white", anchor="mm")
        d.text(((x1 + x2) / 2, y2 + 18), f"{ch.label} {vn2(ch.conf)}", font=font, fill=(29, 43, 216), anchor="mm",
               stroke_width=3, stroke_fill="white")
    img.save(path)
    return [(c.label, round(c.conf, 2), [round(v, 1) for v in c.box]) for c in order]


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    jpg = [cv2.IMWRITE_JPEG_QUALITY, 88]
    data = {"nms_iou": NMS_IOU, "min_score": MIN_SCORE}

    # ---- Ảnh bãi: YOLOv8m tìm ô tô ----
    park = cv2.imread(str(PARK))
    car_model = YOLO(str(config.MODEL_PATH), task="detect")
    res, lb, info = raw_predict(car_model, park, config.DETECT_IMGSZ, conf=config.DETECT_CONF)
    cands = candidates(info)
    kept = greedy_nms(cands, config.DETECT_CONF)
    assert len(kept) == len(res.boxes), (len(kept), len(res.boxes))
    cv2.imwrite(str(IMG / "bai_dau_vao.jpg"), lb, jpg)
    cars = [(tuple(float(v) for v in b), float(c)) for b, c in zip(res.boxes.xyxy.tolist(), res.boxes.conf.tolist())]
    slots_file = json.loads((ROOT / "data" / "slots_pucpr.json").read_text(encoding="utf-8"))
    slots = [(s["code"], s["polygon"]) for s in slots_file["slots"]]
    h, w = park.shape[:2]
    slot_results = compute_slot_status(slots, cars, w, h)
    out = draw_result(park, slots, slot_results, cars)
    cv2.imwrite(str(IMG / "bai_ket_qua.jpg"), out, jpg)
    sizes = sorted(((k[2] - k[0]) * (k[3] - k[1]), k) for k in kept)
    median_car = sizes[len(sizes) // 2][1]
    pixel_info = pixel_figure(lb, median_car, IMG / "bai_diem_anh.png")
    car8 = median_car if median_car[6] == 0 else sorted((k for k in kept if k[6] == 0), key=lambda k: (k[2] - k[0]) * (k[3] - k[1]))[sum(1 for k in kept if k[6] == 0) // 2]
    cell_info = grid_cell_figure(lb, info, car8, IMG / "bai_o_luoi.png")
    print("Ô lưới minh hoạ:", cell_info)
    print("Ô chứa tâm từ 2 xe:", three_grids_figure(lb, car8, IMG / "bai_ba_luoi.png", kept))
    r_lb = min(lb.shape[0] / park.shape[0], lb.shape[1] / park.shape[1])
    pad_x, pad_y = (lb.shape[1] - round(park.shape[1] * r_lb)) / 2, (lb.shape[0] - round(park.shape[0] * r_lb)) / 2
    truth_lb = []
    for line in (PARK.parent.parent.parent / "labels" / "val" / (PARK.stem + ".txt")).read_text().splitlines():
        if line.strip():
            _, tx, ty, tw, th = map(float, line.split())
            W0, H0 = park.shape[1], park.shape[0]
            truth_lb.append([(tx - tw / 2) * W0 * r_lb + pad_x, (ty - th / 2) * H0 * r_lb + pad_y,
                             (tx + tw / 2) * W0 * r_lb + pad_x, (ty + th / 2) * H0 * r_lb + pad_y])
    print("Học và chạy:", learn_vs_run_figure(lb, info, car8, truth_lb, IMG / "bai_hoc_va_chay.png", kept))
    pdf = {}
    pdf["o_sang"] = heat_figure(lb, info, IMG / "pdf_o_sang.png", config.DETECT_CONF)
    pdf["nms"] = nms_figure(lb, cands, kept, car8, IMG / "pdf_nms.png", config.DETECT_CONF)
    pdf["loc"] = conv_figure(lb, car8, IMG / "pdf_phep_loc.png")
    net_m = car_model.model.model
    net_n = YOLO(str(config.PLATE_MODEL_PATH), task="detect").model.model
    ch = lambda net, i: (net[i].cv2 if type(net[i]).__name__ in ("C2f", "SPPF") else net[i]).conv.out_channels
    H0, W0 = lb.shape[:2]
    stages = [("0", W0 // 2, H0 // 2, 0, ""), ("1–2", W0 // 4, H0 // 4, 2, ""), ("3–4", W0 // 8, H0 // 8, 4, "→ lưới ô 8"),
              ("5–6", W0 // 16, H0 // 16, 6, "→ lưới ô 16"), ("7–9", W0 // 32, H0 // 32, 9, "→ lưới ô 32")]
    layers_figure(IMG / "pdf_cac_lop.png", [(a, w_, h_, ch(net_m, i), ch(net_n, i), note) for a, w_, h_, i, note in stages], None)
    heat_figure(lb, info, IMG / "pdf_diem_moi_o.png", None)
    pipeline_figure(IMG / "pdf_toan_luong.png", park, lb, IMG / "pdf_diem_moi_o.png", cands, kept,
                    sum(r_ * c_ for r_, c_ in info["grids"]), config.DETECT_CONF)
    print("Hình cho PDF:", pdf)
    widths = sorted(k[2] - k[0] for k in kept)
    heights = sorted(k[3] - k[1] for k in kept)
    labels = (PARK.parent.parent.parent / "labels" / "val" / (PARK.stem + ".txt"))
    data["park"] = {
        "image": "img/bai_dau_vao.jpg", "w": lb.shape[1], "h": lb.shape[0], "orig": [w, h],
        "conf": config.DETECT_CONF, "grids": grid_data(info), "cands": cands,
        "found": len(kept), "truth": sum(1 for line in labels.read_text().splitlines() if line.strip()),
        "slots": len(slot_results), "occupied": sum(r.occupied for r in slot_results),
        "car_px": [round(widths[len(widths) // 2]), round(heights[len(heights) // 2])],
        "pixel": pixel_info,
        "cell": cell_info,
    }
    print(f"Bãi: {len(cands)} hộp ≥ {MIN_SCORE}, {sum(c[4] >= config.DETECT_CONF for c in cands)} hộp ≥ "
          f"{config.DETECT_CONF}, sau NMS {len(kept)} (hệ thống {len(res.boxes)}); ô có xe "
          f"{data['park']['occupied']}/{len(slot_results)}")

    # ---- Ảnh cổng: YOLOv8n tìm biển số, YOLOv8n tìm ký tự ----
    gate = cv2.imread(str(GATE))
    plate_model = YOLO(str(config.PLATE_MODEL_PATH), task="detect")
    pres, plb, pinfo = raw_predict(plate_model, gate, config.PLATE_IMGSZ, conf=config.PLATE_CONF)
    pc = candidates(pinfo)
    pkept = greedy_nms(pc, config.PLATE_CONF)
    assert len(pkept) == len(pres.boxes), (len(pkept), len(pres.boxes))
    cv2.imwrite(str(IMG / "cong_goc.jpg"), gate, jpg)
    cv2.imwrite(str(IMG / "cong_dau_vao.jpg"), plb, jpg)
    x1, y1, x2, y2 = max(zip(pres.boxes.xyxy.tolist(), pres.boxes.conf.tolist()), key=lambda b: b[1])[0]
    gh, gw = gate.shape[:2]
    mx, my = (x2 - x1) * 0.06, (y2 - y1) * 0.12  # nới vùng cắt như app/plate_reader.py
    crop = gate[max(0, int(y1 - my)):min(gh, int(y2 + my) + 1), max(0, int(x1 - mx)):min(gw, int(x2 + mx) + 1)]
    char_model = YOLO(str(config.CHAR_MODEL_PATH), task="detect")
    cres, clb, cinfo = raw_predict(char_model, crop, config.CHAR_IMGSZ, conf=config.CHAR_CONF, agnostic_nms=True)
    cc = candidates(cinfo)
    ckept = greedy_nms(cc, config.CHAR_CONF)
    assert len(ckept) == len(cres.boxes), (len(ckept), len(cres.boxes))
    cv2.imwrite(str(IMG / "bien_so_dau_vao.png"), clb)
    names = char_model.names
    chars = [Char(tuple(b), str(names[int(c)]), float(s)) for b, c, s in zip(
        cres.boxes.xyxy.tolist(), cres.boxes.cls.tolist(), cres.boxes.conf.tolist())]
    unique = remove_duplicates(chars)
    lines = split_lines(unique)
    joined = "".join(c.label for line in lines for c in line)
    fixed = correct(joined)
    shown = display(fixed, len(lines[0]) if len(lines) == 2 else None)
    print("Ký tự theo thứ tự đọc:", chars_figure(clb, ckept, names, IMG / "pdf_ky_tu.png"))
    data["gate"] = {
        "orig": "img/cong_goc.jpg", "orig_size": [gw, gh],
        "image": "img/cong_dau_vao.jpg", "w": plb.shape[1], "h": plb.shape[0],
        "conf": config.PLATE_CONF, "grids": grid_data(pinfo), "cands": pc, "found": len(pkept),
        "plate_box": [round(v, 1) for v in (x1, y1, x2, y2)], "crop_size": [crop.shape[1], crop.shape[0]],
    }
    data["chars"] = {
        "image": "img/bien_so_dau_vao.png", "w": clb.shape[1], "h": clb.shape[0],
        "conf": config.CHAR_CONF, "names": [names[i] for i in range(len(names))],
        "grids": grid_data(cinfo), "cands": cc, "found": len(ckept),
        "order": [[c.label for c in line] for line in lines], "removed": len(chars) - len(unique),
        "joined": joined, "corrected": fixed, "display": shown,
        "min_conf": round(min(c.conf for c in unique), 2),
    }
    print(f"Cổng: {len(pc)} hộp biển ≥ {MIN_SCORE}, sau NMS {len(pkept)}; ký tự: {len(cc)} hộp ≥ {MIN_SCORE}, "
          f"sau NMS {len(ckept)}, chuỗi {joined} -> {shown}")

    # ---- Cùng bản thiết kế, khác độ to ----
    data["arch"] = {"m": architecture(car_model), "n": architecture(plate_model)}
    (OUT / "data.js").write_text("window.DATA = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
                                 encoding="utf-8")
    print(f"Đã ghi {OUT.relative_to(ROOT)}/data.js ({(OUT / 'data.js').stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
