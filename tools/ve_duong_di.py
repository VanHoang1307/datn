"""Vẽ sơ đồ đường đi trong bãi (đồ thị dùng cho chức năng điều hướng) chồng lên ảnh camera.

Hình gồm: các làn xe và đường trục (cạnh của đồ thị), các nút, cổng vào, vùng các ô đỗ tô màu theo làn
phục vụ, và một ví dụ đường đi ngắn nhất (Dijkstra) từ cổng tới một ô cùng các bước chỉ đường.

Chạy:  python tools/ve_duong_di.py [mã ô]        (mặc định C20)
Kết quả: docs/hinh/so_do_duong_di.png
"""

import json
import sys
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.guide import Router, directions, load_graph, row_of  # noqa: E402

SLOTS = ROOT / "data" / "slots_pucpr.json"
IMAGE = ROOT / "datasets" / "PUCPR+_YOLO" / "images" / "val" / "1857_Sunny.jpg"
OUT = ROOT / "docs" / "hinh" / "so_do_duong_di.png"
LANE_COLORS = ["#2e86c1", "#28b463", "#af7ac5", "#e67e22", "#16a085"]
ROUTE, GATE, INK = "#1f4e79", "#f39c12", "#1f2937"
plt.rcParams["font.family"] = "DejaVu Sans"


def main(code: str = "C20") -> Path:
    graph = load_graph()
    router = Router(graph)
    data = json.loads(SLOTS.read_text(encoding="utf-8"))
    W, H = graph["frame"]
    image = cv2.cvtColor(cv2.imdecode(np.fromfile(IMAGE, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    image = cv2.resize(image, (W, H))
    image = (image * 0.55 + 255 * 0.45).astype(np.uint8)    # làm nhạt ảnh để nổi đồ thị

    fig = plt.figure(figsize=(15, 9.6), dpi=150)
    ax = fig.add_axes([0.01, 0.17, 0.98, 0.82])
    ax.imshow(image)
    ax.set_xlim(-60, W + 40)
    ax.set_ylim(H + 10, -10)
    ax.axis("off")

    def px(p):
        return p[0] * W, p[1] * H

    # vùng ô đỗ, tô theo làn phục vụ
    lanes = list(dict.fromkeys(tuple(v) for v in graph["rows"].values()))
    color_of = {lane: LANE_COLORS[i % len(LANE_COLORS)] for i, lane in enumerate(lanes)}
    for s in data["slots"]:
        lane = tuple(graph["rows"].get(row_of(s["code"]), ()))
        c = color_of.get(lane, "#7f8c8d")
        ax.add_patch(Polygon([px(p) for p in s["polygon"]], closed=True, fc=c, ec=c, alpha=0.28, lw=0.8))

    # cạnh của đồ thị
    for a, b, name in graph["edges"]:
        (x1, y1), (x2, y2) = px(graph["nodes"][a]), px(graph["nodes"][b])
        lane = (a, b) if (a, b) in color_of else (b, a)
        c = color_of.get(lane, "#34495e")
        ax.plot([x1, x2], [y1, y2], color="white", lw=7, solid_capstyle="round", zorder=3)
        ax.plot([x1, x2], [y1, y2], color=c, lw=4, solid_capstyle="round", zorder=4)
        if lane in color_of:
            ax.text(x1 + (x2 - x1) * 0.45, y1 + (y2 - y1) * 0.45 - 10, name, ha="center", va="bottom",
                    fontsize=11, fontweight="bold", color=c, zorder=6,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec=c, lw=1))
    ax.text(*px((0.965, 0.42)), "đường trục\nbên phải", ha="center", va="center", fontsize=10, color="#34495e",
            zorder=6, bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#34495e", lw=0.8))

    # nút
    for name, p in graph["nodes"].items():
        x, y = px(p)
        ax.scatter([x], [y], s=70, c="white", edgecolors=INK, linewidths=1.6, zorder=7)
        if name != graph["entrance"]:
            dx = -16 if p[0] > 0.5 else 16
            ax.text(x + dx, y + 16, name, ha="right" if dx < 0 else "left", va="top", fontsize=9.5,
                    color=INK, zorder=7)

    # đường đi ví dụ
    slot = next(s for s in data["slots"] if s["code"] == code)
    total, points, names = router.route(code, slot["polygon"])
    xs, ys = zip(*(px(p) for p in points))
    ax.plot(xs, ys, color="white", lw=9, zorder=8, solid_joinstyle="round")
    ax.plot(xs, ys, color=ROUTE, lw=4.5, zorder=9, solid_joinstyle="round", linestyle=(0, (4, 2)))
    ax.annotate("", xy=(xs[-1], ys[-1]), xytext=(xs[-2], ys[-2]), zorder=10,
                arrowprops=dict(arrowstyle="-|>", color=ROUTE, lw=3, mutation_scale=22))
    ax.add_patch(Polygon([px(p) for p in slot["polygon"]], closed=True, fc=ROUTE, ec="white", lw=1.5,
                         alpha=0.9, zorder=10))
    tx = px(points[-1])[0]
    ty = max(px(p)[1] for p in slot["polygon"]) + 10    # nhãn dưới ô, không che tên làn
    ax.text(tx, ty, f"ô {code}", ha="center", va="top", fontsize=12, fontweight="bold", color="white",
            zorder=11, bbox=dict(boxstyle="round,pad=0.3", fc=ROUTE, ec="white"))

    # cổng
    gx, gy = px(graph["nodes"][graph["entrance"]])
    ax.scatter([gx], [gy], s=260, c=GATE, edgecolors="white", linewidths=2.5, zorder=12)
    ax.text(gx - 20, gy + 30, graph.get("entrance_label", "Cổng"), ha="right", va="top", fontsize=12,
            fontweight="bold", color="white", zorder=12, bbox=dict(boxstyle="round,pad=0.3", fc=GATE, ec="white"))

    # chú thích bên dưới: các bước chỉ đường
    steps = directions(router, points, names, code)
    text = "   →   ".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    fig.text(0.02, 0.115, f"Ví dụ đường đi ngắn nhất tới ô {code}: dài {total:.0f} điểm ảnh trên khung hình "
                          f"{W}×{H}", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.02, 0.07, text, fontsize=12, color=INK)
    fig.text(0.02, 0.025, "Đường màu: làn xe (cạnh của đồ thị), vùng ô cùng màu là các hàng do làn đó phục vụ · "
                          "chấm trắng: nút · chấm cam: cổng vào", fontsize=11, color="#4b5563")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=150, facecolor="white")
    plt.close(fig)
    print(f"{OUT.relative_to(ROOT)}: ô {code}, {total:.0f} px, {len(steps)} bước")
    return OUT


if __name__ == "__main__":
    main(*sys.argv[1:2])
