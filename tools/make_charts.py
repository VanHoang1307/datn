"""Vẽ biểu đồ số liệu cho báo cáo từ kết quả huấn luyện và đánh giá.

Đọc runs/detect/pucpr_yolov8m/results.csv và reports/model_comparison.json,
xuất PNG vào docs/hinh/.  Chạy:  python tools/make_charts.py
Có kết quả huấn luyện mô hình biển số (runs/detect/bien_so_yolov8n, ky_tu_yolov8n) thì vẽ thêm
biểu đồ huấn luyện hai mô hình đó (chức năng mở rộng).
"""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "hinh"
SERIES = ["#257de0", "#f47230", "#00b894"]  # 3 màu đầu bảng màu chuẩn, đã kiểm định mù màu
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "Arial", "font.size": 10.5, "axes.edgecolor": "#bdbdbd", "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.titlesize": 11.5, "axes.titleweight": "bold", "axes.titlecolor": TEXT, "axes.titlelocation": "left",
    "legend.frameon": False, "savefig.dpi": 220, "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def vn(x: float, digits: int = 3) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def comma_axis(ax):
    """Số trên trục y dùng dấu phẩy thập phân như nhãn."""
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")))


def end_label(ax, x, y, text, color_index, dy=0):
    ax.annotate(text, (x, y), xytext=(6, dy), textcoords="offset points", va="center", fontsize=9.5,
                color=TEXT)
    ax.plot([x], [y], "o", ms=5, color=SERIES[color_index], mec="white", mew=1.2, zorder=4)


def training_curves():
    rows = list(csv.DictReader(open(ROOT / "runs/detect/pucpr_yolov8m/results.csv", encoding="utf-8")))
    ep = [int(float(r["epoch"])) for r in rows]
    col = lambda k: [float(r[k]) for r in rows]  # noqa: E731
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.9))
    for i, (key, name) in enumerate([("train/box_loss", "Tập huấn luyện"), ("val/box_loss", "Tập test")]):
        v = col(key)
        a.plot(ep, v, lw=2, color=SERIES[i], label=name)
        end_label(a, ep[-1], v[-1], vn(v[-1], 2), i, dy=6 if i == 0 else -6)
    a.set_title("Hàm mất mát định vị hộp (box loss)")
    a.set_xlabel("Epoch")
    a.legend(loc="upper right")
    for i, (key, name) in enumerate([("metrics/mAP50(B)", "mAP@0.5"), ("metrics/mAP50-95(B)", "mAP@0.5:0.95")]):
        v = col(key)
        b.plot(ep, v, lw=2, color=SERIES[i], label=name)
        end_label(b, ep[-1], v[-1], vn(v[-1]), i)
    b.set_title("Độ chính xác trên tập test theo epoch")
    b.set_xlabel("Epoch")
    b.set_ylim(0, 1.05)
    b.legend(loc="lower right")
    for ax in (a, b):
        ax.set_xlim(0, ep[-1] + 7)
        comma_axis(ax)
    fig.tight_layout(w_pad=3)
    fig.savefig(OUT / "bieu_do_huan_luyen.png")
    plt.close(fig)


def is_finetuned(row) -> bool:
    return "best" in row["model"]


def model_comparison(data):
    fine = next(r for r in data if is_finetuned(r) and abs(r["conf_threshold"] - 0.35) < 1e-6)
    coco = next(r for r in data if not is_finetuned(r) and abs(r["conf_threshold"] - 0.35) < 1e-6)
    metrics = [("slot_accuracy", "Accuracy"), ("slot_precision", "Precision"), ("slot_recall", "Recall"),
               ("slot_f1", "F1")]
    fig, ax = plt.subplots(figsize=(8.6, 3.9))
    width = 0.36
    for i, (row, name) in enumerate([(fine, "YOLOv8m fine-tune PUCPR+"), (coco, "YOLOv8m gốc (COCO, lớp car)")]):
        xs = [k + (i - 0.5) * (width + 0.02) for k in range(len(metrics))]
        vals = [row[m] for m, _ in metrics]
        ax.bar(xs, vals, width, color=SERIES[i], label=name, zorder=3)
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.015, vn(v), ha="center", va="bottom", fontsize=9.5, color=TEXT)
    ax.set_xticks(range(len(metrics)), [n for _, n in metrics])
    ax.set_ylim(0, 1.12)
    ax.set_title("Trạng thái ô đỗ trên 25 ảnh test (ngưỡng tin cậy 0,35)")
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, -0.1))
    ax.tick_params(axis="x", length=0)
    comma_axis(ax)
    fig.tight_layout()
    fig.savefig(OUT / "bieu_do_so_sanh_mo_hinh.png")
    plt.close(fig)


