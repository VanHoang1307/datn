"""Vẽ hình minh hoạ cách toạ độ chuẩn hoá (0..1) xác định một vị trí đỗ trên ảnh camera.

Chạy:  python tools/ve_toa_do_o.py [mã ô]        (mặc định A01)
Kết quả: docs/hinh/toa_do_o_<mã ô>.png
"""

import json
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SLOTS = ROOT / "data" / "slots_pucpr.json"
IMAGE = ROOT / "datasets" / "PUCPR+_YOLO" / "images" / "val" / "1854_Sunny.jpg"
RED, BLUE, GOLD, INK, MUTED = "#c0392b", "#1f4e79", "#f1c40f", "#1f2937", "#4b5563"
plt.rcParams["font.family"] = "DejaVu Sans"

FIG_W, FIG_H = 15, 8.2


def main(code: str = "A01") -> Path:
    data = json.loads(SLOTS.read_text(encoding="utf-8"))
    W, H = data["frame_width"], data["frame_height"]
    poly = next(s["polygon"] for s in data["slots"] if s["code"] == code)
    px = np.array([[x * W, y * H] for x, y in poly])
    image = cv2.cvtColor(cv2.imdecode(np.fromfile(IMAGE, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)

    fig = plt.figure(figsize=(FIG_W, FIG_H), dpi=150)

    # ---- Trái: toàn bộ ảnh, hai hệ toạ độ (điểm ảnh ở dưới/trái, chuẩn hoá 0..1 ở trên/phải)
    fw = 0.47
    fh = fw * (H / W) * (FIG_W / FIG_H)
    full = fig.add_axes([0.055, 0.355, fw, fh])
    full.imshow(image, extent=(0, W, H, 0))
    full.add_patch(Polygon(px, closed=True, fc=RED, alpha=0.45, ec=RED, lw=2))
    x0, x1 = px[:, 0].min() - 45, px[:, 0].max() + 45
    y0, y1 = max(0.0, px[:, 1].min() - 22), px[:, 1].max() + 22
    full.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=GOLD, lw=2.4))
    full.set_xticks(range(0, W + 1, 160))
    full.set_yticks(range(0, H + 1, 120))
    full.tick_params(labelsize=9, colors=MUTED)
    full.set_xlabel("x (điểm ảnh) →", fontsize=10, color=MUTED)
    full.set_ylabel("← y (điểm ảnh)", fontsize=10, color=MUTED)
    top = full.secondary_xaxis("top", functions=(lambda v: v / W, lambda n: n * W))
    top.set_xticks([0, 0.25, 0.5, 0.75, 1])
    top.tick_params(labelsize=9, colors=BLUE)
    top.set_xlabel("x chuẩn hoá (0 = mép trái, 1 = mép phải) →", fontsize=10, color=BLUE)
    right = full.secondary_yaxis("right", functions=(lambda v: v / H, lambda n: n * H))
    right.set_yticks([0, 0.25, 0.5, 0.75, 1])
    right.tick_params(labelsize=9, colors=BLUE)
    right.set_ylabel("y chuẩn hoá (0 = mép trên, 1 = mép dưới) ↓", fontsize=10, color=BLUE)
    fig.text(0.055, 0.965, f"Ảnh camera CAM-A1: {W} × {H} điểm ảnh, gốc (0, 0) ở góc trên bên trái",
             fontsize=12, color=INK, va="top")
    full.annotate(f"ô {code} (khung vàng: vùng phóng to bên phải)", (x1, (y0 + y1) / 2), xytext=(x1 + 40, y1 + 55),
                  fontsize=10, color=INK, va="center",
                  bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=GOLD, lw=1.6),
                  arrowprops=dict(arrowstyle="-|>", color=GOLD, lw=1.6))

    # ---- Phải: phóng to vùng quanh ô (khung vàng)
    zw = 0.33
    zh = zw * ((y1 - y0) / (x1 - x0)) * (FIG_W / FIG_H)
    zoom = fig.add_axes([0.635, 0.505, zw, zh])
    zoom.imshow(image, extent=(0, W, H, 0), interpolation="nearest")
    zoom.set_xlim(x0, x1)
    zoom.set_ylim(y1, y0)
    zoom.set_xticks([])
    zoom.set_yticks([])
    for side in zoom.spines.values():
        side.set_edgecolor(GOLD)
        side.set_linewidth(2.4)
    zoom.add_patch(Polygon(px, closed=True, fc=RED, alpha=0.3, ec=RED, lw=2.5))
    zoom.text(px[:, 0].mean(), px[:, 1].mean(), code, ha="center", va="center", fontsize=15,
              fontweight="bold", color="white", bbox=dict(boxstyle="round,pad=0.2", fc=RED, ec="none"))
    fig.text(0.635, 0.965, f"Phóng to ô {code}: 4 đỉnh P1 → P4 theo chiều kim đồng hồ",
             fontsize=12, color=INK, va="top")
    # nhãn 4 đỉnh: trên-trái, trên-phải, dưới-phải, dưới-trái (toạ độ phần trăm của khung phóng to)
    label_at = [(0.0, 1.30), (1.0, 1.30), (1.0, -0.30), (0.0, -0.30)]
    for i, ((nx, ny), (x, y), (tx, ty)) in enumerate(zip(poly, px, label_at), start=1):
        zoom.plot(x, y, "o", ms=9, mfc="white", mec=RED, mew=2.2, zorder=5)
        zoom.annotate(f"P{i} = ({nx}, {ny})\n→ ({x:.1f}, {y:.1f}) điểm ảnh", (x, y), xytext=(tx, ty),
                      textcoords="axes fraction", ha="left" if tx < 0.5 else "right", va="center",
                      fontsize=10.5, color=INK, annotation_clip=False,
                      bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=RED, lw=1.2),
                      arrowprops=dict(arrowstyle="-|>", color=RED, lw=1.3, shrinkB=6))

    # ---- Dưới: cách đọc toạ độ
    w_px, h_px = px[:, 0].max() - px[:, 0].min(), px[:, 1].max() - px[:, 1].min()
    text = (
        f"Toạ độ ô {code} (data/slots_pucpr.json, bảng parking_slots):  {json.dumps(poly)}\n"
        f"•  Mỗi cặp [x, y] là một đỉnh của đa giác ô đỗ, tính theo tỷ lệ của ảnh (0..1), "
        f"không phải điểm ảnh.\n"
        f"•  Đổi sang điểm ảnh:  x_px = x × {W},  y_px = y × {H}.   "
        f"Ví dụ P1:  0.07563 × {W} = {px[0][0]:.1f};   0.02218 × {H} = {px[0][1]:.1f}.\n"
        f"•  Ô {code} rộng ({poly[1][0]} − {poly[0][0]}) × {W} ≈ {w_px:.0f} điểm ảnh, "
        f"cao ({poly[2][1]} − {poly[1][1]}) × {H} ≈ {h_px:.0f} điểm ảnh; nằm ở hàng A, sát mép trên ảnh "
        f"(xa camera nên nhỏ).\n"
        f"•  Nhờ dùng tỷ lệ, cùng một danh sách ô dùng được cho ảnh 640 × 360, 1280 × 720 hay 1920 × 1080 "
        f"của cùng camera.\n"
        f"•  Khi nhận diện, ô có xe nếu tâm hộp ô tô nằm trong đa giác này, hoặc phần giao chiếm ≥ 30% "
        f"diện tích ô."
    )
    fig.text(0.055, 0.025, text, fontsize=11, color=INK, va="bottom", ha="left", linespacing=1.6,
             bbox=dict(boxstyle="round,pad=0.7", fc="#f8fafc", ec="#cbd5e1"))

    out = ROOT / "docs" / "hinh" / f"toa_do_o_{code}.png"
    fig.savefig(out, dpi=150, facecolor="white")
    plt.close(fig)
    return out


if __name__ == "__main__":
    print(main(*(sys.argv[1:2] or ["A01"])).relative_to(ROOT))