def threshold_tradeoff(data):
    fine = sorted((r for r in data if is_finetuned(r)), key=lambda r: r["conf_threshold"])
    confs = [r["conf_threshold"] for r in fine]
    fig, (a, b) = plt.subplots(1, 2, figsize=(10.5, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
    for i, (key, name) in enumerate([("slot_precision", "Precision"), ("slot_recall", "Recall"), ("slot_f1", "F1")]):
        v = [r[key] for r in fine]
        a.plot(confs, v, lw=2, color=SERIES[i], marker="o", ms=7, mec="white", mew=1.5, label=name, zorder=3)
        a.annotate(name, (confs[-1], v[-1]), xytext=(8, 0), textcoords="offset points", va="center",
                   fontsize=9.5, color=TEXT)
    a.set_xticks(confs, [vn(c, 2) for c in confs])
    a.set_xlim(0.22, 0.58)
    a.set_ylim(0.955, 1.0)
    a.set_xlabel("Ngưỡng tin cậy")
    a.set_title("Precision, Recall, F1 của trạng thái ô")
    a.legend(loc="lower left")
    a.axvline(0.35, color="#9e9e9e", lw=1, ls="--", zorder=1)
    a.text(0.355, 0.9565, "chọn 0,35", fontsize=9.5, color=TEXT2)
    mae = [r["car_count_MAE"] for r in fine]
    b.bar(range(len(confs)), mae, 0.55, color=SERIES[0], zorder=3)
    for x, v in enumerate(mae):
        b.text(x, v + 0.12, vn(v, 2), ha="center", va="bottom", fontsize=9.5, color=TEXT)
    b.set_xticks(range(len(confs)), [vn(c, 2) for c in confs])
    b.set_xlabel("Ngưỡng tin cậy")
    b.set_ylim(0, max(mae) * 1.25)
    b.set_title("Sai số đếm xe MAE (xe/ảnh)")
    b.tick_params(axis="x", length=0)
    comma_axis(a)
    comma_axis(b)
    fig.tight_layout(w_pad=3)
    fig.savefig(OUT / "bieu_do_nguong_tin_cay.png")
    plt.close(fig)


PLATE_RUNS = [("bien_so_yolov8n", "Mô hình tìm biển số (YOLOv8n)"), ("ky_tu_yolov8n", "Mô hình đọc ký tự (YOLOv8n)")]


def plate_training_curves():
    """mAP trên tập kiểm định theo epoch của hai mô hình biển số."""
    paths = [ROOT / "runs/detect" / name / "results.csv" for name, _ in PLATE_RUNS]
    if not all(p.exists() for p in paths):
        return
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.7))
    for ax, path, (_, title) in zip(axes, paths, PLATE_RUNS):
        rows = list(csv.DictReader(open(path, encoding="utf-8")))
        rows = [{k.strip(): v for k, v in r.items()} for r in rows]
        ep = [int(float(r["epoch"])) for r in rows]
        for i, (key, name) in enumerate([("metrics/mAP50(B)", "mAP@0.5"), ("metrics/mAP50-95(B)", "mAP@0.5:0.95")]):
            v = [float(r[key]) for r in rows]
            ax.plot(ep, v, lw=2, color=SERIES[i], label=name)
            end_label(ax, ep[-1], v[-1], vn(v[-1]), i)
        ax.set_title(title)
        ax.set_xlabel("Epoch")
        ax.set_ylim(0, 1.05)
        ax.set_xlim(0.5, ep[-1] + 0.25 * len(ep) + 1)
        ax.legend(loc="lower right")
        comma_axis(ax)
        # Trục epoch: số nguyên, không vượt quá epoch cuối.
        ax.set_xticks([1] + list(range(5, ep[-1] + 1, 5)))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x)}"))
    fig.tight_layout(w_pad=3)
    fig.savefig(OUT / "bieu_do_huan_luyen_bien_so.png")
    plt.close(fig)


def fee_curves():
    """Số tiền gửi xe theo thời gian gửi, tính bằng chính hàm compute_fee của hệ thống (bảng giá mặc định)."""
    import sys

    sys.path.insert(0, str(ROOT))
    from app.fees import DEFAULT_RATES, compute_fee
    from app.models import FeeRate

    groups = [("student", "Sinh viên"), ("guest", "Khách đăng ký"), ("stranger", "Xe lạ")]
    minutes = list(range(0, 30 * 60 + 1))
    hours = [m / 60 for m in minutes]
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    for i, (key, name) in enumerate(groups):
        rate = FeeRate(category=key, **DEFAULT_RATES[key])
        values = [compute_fee(rate, m) / 1000 for m in minutes]
        ax.plot(hours, values, lw=2, color=SERIES[i], label=name, drawstyle="steps-post", zorder=3)
        end_label(ax, hours[-1], values[-1], f"{name}: {values[-1]:g} nghìn", i)
    for x, y, text in [(4, 262, "hết 4 giờ đầu"), (24, 160, "sang ngày thứ hai:\ntrần nhân 2")]:
        ax.axvline(x, color="#9e9e9e", lw=1, ls="--", zorder=1)
        ax.text(x + 0.3, y, text, fontsize=9.5, color=TEXT2, va="top")
    ax.text(12.5, 12, "Giảng viên, cán bộ nhân viên: 0 đ (miễn phí)", fontsize=9.5, color=TEXT2)
    ax.set_xlim(0, 37)
    ax.set_ylim(0, 270)
    ax.set_xticks([0, 4, 8, 12, 16, 20, 24, 30])
    ax.set_xlabel("Thời gian gửi (giờ)")
    ax.set_ylabel("Số tiền (nghìn đồng)")
    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88))
    fig.tight_layout()
    fig.savefig(OUT / "bieu_do_phi_gui_xe.png")
    plt.close(fig)


if __name__ == "__main__":
    import sys

    OUT.mkdir(parents=True, exist_ok=True)
    if "phi" in sys.argv[1:]:  # chỉ vẽ biểu đồ phí gửi xe, không vẽ lại các hình khác
        fee_curves()
        print("Đã vẽ: bieu_do_phi_gui_xe.png")
        sys.exit()
    comparison = json.loads((ROOT / "reports/model_comparison.json").read_text(encoding="utf-8"))
    training_curves()
    model_comparison(comparison)
    threshold_tradeoff(comparison)
    plate_training_curves()
    fee_curves()
    print("Đã vẽ:", ", ".join(p.name for p in sorted(OUT.glob("bieu_do_*.png"))))
