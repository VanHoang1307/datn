"""Vẽ các sơ đồ phân tích, thiết kế cho báo cáo đồ án.

Sinh file SVG (có thể sửa bằng trình duyệt/Inkscape) vào docs/so_do/ và xuất PNG
độ phân giải cao vào docs/hinh/ bằng Chrome không giao diện.

Chạy:  python tools/make_diagrams.py
"""

import asyncio
import math
import sys
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_browser import Browser  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SVG_DIR = ROOT / "docs" / "so_do"
PNG_DIR = ROOT / "docs" / "hinh"

FONT = "Arial, 'Segoe UI', sans-serif"
INK = "#1f2937"
MUTED = "#4b5563"
LINE = "#475569"
BLUE = "#1f4e79"
FILL = "#eef4fa"
FILL_ALT = "#f8fafc"
NOTE = "#fff8db"
RED, RED_BG = "#c0392b", "#fdecea"
GREEN, GREEN_BG = "#1e8449", "#e8f6ee"
AMBER = "#d68910"


class Svg:
    def __init__(self, width: int, height: int):
        self.w, self.h = width, height
        self.parts: list[str] = []

    # ---- cơ bản -------------------------------------------------------------
    def rect(self, x, y, w, h, fill=FILL, stroke=LINE, rx=6, sw=1.4, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="{sw}"{d}/>')

    def text(self, x, y, lines, size=14, anchor="middle", weight="normal", fill=INK, italic=False):
        """Khối chữ nhiều dòng, căn giữa theo chiều dọc tại y. Dòng dạng 'chữ' hoặc ('chữ', 'bold')."""
        if isinstance(lines, str):
            lines = [lines]
        lh = size * 1.32
        top = y - (len(lines) - 1) * lh / 2
        for i, line in enumerate(lines):
            w = weight
            if isinstance(line, tuple):
                line, w = line
            style = ' font-style="italic"' if italic else ""
            self.parts.append(
                f'<text x="{x}" y="{top + i * lh + size * 0.35:.1f}" font-size="{size}" '
                f'text-anchor="{anchor}" font-weight="{w}" fill="{fill}"{style}>{escape(line)}</text>')

    def label(self, x, y, text, size=12.5, anchor="middle", fill=MUTED, bg="#ffffff", italic=False):
        width = len(text) * size * 0.53 + 8
        left = {"middle": x - width / 2, "start": x - 4, "end": x - width + 4}[anchor]
        self.parts.append(f'<rect x="{left:.1f}" y="{y - size * 0.75:.1f}" width="{width:.1f}" '
                          f'height="{size * 1.5:.1f}" fill="{bg}" opacity="0.92"/>')
        self.text(x, y, text, size=size, anchor=anchor, fill=fill, italic=italic)

    def box(self, x, y, w, h, lines, fill=FILL, stroke=LINE, size=14, rx=6, sw=1.4, weight="normal",
            color=INK, dash=None):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, rx=rx, sw=sw, dash=dash)
        self.text(x + w / 2, y + h / 2, lines, size=size, weight=weight, fill=color)

    def line(self, points, end="arrow", start=None, color=LINE, sw=1.4, dash=None):
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in points)
        attrs = f'fill="none" stroke="{color}" stroke-width="{sw}"'
        if dash:
            attrs += f' stroke-dasharray="{dash}"'
        if end:
            attrs += f' marker-end="url(#{end})"'
        if start:
            attrs += f' marker-start="url(#{start}-rev)"'
        self.parts.append(f'<path d="{d}" {attrs}/>')

    def curve(self, p0, c, p1, end="arrow", color=LINE, sw=1.4, dash=None):
        attrs = f'fill="none" stroke="{color}" stroke-width="{sw}" marker-end="url(#{end})"'
        if dash:
            attrs += f' stroke-dasharray="{dash}"'
        self.parts.append(f'<path d="M{p0[0]},{p0[1]} Q{c[0]},{c[1]} {p1[0]},{p1[1]}" {attrs}/>')

    def ellipse(self, cx, cy, rx, ry, lines, fill=FILL, stroke=LINE, size=14):
        self.parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="1.4"/>')
        self.text(cx, cy, lines, size=size)

    def actor(self, cx, top, lines):
        s = LINE
        self.parts.append(
            f'<g fill="none" stroke="{s}" stroke-width="1.8">'
            f'<circle cx="{cx}" cy="{top + 12}" r="12" fill="#ffffff"/>'
            f'<line x1="{cx}" y1="{top + 24}" x2="{cx}" y2="{top + 58}"/>'
            f'<line x1="{cx - 22}" y1="{top + 36}" x2="{cx + 22}" y2="{top + 36}"/>'
            f'<line x1="{cx}" y1="{top + 58}" x2="{cx - 18}" y2="{top + 84}"/>'
            f'<line x1="{cx}" y1="{top + 58}" x2="{cx + 18}" y2="{top + 84}"/></g>')
        self.text(cx, top + 104, lines, size=14, weight="bold")

    def cylinder(self, x, y, w, h, lines, fill=FILL):
        ry = 12
        self.parts.append(
            f'<path d="M{x},{y + ry} A{w / 2},{ry} 0 0 1 {x + w},{y + ry} L{x + w},{y + h - ry} '
            f'A{w / 2},{ry} 0 0 1 {x},{y + h - ry} Z" fill="{fill}" stroke="{LINE}" stroke-width="1.4"/>'
            f'<path d="M{x},{y + ry} A{w / 2},{ry} 0 0 0 {x + w},{y + ry}" fill="none" '
            f'stroke="{LINE}" stroke-width="1.4"/>')
        self.text(x + w / 2, y + h / 2 + 6, lines, size=14)

    def note(self, x, y, w, h, lines, size=13):
        f = 12
        self.parts.append(
            f'<path d="M{x},{y} L{x + w - f},{y} L{x + w},{y + f} L{x + w},{y + h} L{x},{y + h} Z" '
            f'fill="{NOTE}" stroke="#b7950b" stroke-width="1.2"/>'
            f'<path d="M{x + w - f},{y} L{x + w - f},{y + f} L{x + w},{y + f}" fill="none" '
            f'stroke="#b7950b" stroke-width="1.2"/>')
        self.text(x + w / 2, y + h / 2, lines, size=size, fill=INK)

    def diamond(self, cx, cy, w, h, lines, size=14):
        self.parts.append(f'<path d="M{cx},{cy - h / 2} L{cx + w / 2},{cy} L{cx},{cy + h / 2} '
                          f'L{cx - w / 2},{cy} Z" fill="{NOTE}" stroke="{LINE}" stroke-width="1.4"/>')
        self.text(cx, cy, lines, size=size)

    def raw(self, svg: str):
        self.parts.append(svg)

    # ---- ký hiệu chân chim (ERD) ------------------------------------------------
    def crow(self, x, y, direction, kind):
        """direction: vector đơn vị hướng VÀO thực thể tại điểm (x, y)."""
        dx, dy = direction
        px, py = -dy, dx

        def at(dist, side=0.0):
            return x - dx * dist + px * side, y - dy * dist + py * side

        out = []
        if kind in ("many", "zero_many", "one_many"):
            base = at(16)
            for side in (-9, 0, 9):
                tip = at(0, side)
                out.append(f'<line x1="{base[0]:.1f}" y1="{base[1]:.1f}" x2="{tip[0]:.1f}" y2="{tip[1]:.1f}"/>')
        if kind in ("one", "one_many"):
            for dist in ((8, 14) if kind == "one" else (22,)):
                a, b = at(dist, -8), at(dist, 8)
                out.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
        if kind == "zero_one":
            a, b = at(8, -8), at(8, 8)
            out.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}"/>')
        if kind in ("zero_one", "zero_many"):
            c = at(26 if kind == "zero_many" else 19)
            out.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="5.5" fill="#ffffff"/>')
        self.parts.append(f'<g stroke="{LINE}" stroke-width="1.5" fill="none">{"".join(out)}</g>')

    def save(self, name: str) -> Path:
        defs = f"""<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto"><path d="M0,0.8 L10,5 L0,9.2 z" fill="{LINE}"/></marker>
<marker id="arrow-rev" viewBox="0 0 10 10" refX="0.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto"><path d="M10,0.8 L0,5 L10,9.2 z" fill="{LINE}"/></marker>
<marker id="open" viewBox="0 0 10 10" refX="9.5" refY="5" markerUnits="userSpaceOnUse" markerWidth="12" markerHeight="12" orient="auto"><path d="M0,0.5 L10,5 L0,9.5" fill="none" stroke="{LINE}" stroke-width="1.4"/></marker>
<marker id="tri" viewBox="0 0 12 12" refX="11.5" refY="6" markerUnits="userSpaceOnUse" markerWidth="18" markerHeight="18" orient="auto"><path d="M0.5,0.5 L11.5,6 L0.5,11.5 z" fill="#ffffff" stroke="{LINE}" stroke-width="1.1"/></marker>
</defs>"""
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
               f'viewBox="0 0 {self.w} {self.h}" font-family="{FONT}">'
               f'<rect width="100%" height="100%" fill="#ffffff"/>{defs}{"".join(self.parts)}</svg>')
        SVG_DIR.mkdir(parents=True, exist_ok=True)
        path = SVG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        return path


# =============================================================================
def usecase() -> Svg:
    s = Svg(1100, 840)
    s.rect(255, 15, 655, 810, fill="#ffffff", stroke=BLUE, rx=4, sw=1.6)
    s.text(272, 38, "Hệ thống TLU Smart Parking", size=15, anchor="start", weight="bold", fill=BLUE)
    staff = ["Đăng nhập, đăng xuất", "Đổi mật khẩu", "Xem Dashboard giám sát", "Yêu cầu nhận diện ngay",
             "Xem lịch sử nhận diện", "Xem thống kê", "Xem cảnh báo", "Nhận dạng biển số ở cổng",
             "Thu phí gửi xe", "Xem bảng chỉ dẫn chỗ trống"]
    admin = ["Quản lý khu vực bãi đỗ", "Quản lý vị trí đỗ", "Quản lý camera", "Quản lý thông tin ô tô",
             "Quản lý tài khoản", "Cấu hình bảng giá gửi xe"]
    cx, rx, ry = 470, 145, 20
    staff_y = [72 + i * 46 for i in range(len(staff))]
    admin_y = [570 + i * 46 for i in range(len(admin))]
    s.actor(110, 200, "Nhân viên bãi xe")
    s.actor(110, 610, "Quản trị viên")
    for y in staff_y:
        s.line([(134, 252), (cx - rx, y)], end=None)
    for y in admin_y:
        s.line([(134, 662), (cx - rx, y)], end=None)
    for text, y in zip(staff, staff_y):
        s.ellipse(cx, y, rx, ry, text)
    for text, y in zip(admin, admin_y):
        s.ellipse(cx, y, rx, ry, text)
    # Quản trị viên kế thừa toàn bộ chức năng của nhân viên
    s.line([(110, 607), (110, 330)], end="tri")
    s.label(110, 470, "kế thừa", italic=True)
    # Nhận diện tự động
    s.note(655, 48, 190, 92, ["Tự chạy theo chu kỳ", "đã cấu hình, hoặc khi", "người dùng bấm",
                              "“Nhận diện ngay”"], size=12.5)
    s.ellipse(745, 230, 100, 36, ["Nhận diện ô tô,", "cập nhật trạng thái ô"])
    s.ellipse(745, 335, 100, 32, ["Ghi lịch sử,", "sinh cảnh báo"])
    s.line([(750, 140), (748, 194)], end=None, dash="3 3")
    s.line([(cx + rx, staff_y[3]), (654, 246)], end="open", dash="6 4")
    s.label(624, 196, "«include»", anchor="start", italic=True)
    s.line([(745, 266), (745, 301)], end="open", dash="6 4")
    s.label(800, 284, "«include»", italic=True)
    s.actor(1000, 175, ["Camera", ("(nguồn ảnh, video)", "normal")])
    s.line([(976, 222), (845, 230)], end=None)
    # Nhận dạng biển số tại cổng, kèm điều hướng (xe vào) và thu phí (xe ra)
    s.ellipse(745, 470, 100, 40, ["Đọc biển số, đối chiếu", "ô tô, ghi lượt vào/ra"])
    s.ellipse(745, 580, 100, 28, ["Cảnh báo xe lạ"])
    s.ellipse(745, 675, 100, 34, ["Gợi ý ô trống,", "chỉ đường (xe vào)"])
    s.ellipse(745, 775, 100, 34, ["Lập phiếu thu phí", "(xe ra)"])
    s.line([(cx + rx, staff_y[7]), (652, 454)], end="open", dash="6 4")
    s.label(626, 402, "«include»", anchor="start", italic=True)
    s.line([(745, 510), (745, 550)], end="open", dash="6 4")
    s.label(745, 530, "«extend»", italic=True)
    s.line([(845, 474), (885, 474), (885, 675), (847, 675)], end="open", dash="6 4")
    s.line([(885, 675), (885, 775), (847, 775)], end="open", dash="6 4")
    s.label(885, 620, "«include»", italic=True, size=11.5)
    s.label(885, 735, "«include»", italic=True, size=11.5)
    s.actor(1000, 420, ["Camera cổng", ("(ảnh xe vào/ra)", "normal")])
    s.line([(976, 467), (847, 470)], end=None)
    return s


def bfd() -> Svg:
    groups = [
        ("Quản trị hệ thống", ["Đăng nhập, đăng xuất", "Đổi mật khẩu", "Quản lý tài khoản",
                               ["Phân quyền quản trị,", "nhân viên"]]),
        ("Quản lý danh mục", ["Khu vực bãi đỗ", ["Vị trí đỗ", "(vùng ô trên ảnh)"], "Camera giám sát",
                              "Thông tin ô tô"]),
        ("Nhận diện ô tô", ["Tiếp nhận ảnh, video", ["Phát hiện ô tô", "bằng YOLOv8m"],
                            ["Xác định trạng thái", "từng ô đỗ"], "Lưu ảnh kết quả"]),
        ("Giám sát thời gian thực", ["Dashboard tổng quan", "Sơ đồ vị trí đỗ", ["Cảnh báo", "gần đầy, đầy"],
                                     "Cảnh báo lỗi camera"]),
        ("Nhận dạng biển số", [["Tìm vùng biển số", "(YOLOv8n)"], ["Đọc ký tự", "(YOLOv8n)"],
                               ["Đối chiếu ô tô,", "cảnh báo xe lạ"], "Ghi lượt vào/ra"]),
        ("Thu phí gửi xe", [["Bảng giá", "theo đối tượng"], ["Tính phí", "khi xe ra"], "Ghi nhận đã thu",
                            ["Doanh thu,", "xe đang trong bãi"]]),
        ("Điều hướng tới chỗ trống", [["Gợi ý ô trống", "gần cổng nhất"], ["Chỉ đường", "trên sơ đồ bãi"],
                                      ["Bảng chỉ dẫn", "chỗ trống theo làn"], ["Giữ chỗ cho xe", "vừa vào"]]),
        ("Lịch sử và thống kê", [["Lịch sử sự kiện", "ô đỗ"], ["Lịch sử nhận diện,", "lượt vào/ra"],
                                 "Thống kê theo giờ", "Biểu đồ trực quan"]),
        ("Đánh giá hệ thống", [["Độ chính xác", "phát hiện ô tô"], ["Độ chính xác", "trạng thái ô"],
                               ["Độ chính xác", "đọc biển số"], "Đo tốc độ xử lý"]),
    ]
    gw, gap, x0, per_row = 210, 14, 20, 5
    width = 2 * x0 + per_row * gw + (per_row - 1) * gap
    s = Svg(width, 820)
    s.box(width / 2 - 160, 12, 320, 50, "HỆ THỐNG TLU SMART PARKING", fill=BLUE, stroke=BLUE, color="#ffffff",
          weight="bold", size=16)
    s.line([(width / 2, 62), (width / 2, 86)], end=None)
    rows = [groups[:per_row], groups[per_row:]]
    bus_y = [86, 452]
    trunk = 8   # đường trục bên trái nối hàng 1 xuống hàng 2
    for r, row in enumerate(rows):
        by = bus_y[r]
        gy = by + 22
        centers = [x0 + i * (gw + gap) + gw / 2 for i in range(len(row))]
        s.line([(trunk if r else centers[0], by), (centers[-1], by)], end=None)
        for i, (title, leaves) in enumerate(row):
            gx = x0 + i * (gw + gap)
            s.line([(centers[i], by), (centers[i], gy)], end=None)
            s.box(gx, gy, gw, 48, title, fill=FILL, stroke=BLUE, weight="bold", size=14.5)
            ys = [gy + 70 + k * 64 for k in range(len(leaves))]
            s.line([(gx + 14, gy + 48), (gx + 14, ys[-1] + 24)], end=None)
            for leaf, ly in zip(leaves, ys):
                s.line([(gx + 14, ly + 24), (gx + 28, ly + 24)], end=None)
                s.box(gx + 28, ly, gw - 28, 48, leaf, fill=FILL_ALT, size=13.5)
    s.line([(trunk, bus_y[0]), (trunk, bus_y[1])], end=None)
    s.line([(trunk, bus_y[0]), (x0 + gw / 2, bus_y[0])], end=None)
    return s


def architecture() -> Svg:
    s = Svg(1190, 645)
    s.box(340, 15, 550, 80, [("Trình duyệt web (quản trị viên, nhân viên)", "bold"),
                             "Giao diện SPA: HTML · CSS · JavaScript · Bootstrap 5 · Chart.js"],
          fill="#e8f1fb", stroke=BLUE)
    s.rect(290, 135, 630, 490, fill="#ffffff", stroke=BLUE, rx=8, sw=1.6, dash="8 5")
    s.line([(450, 97), (450, 173)], end="arrow", start="arrow")
    s.label(463, 116, "HTTP · JSON (REST API) · cookie phiên", anchor="start")
    s.text(905, 157, "Máy chủ ứng dụng (Python · FastAPI · Uvicorn)", size=14.5, anchor="end",
           weight="bold", fill=BLUE)
    s.box(340, 175, 360, 62, [("Tầng API (main.py, auth.py)", "bold"),
                              "REST API · xác thực, phân quyền · trang web"])
    s.box(720, 175, 170, 62, [("Vòng giám sát", "bold"), "định kỳ"])
    s.box(340, 275, 550, 70, [("Tầng nghiệp vụ (services.py, gate.py, fees.py, guide.py)", "bold"),
                              "Điều phối nhận diện · sự kiện ô · cảnh báo · lượt vào/ra, xe lạ",
                              "thu phí theo đối tượng · gợi ý chỗ trống, chỉ đường"])
    s.line([(520, 237), (520, 273)])
    s.line([(805, 237), (805, 273)])
    s.box(340, 375, 260, 100, [("Xử lý kết quả", "bold"), "occupancy.py: gán xe vào ô",
                               "plate_text.py: ghép ký tự", "thành biển số"])
    s.box(630, 375, 260, 100, [("Mô-đun AI", "bold"), "detector.py: YOLOv8m (ô tô)",
                               "plate_reader.py: 2 × YOLOv8n", "(biển số, ký tự) · OpenCV"])
    s.line([(470, 345), (470, 373)])
    s.line([(760, 345), (760, 373)])
    s.box(340, 515, 550, 80, [("Tầng dữ liệu (models.py, database.py)", "bold"),
                              "SQLAlchemy ORM · PyMySQL", "12 bảng dữ liệu"])
    s.line([(615, 345), (615, 513)])
    s.line([(340, 206), (312, 206), (312, 555), (338, 555)])
    s.label(312, 490, "CRUD", size=11.5)
    s.rect(18, 252, 238, 190, fill="#f3f6f9")
    s.text(137, 280, "Nguồn hình ảnh", size=14, weight="bold")
    s.text(34, 352, ["• Thư mục ảnh (camera mô phỏng)", "• Tệp video", "• Camera IP (RTSP)", "• Webcam",
                     "• Camera cổng vào/ra"], size=14, anchor="start")
    s.line([(256, 306), (338, 306)])
    s.label(280, 292, "khung hình", size=11.5)
    s.box(960, 270, 212, 72, [("Thư mục media/", "bold"), "ảnh kết quả nhận diện"], fill="#f3f6f9")
    s.line([(890, 306), (958, 306)])
    s.box(960, 372, 212, 108, [("Tệp dữ liệu", "bold"), "YOLOv8m (ô tô)", "YOLOv8n (biển số, ký tự)",
                               "sơ đồ đường đi trong bãi"], fill="#f3f6f9")
    s.line([(960, 425), (892, 425)])
    s.cylinder(960, 505, 212, 100, [("MySQL / MariaDB", "bold"), "tlu_smart_parking"], fill="#f3f6f9")
    s.line([(892, 555), (958, 555)], start="arrow")
    return s


def erd() -> Svg:
    s = Svg(1200, 1000)
    W, HEAD, ROW = 270, 32, 21
    boxes = {}

    def entity(key, x, y, title, attrs):
        h = HEAD + ROW * len(attrs) + 6
        boxes[key] = (x, y, W, h)
        s.rect(x, y, W, h, fill="#ffffff", stroke=BLUE, rx=4, sw=1.5)
        s.raw(f'<path d="M{x},{y + 4} a4,4 0 0 1 4,-4 h{W - 8} a4,4 0 0 1 4,4 v{HEAD - 4} h-{W} z" '
              f'fill="{BLUE}"/>')
        s.text(x + W / 2, y + HEAD / 2, title, size=14.5, weight="bold", fill="#ffffff")
        for i, (k, name, typ) in enumerate(attrs):
            ry = y + HEAD + 3 + ROW * i + ROW / 2
            if i % 2:
                s.raw(f'<rect x="{x + 1}" y="{ry - ROW / 2}" width="{W - 2}" height="{ROW}" fill="#f4f7fb"/>')
            s.text(x + 10, ry, k, size=11.5, anchor="start", weight="bold",
                   fill=AMBER if k == "PK" else (BLUE if k.startswith("FK") else MUTED))
            s.text(x + 44, ry, name, size=13, anchor="start", weight="bold" if k == "PK" else "normal")
            s.text(x + W - 10, ry, typ, size=11.5, anchor="end", fill=MUTED)

    entity("users", 30, 20, "users (người dùng)", [
        ("PK", "id", "int"), ("UK", "username", "varchar(50)"), ("", "password_hash", "varchar(255)"),
        ("", "full_name", "varchar(100)"), ("", "role", "admin | staff"), ("", "is_active", "bool"),
        ("", "last_login_at", "datetime"), ("", "created_at", "datetime")])
    entity("areas", 435, 20, "parking_areas (khu vực)", [
        ("PK", "id", "int"), ("UK", "code", "varchar(20)"), ("", "name", "varchar(100)"),
        ("", "description", "text"), ("", "near_full_percent", "int"), ("", "created_at", "datetime")])
    entity("vehicles", 840, 20, "vehicles (ô tô)", [
        ("PK", "id", "int"), ("UK", "plate_number", "varchar(20)"), ("", "owner_name", "varchar(100)"),
        ("", "owner_type", "enum"), ("", "phone", "varchar(20)"), ("", "brand", "varchar(50)"),
        ("", "color", "varchar(30)"), ("", "note", "text"), ("", "created_at", "datetime")])
    entity("cameras", 30, 315, "cameras (camera)", [
        ("PK", "id", "int"), ("FK", "area_id", "int"), ("", "name", "varchar(100)"),
        ("", "source_type", "image|video|rtsp|webcam"), ("", "source_url", "varchar(500)"),
        ("", "status", "active|inactive|error"), ("", "frame_width", "int"), ("", "frame_height", "int"),
        ("", "last_frame_at", "datetime"), ("", "created_at", "datetime")])
    entity("slots", 435, 315, "parking_slots (vị trí đỗ)", [
        ("PK", "id", "int"), ("FK", "area_id", "int"), ("FK", "camera_id", "int, NULL"),
        ("", "code", "varchar(20)"), ("", "polygon", "json (0..1)"), ("", "is_active", "bool"),
        ("", "current_status", "free|occupied|unknown"), ("", "status_updated_at", "datetime")])
    entity("alerts", 840, 315, "alerts (cảnh báo)", [
        ("PK", "id", "int"), ("FK", "area_id", "int"), ("", "level", "near_full|full|camera_error"),
        ("", "message", "varchar(255)"), ("", "occupancy_percent", "float"), ("", "created_at", "datetime"),
        ("", "resolved_at", "datetime, NULL")])
    entity("runs", 30, 610, "detection_runs (lần nhận diện)", [
        ("PK", "id", "int"), ("FK", "camera_id", "int"), ("", "captured_at", "datetime"),
        ("", "source_name", "varchar(255)"), ("", "result_image", "varchar(255)"), ("", "car_count", "int"),
        ("", "occupied_count", "int"), ("", "free_count", "int"), ("", "inference_ms", "float"),
        ("", "model_name", "varchar(100)"), ("", "detections", "json")])
    entity("events", 435, 610, "slot_events (sự kiện ô)", [
        ("PK", "id", "int"), ("FK", "slot_id", "int"), ("FK", "run_id", "int, NULL"),
        ("", "event_type", "occupied | freed"), ("", "confidence", "float"), ("", "occurred_at", "datetime")])
    entity("gate", 840, 540, "gate_events (lượt vào/ra)", [
        ("PK", "id", "int"), ("", "gate", "varchar(50)"), ("", "direction", "in | out"),
        ("", "plate_number", "varchar(20)"), ("", "plate_key", "varchar(20)"), ("", "plate_confidence", "float"),
        ("", "status", "registered|stranger|unreadable"), ("FK", "vehicle_id", "int, NULL"),
        ("", "note", "varchar(255)"), ("", "source_name", "varchar(255)"), ("", "result_image", "varchar(255)"),
        ("", "inference_ms", "float"), ("", "detections", "json"), ("", "occurred_at", "datetime")])

    def bottom(k):
        x, y, w, h = boxes[k]
        return y + h

    ab = bottom("areas")
    # parking_areas 1 — n cameras
    s.line([(505, ab), (505, 270), (165, 270), (165, 315)], end=None)
    s.crow(505, ab, (0, -1), "one")
    s.crow(165, 315, (0, 1), "zero_many")
    s.label(330, 270, "có")
    # parking_areas 1 — n parking_slots
    s.line([(570, ab), (570, 315)], end=None)
    s.crow(570, ab, (0, -1), "one")
    s.crow(570, 315, (0, 1), "zero_many")
    s.label(570, 248, "gồm")
    # parking_areas 1 — n alerts
    s.line([(635, ab), (635, 282), (975, 282), (975, 315)], end=None)
    s.crow(635, ab, (0, -1), "one")
    s.crow(975, 315, (0, 1), "zero_many")
    s.label(800, 282, "phát sinh")
    # cameras 0..1 — n parking_slots
    s.line([(300, 430), (435, 430)], end=None)
    s.crow(300, 430, (-1, 0), "zero_one")
    s.crow(435, 430, (1, 0), "zero_many")
    s.label(367, 414, "quan sát")
    # cameras 1 — n detection_runs
    cb = bottom("cameras")
    s.line([(165, cb), (165, 610)], end=None)
    s.crow(165, cb, (0, -1), "one")
    s.crow(165, 610, (0, 1), "zero_many")
    s.label(204, (cb + 610) / 2, "tạo ra")
    # parking_slots 1 — n slot_events
    sb = bottom("slots")
    s.line([(570, sb), (570, 610)], end=None)
    s.crow(570, sb, (0, -1), "one")
    s.crow(570, 610, (0, 1), "zero_many")
    s.label(614, (sb + 610) / 2, "ghi nhận")
    # detection_runs 0..1 — n slot_events
    s.line([(300, 700), (435, 700)], end=None)
    s.crow(300, 700, (-1, 0), "zero_one")
    s.crow(435, 700, (1, 0), "zero_many")
    s.label(367, 684, "sinh ra")
    # vehicles 0..1 — n gate_events (đường vòng bên phải, tránh bảng alerts)
    vx, vy, vw, vh = boxes["vehicles"]
    s.line([(vx + vw, 130), (1160, 130), (1160, 640), (vx + vw, 640)], end=None)
    s.crow(vx + vw, 130, (-1, 0), "zero_one")
    s.crow(vx + vw, 640, (-1, 0), "zero_many")
    s.label(1160, 400, "nhận ra", size=12)
    # chú giải
    s.rect(400, 800, 350, 175, fill="#ffffff", stroke="#cbd5e1", rx=6)
    s.text(418, 822, "Chú giải", size=13.5, anchor="start", weight="bold")
    legend = [("one", "đúng một"), ("zero_one", "không hoặc một"), ("zero_many", "không hoặc nhiều")]
    for i, (kind, text) in enumerate(legend):
        y = 852 + i * 30
        s.line([(420, y), (480, y)], end=None)
        s.crow(480, y, (1, 0), kind)
        s.text(496, y, text, size=13, anchor="start")
    s.text(418, 946, "PK: khoá chính · FK: khoá ngoại · UK: duy nhất", size=12.5, anchor="start", fill=MUTED)
    return s


def erd_fees() -> Svg:
    """ERD phần thu phí và điều hướng: 3 bảng mới cùng các bảng liên quan (chỉ ghi các cột chính)."""
    s = Svg(1150, 830)
    W, HEAD, ROW = 270, 32, 21
    boxes = {}

    def entity(key, x, y, title, attrs, new=True):
        h = HEAD + ROW * len(attrs) + 6
        boxes[key] = (x, y, W, h)
        color = BLUE if new else "#64748b"
        s.rect(x, y, W, h, fill="#ffffff", stroke=color, rx=4, sw=1.5, dash=None if new else "6 4")
        s.raw(f'<path d="M{x},{y + 4} a4,4 0 0 1 4,-4 h{W - 8} a4,4 0 0 1 4,4 v{HEAD - 4} h-{W} z" '
              f'fill="{color}"/>')
        s.text(x + W / 2, y + HEAD / 2, title, size=14.5, weight="bold", fill="#ffffff")
        for i, (k, name, typ) in enumerate(attrs):
            ry = y + HEAD + 3 + ROW * i + ROW / 2
            if i % 2:
                s.raw(f'<rect x="{x + 1}" y="{ry - ROW / 2}" width="{W - 2}" height="{ROW}" fill="#f4f7fb"/>')
            s.text(x + 10, ry, k, size=11.5, anchor="start", weight="bold",
                   fill=AMBER if k == "PK" else (BLUE if k.startswith("FK") else MUTED))
            s.text(x + 44, ry, name, size=13, anchor="start", weight="bold" if k == "PK" else "normal")
            s.text(x + W - 10, ry, typ, size=11.5, anchor="end", fill=MUTED)

    entity("users", 30, 20, "users", [
        ("PK", "id", "int"), ("UK", "username", "varchar(50)"), ("", "full_name", "varchar(100)"),
        ("", "role", "admin | staff")], new=False)
    entity("vehicles", 435, 20, "vehicles", [
        ("PK", "id", "int"), ("UK", "plate_number", "varchar(20)"), ("", "owner_name", "varchar(100)"),
        ("", "owner_type", "enum")], new=False)
    entity("gate", 840, 20, "gate_events", [
        ("PK", "id", "int"), ("", "direction", "in | out"), ("", "plate_key", "varchar(20)"),
        ("", "status", "registered|stranger|…"), ("FK", "vehicle_id", "int, NULL"),
        ("", "occurred_at", "datetime")], new=False)
    entity("rates", 30, 330, "fee_rates (bảng giá)", [
        ("PK", "category", "enum (5 đối tượng)"), ("", "is_free", "bool"), ("", "base_hours", "int"),
        ("", "base_fee", "int (đồng)"), ("", "extra_hour_fee", "int (đồng)"), ("", "daily_cap", "int (0: không trần)"),
        ("", "grace_minutes", "int"), ("", "updated_at", "datetime")])
    entity("fees", 435, 300, "parking_fees (phiếu thu)", [
        ("PK", "id", "int"), ("FK", "exit_event_id", "int, UK"), ("FK", "entry_event_id", "int, NULL"),
        ("", "plate_number", "varchar(20)"), ("", "category", "enum"), ("FK", "vehicle_id", "int, NULL"),
        ("", "entered_at", "datetime, NULL"), ("", "exited_at", "datetime"), ("", "minutes", "int, NULL"),
        ("", "amount", "int (đồng)"), ("", "status", "unpaid|paid|free"), ("", "paid_at", "datetime, NULL"),
        ("FK", "collected_by", "int, NULL"), ("", "note", "varchar(255)")])
    entity("sugg", 840, 300, "slot_suggestions (gợi ý ô)", [
        ("PK", "id", "int"), ("FK", "gate_event_id", "int, UK, NULL"), ("FK", "area_id", "int"),
        ("FK", "slot_id", "int"), ("", "plate_number", "varchar(20)"), ("", "distance", "float (px)"),
        ("", "route", "json (đường đi)"), ("", "steps", "json (chỉ dẫn)"), ("", "created_at", "datetime")])
    entity("slots", 840, 640, "parking_slots", [
        ("PK", "id", "int"), ("FK", "area_id", "int"), ("", "code", "varchar(20)"),
        ("", "current_status", "free|occupied|…")], new=False)
    entity("areas", 435, 700, "parking_areas", [
        ("PK", "id", "int"), ("UK", "code", "varchar(20)"), ("", "name", "varchar(100)")], new=False)

    def rel(points, a_kind, b_kind, text, tx, ty):
        s.line(points, end=None)
        def sgn(v):
            return (v > 0) - (v < 0)
        (x1, y1), (x2, y2) = points[0], points[1]
        s.crow(x1, y1, (-sgn(x2 - x1), -sgn(y2 - y1)), a_kind)
        (x3, y3), (x4, y4) = points[-2], points[-1]
        s.crow(x4, y4, (sgn(x4 - x3), sgn(y4 - y3)), b_kind)
        if text:
            s.label(tx, ty, text, size=12)

    # vehicles 0..1 — n gate_events
    rel([(705, 85), (840, 85)], "zero_one", "zero_many", "nhận ra", 772, 70)
    # vehicles 0..1 — n parking_fees
    rel([(570, 142), (570, 300)], "zero_one", "zero_many", "của xe", 612, 225)
    # users 0..1 — n parking_fees (người thu)
    rel([(165, 142), (165, 255), (505, 255), (505, 300)], "zero_one", "zero_many", "thu tiền", 330, 255)
    # gate_events (lượt ra) 1 — 0..1 parking_fees; (lượt vào) 0..1 — n parking_fees.
    # Đường nối cao hơn ở gate_events đi vòng xa hơn và vào parking_fees cao hơn để hai đường không cắt nhau.
    rel([(840, 150), (752, 150), (752, 366), (705, 366)], "one", "zero_one", "lượt ra", 752, 250)
    rel([(840, 172), (780, 172), (780, 388), (705, 388)], "zero_one", "zero_many", "lượt vào", 780, 300)
    # gate_events 0..1 — 0..1 slot_suggestions
    gx, gy, gw, gh = boxes["gate"]
    rel([(975, gy + gh), (975, 300)], "zero_one", "zero_one", "gợi ý cho", 1018, (gy + gh + 300) / 2)
    # parking_slots 1 — n slot_suggestions
    sx, sy, sw, sh = boxes["sugg"]
    rel([(975, 640), (975, sy + sh)], "one", "zero_many", "ô được gợi ý", 1030, (640 + sy + sh) / 2)
    # parking_areas 1 — n parking_slots
    rel([(705, 745), (840, 745)], "one", "zero_many", "gồm", 772, 730)
    # parking_areas 1 — n slot_suggestions
    rel([(690, 700), (690, 668), (808, 668), (808, 470), (840, 470)], "one", "zero_many", "", 0, 0)
    # fee_rates — parking_fees: áp giá theo đối tượng (không có khoá ngoại)
    s.line([(300, 440), (435, 440)], end=None, dash="6 4")
    s.label(367, 424, "áp giá theo", size=12)
    s.label(367, 456, "category", size=12)
    # chú giải
    s.rect(30, 600, 370, 210, fill="#ffffff", stroke="#cbd5e1", rx=6)
    s.text(48, 622, "Chú giải", size=13.5, anchor="start", weight="bold")
    legend = [("one", "đúng một"), ("zero_one", "không hoặc một"), ("zero_many", "không hoặc nhiều")]
    for i, (kind, text) in enumerate(legend):
        y = 650 + i * 28
        s.line([(50, y), (110, y)], end=None)
        s.crow(110, y, (1, 0), kind)
        s.text(126, y, text, size=13, anchor="start")
    s.raw(f'<rect x="50" y="730" width="34" height="16" fill="{BLUE}" rx="2"/>')
    s.text(96, 738, "bảng mới cho thu phí, điều hướng", size=12.5, anchor="start")
    s.raw('<rect x="50" y="756" width="34" height="16" fill="#64748b" rx="2"/>')
    s.text(96, 764, "bảng đã có (chỉ ghi cột liên quan)", size=12.5, anchor="start")
    s.text(48, 792, "PK: khoá chính · FK: khoá ngoại · UK: duy nhất", size=12.5, anchor="start", fill=MUTED)
    return s


def sequence() -> Svg:
    s = Svg(1200, 700)
    names = [["Người dùng /", "Bộ hẹn giờ"], ["REST API"], ["Lớp nghiệp vụ", "(services)"],
             ["Nguồn camera"], ["Mô-đun AI", "(YOLOv8m)"], ["Xác định ô", "(occupancy)"], ["CSDL MySQL"]]
    xs = [90] + [290 + i * 160 for i in range(len(names) - 1)]
    for x, name in zip(xs, names):
        s.box(x - 75, 15, 150, 50, name, fill="#e8f1fb", stroke=BLUE, weight="bold", size=13.5)
        s.line([(x, 65), (x, 680)], end=None, dash="5 5", color="#94a3b8")
    msgs = [
        (0, 1, 100, "POST /api/cameras/{id}/detect", False),
        (1, 2, 140, "process_frame(camera)", False),
        (2, 3, 180, "next_frame()", False),
        (3, 2, 220, "khung hình (ảnh)", True),
        (2, 4, 260, "detect_cars(ảnh)", False),
        (4, 2, 300, "hộp ô tô + độ tin cậy", True),
        (2, 5, 340, "compute_slot_status(ô, xe)", False),
        (5, 2, 380, "trạng thái từng ô", True),
        (2, 6, 475, "lưu detection_runs, parking_slots, slot_events", False),
        (2, 6, 525, "mở / đóng alerts", False),
        (6, 2, 565, "commit", True),
        (2, 1, 605, "kết quả lần nhận diện", True),
        (1, 0, 645, "JSON: số xe, số ô có xe / trống", True),
    ]
    for a, b, y, text, ret in msgs:
        x1 = xs[a] + (6 if b > a else -6)
        x2 = xs[b] + (-6 if b > a else 6)
        if a == 0:
            x1 = xs[a]
        if b == 0:
            x2 = xs[b]
        s.line([(x1, y), (x2, y)], end="open" if ret else "arrow", dash="6 4" if ret else None)
        s.label((x1 + x2) / 2, y - 11, text, size=12.5, fill=INK)
    for (a, top, bot) in [(1, 92, 648), (2, 132, 608)]:
        s.rect(xs[a] - 6, top, 12, bot - top, fill="#dbe7f5", stroke=BLUE, rx=1, sw=1)
    # tự gọi: vẽ và lưu ảnh
    x = xs[2] + 6
    s.line([(x, 410), (x + 40, 410), (x + 40, 432), (x + 2, 432)])
    s.label(x + 48, 421, "vẽ khung, lưu ảnh kết quả", anchor="start", fill=INK)
    return s


def gate_sequence() -> Svg:
    """Tuần tự xử lý khi xe qua cổng: đọc biển số, đối chiếu, gợi ý chỗ (xe vào) hoặc tính phí (xe ra)."""
    s = Svg(1270, 830)
    names = [["Nhân viên", "(trang Cổng vào/ra)"], ["REST API"], ["Nghiệp vụ cổng", "(gate.py)"],
             ["Đọc biển số", "(plate_reader)"], ["Ghép ký tự", "(plate_text)"],
             ["Điều hướng, thu phí", "(guide.py, fees.py)"], ["CSDL MySQL"]]
    xs = [95] + [275 + i * 180 for i in range(len(names) - 1)]
    for x, name in zip(xs, names):
        s.box(x - 82, 15, 164, 50, name, fill="#e8f1fb", stroke=BLUE, weight="bold", size=13)
        s.line([(x, 65), (x, 812)], end=None, dash="5 5", color="#94a3b8")
    msgs = [
        (0, 1, 100, "POST /api/gate/recognize", False),
        (1, 2, 140, "process_gate(ảnh, hướng)", False),
        (2, 3, 180, "read_plates(ảnh)", False),
        (3, 4, 310, "read_chars(các ký tự)", False),
        (4, 3, 350, "chuỗi biển số (51G-290.34)", True),
        (3, 2, 390, "biển số + độ tin cậy", True),
        (2, 6, 430, "tìm ô tô theo biển số", False),
        (6, 2, 470, "ô tô đã đăng ký / không có", True),
        (2, 6, 545, "lưu gate_events", False),
        (2, 5, 585, "xe vào: suggest() · xe ra: create_for_exit()", False),
        (5, 6, 690, "lưu gợi ý / phiếu thu", False),
        (5, 2, 730, "ô gợi ý + đường đi / phiếu thu", True),
        (2, 1, 765, "lượt vào/ra", True),
        (1, 0, 800, "kết quả (JSON)", True),
    ]
    for a, b, y, text, ret in msgs:
        x1 = xs[a] + (6 if b > a else -6)
        x2 = xs[b] + (-6 if b > a else 6)
        if a == 0:
            x1 = xs[a]
        if b == 0:
            x2 = xs[b]
        s.line([(x1, y), (x2, y)], end="open" if ret else "arrow", dash="6 4" if ret else None)
        if abs(b - a) < 3:
            s.label((x1 + x2) / 2, y - 11, text, size=12.5, fill=INK)
        else:   # thông điệp dài: ghi nhãn sát đầu bên trái để không bị thanh kích hoạt che
            s.label(min(x1, x2) + 12, y - 11, text, size=12.5, fill=INK, anchor="start")
    for (a, top, bot) in [(1, 92, 808), (2, 132, 773), (3, 172, 398), (5, 578, 738)]:
        s.rect(xs[a] - 6, top, 12, bot - top, fill="#dbe7f5", stroke=BLUE, rx=1, sw=1)
    # tự gọi trong mô-đun đọc biển số
    x = xs[3] + 6
    s.line([(x, 205), (x + 40, 205), (x + 40, 225), (x + 2, 225)])
    s.label(x + 48, 215, "YOLOv8n: tìm vùng biển số", anchor="start", fill=INK)
    s.line([(x, 250), (x + 40, 250), (x + 40, 270), (x + 2, 270)])
    s.label(x + 48, 260, "cắt vùng biển, YOLOv8n: tìm ký tự", anchor="start", fill=INK)
    # tự gọi trong nghiệp vụ cổng: phân loại
    x = xs[2] + 6
    s.line([(x, 495), (x + 40, 495), (x + 40, 517), (x + 2, 517)])
    s.label(x + 48, 506, "xác định: đã đăng ký / xe lạ / không đọc được; lưu ảnh", anchor="start", fill=INK)
    # tự gọi trong điều hướng / thu phí
    x = xs[5] + 6
    s.line([(x, 605), (x + 40, 605), (x + 40, 625), (x + 2, 625)])
    s.label(x + 48, 615, "Dijkstra: ô trống gần nhất", anchor="start", fill=INK)
    s.line([(x, 640), (x + 40, 640), (x + 40, 660), (x + 2, 660)])
    s.label(x + 48, 650, "tính phí theo bảng giá", anchor="start", fill=INK)
    s.note(14, 560, 162, 92, ["Biển số lệch 1 ký tự", "với đúng một ô tô", "đã đăng ký: coi là", "khớp gần đúng"],
           size=12.5)
    return s


def flowchart() -> Svg:
    s = Svg(760, 1025)
    cx = 340

    def terminal(y, text):
        s.box(cx - 80, y - 22, 160, 44, text, fill=BLUE, stroke=BLUE, color="#ffffff", rx=22, weight="bold")

    def step(y, lines, h=56):
        s.box(cx - 200, y - h / 2, 400, h, lines, fill=FILL, stroke=LINE)

    terminal(40, "Bắt đầu")
    s.line([(cx, 62), (cx, 92)])
    step(118, ["Lấy khung hình từ camera", "(thư mục ảnh, video, RTSP, webcam)"])
    s.line([(cx, 146), (cx, 172)])
    step(200, ["YOLOv8m phát hiện ô tô", "(độ tin cậy ≥ 0,35; ảnh 640 px)"])
    s.line([(cx, 228), (cx, 254)])
    step(292, ["Tính điểm chồng lấn của mỗi xe với mỗi ô:", "diện tích giao ÷ diện tích ô,",
               "cộng 1 nếu tâm xe nằm trong ô"], h=74)
    s.line([(cx, 329), (cx, 355)])
    step(383, ["Gán xe vào ô có điểm cao nhất (≥ 0,3);", "một ô nhiều xe thì giữ xe tin cậy nhất"])
    s.line([(cx, 411), (cx, 466)])
    # vòng lặp cho từng ô
    s.rect(110, 436, 590, 362, fill="none", stroke="#94a3b8", rx=10, dash="7 5")
    s.text(124, 452, "Lặp cho từng ô đỗ", size=13, anchor="start", weight="bold", fill=MUTED)
    s.diamond(cx, 515, 260, 96, ["Trạng thái mới khác", "trạng thái cũ?"])
    s.line([(cx, 563), (cx, 590)])
    s.label(cx + 18, 577, "Có", anchor="start", fill=INK)
    s.diamond(cx, 638, 260, 96, ["Lặp lại đủ N", "khung hình liên tiếp?"])
    s.line([(cx, 686), (cx, 704)])
    s.label(cx + 18, 695, "Có", anchor="start", fill=INK)
    step(730, ["Cập nhật trạng thái ô,", "ghi sự kiện “có xe” / “trống”"], h=50)
    s.line([(cx + 130, 515), (640, 515), (640, 784), (cx, 784)], end=None)
    s.line([(cx + 130, 638), (640, 638)], end=None)
    s.label(cx + 150, 501, "Không", anchor="start", fill=INK)
    s.label(cx + 150, 624, "Không", anchor="start", fill=INK)
    s.line([(cx, 755), (cx, 826)])
    step(854, ["Tính tỷ lệ lấp đầy khu vực;", "mở / đóng cảnh báo (độ trễ 5%)"])
    s.line([(cx, 882), (cx, 900)])
    step(922, "Lưu lần nhận diện và ảnh kết quả", h=44)
    s.line([(cx, 944), (cx, 970)])
    terminal(992, "Kết thúc")
    return s


def alert_states() -> Svg:
    s = Svg(1000, 370)
    states = {"normal": (60, 140), "near": (400, 140), "full": (740, 140)}
    titles = {"normal": ["Bình thường", "(không cảnh báo)"], "near": ["Gần đầy", "(near_full)"],
              "full": ["Đầy", "(full)"]}
    fills = {"normal": GREEN_BG, "near": "#fff4e0", "full": RED_BG}
    strokes = {"normal": GREEN, "near": AMBER, "full": RED}
    for k, (x, y) in states.items():
        s.box(x, y, 200, 64, [(titles[k][0], "bold"), titles[k][1]], fill=fills[k], stroke=strokes[k],
              rx=18, sw=1.8)
    s.raw(f'<circle cx="20" cy="172" r="8" fill="{INK}"/>')
    s.line([(28, 172), (58, 172)])
    s.curve((230, 140), (330, 95), (420, 140))
    s.label(325, 108, "tỷ lệ ≥ ngưỡng (85%)", fill=INK)
    s.curve((420, 204), (330, 250), (230, 204))
    s.label(325, 238, "tỷ lệ < ngưỡng − 5% (80%)", fill=INK)
    s.curve((570, 140), (670, 95), (760, 140))
    s.label(665, 108, "mọi ô đều có xe", fill=INK)
    s.curve((760, 204), (670, 250), (570, 204))
    s.label(665, 238, "có ô trống, tỷ lệ ≥ 80%", fill=INK)
    s.curve((840, 204), (500, 420), (160, 204))
    s.label(500, 334, "tỷ lệ < 80%", fill=INK)
    s.curve((160, 140), (500, -5), (840, 140))
    s.label(500, 50, "mọi ô đều có xe", fill=INK)
    return s


def training() -> Svg:
    s = Svg(1200, 290)
    steps = [
        [("Bộ dữ liệu PUCPR+", "bold"), "125 ảnh 1280×720", "16.861 ô tô có nhãn"],
        [("Chuyển nhãn", "bold"), "sang định dạng YOLO", "100 ảnh train, 25 ảnh test"],
        [("Huấn luyện YOLOv8m", "bold"), "khởi tạo từ COCO", "50 epoch, ảnh 640"],
        [("Đánh giá", "bold"), "trên 25 ảnh test", "P, R, mAP50, mAP50-95"],
        [("Chọn trọng số", "bold"), "best.pt"],
        [("Tích hợp hệ thống", "bold"), "detector.py", "ngưỡng tin cậy 0,35"],
    ]
    w, gap = 170, 30
    for i, lines in enumerate(steps):
        x = 12 + i * (w + gap)
        s.box(x, 30, w, 96, lines, fill=FILL if i < 5 else "#e8f6ee", stroke=BLUE if i < 5 else GREEN,
              size=13.5)
        if i:
            s.line([(x - gap, 78), (x - 2, 78)])
    s.box(217, 180, 410, 70, [("Sinh vị trí đỗ từ nhãn tập huấn luyện", "bold"),
                              "gom cụm hộp xe theo IoU → 315 ô (data/slots_pucpr.json)"],
          fill="#f3f6f9", stroke=LINE, size=13.5)
    s.line([(98, 126), (98, 215), (215, 215)])
    s.line([(627, 215), (1097, 215), (1097, 128)])
    s.label(860, 215, "vùng ô đỗ", size=12)
    return s


def slot_demo() -> Svg:
    s = Svg(780, 360)
    slots = [("A", 110, RED, RED_BG), ("B", 300, GREEN, GREEN_BG), ("C", 490, GREEN, GREEN_BG)]
    for name, x, stroke, fill in slots:
        s.rect(x, 70, 180, 180, fill=fill, stroke=stroke, rx=2, sw=2.2)
        s.text(x + 14, 88, f"Ô {name}", size=14, anchor="start", weight="bold", fill=stroke)
    # hộp ô tô do YOLOv8m phát hiện: x 140–320, y 100–235
    s.rect(140, 100, 180, 135, fill="none", stroke="#e6b800", rx=2, sw=3)
    s.raw('<circle cx="230" cy="167.5" r="6" fill="#e6b800"/>')
    s.label(230, 186, "tâm xe", size=12, fill=INK)
    s.label(230, 116, "ô tô (conf 0,92)", size=12.5, fill=INK, bg="#fff8db")
    s.text(200, 280, ["giao 150×135 ÷ 180×180 = 0,63", "+ 1 (tâm xe trong ô) = 1,63"], size=13)
    s.text(390, 280, ["giao 20×135 ÷ 180×180", "= 0,08"], size=13)
    s.text(580, 280, ["giao = 0"], size=13)
    s.text(200, 330, "→ ô A: CÓ XE", size=14, weight="bold", fill=RED)
    s.text(390, 330, "→ ô B: trống", size=14, weight="bold", fill=GREEN)
    s.text(580, 330, "→ ô C: trống", size=14, weight="bold", fill=GREEN)
    s.text(390, 30, "Xe được gán cho ô có điểm cao nhất (≥ 0,3); mỗi xe chỉ chiếm một ô",
           size=14.5, weight="bold", fill=INK)
    return s


def run_flow() -> Svg:
    """Luồng chạy tổng thể: khởi động -> máy chủ khởi động -> hai luồng song song -> dừng."""
    s = Svg(990, 900)

    def band(y, h, title):
        s.rect(10, y, 970, h, fill="none", stroke="#94a3b8", rx=10, dash="7 5")
        s.text(26, y + 18, title, size=14.5, anchor="start", weight="bold", fill=BLUE)

    def box(x, y, w, h, lines, size=13.5, **kw):
        s.box(x, y, w, h, lines, size=size, **kw)

    # Giai đoạn 1: script khởi động
    band(12, 140, "Giai đoạn 1. Khởi động: start_demo.bat → start_demo.ps1")
    texts = [["Tìm Python của", "môi trường đồ án", "(D:\\venvs\\datn)"],
             ["Cổng 3306 chưa mở?", "→ bật MySQL của XAMPP,", "chờ tối đa 30 giây"],
             ["python -m app.seed: tạo CSDL,", "8 bảng, tài khoản admin,", "khu vực, CAM-A1, 315 ô"],
             ["uvicorn app.main:app", "tại 127.0.0.1:8000,", "tự nhận diện mỗi 10 giây"]]
    for i, lines in enumerate(texts):
        x = 25 + i * 240
        box(x, 50, 215, 86, lines)
        if i:
            s.line([(x - 25, 93), (x, 93)])
    s.line([(852, 136), (852, 166), (290, 166), (290, 215)])

    # Giai đoạn 2: lifespan của FastAPI
    band(180, 112, "Giai đoạn 2. Máy chủ khởi động")
    box(25, 215, 280, 64, ["Nạp YOLOv8m (best.pt) một lần,", "chạy thử 1 ảnh cho nóng máy"])
    box(330, 215, 280, 64, ["Tạo tác vụ nền", "“vòng giám sát” (chu kỳ 10 giây)"])
    box(640, 215, 300, 64, ["Bắt đầu nhận yêu cầu HTTP:", "trang web, REST API, ảnh /media"])
    s.line([(305, 247), (330, 247)])
    s.line([(610, 247), (640, 247)])
    s.line([(470, 279), (470, 305), (340, 305), (340, 380)])
    s.line([(930, 279), (930, 380)])

    # Giai đoạn 3: hai luồng song song dùng chung CSDL
    band(318, 482, "Giai đoạn 3. Hoạt động (song song)")
    s.text(160, 362, "Vòng giám sát (tác vụ nền)", size=13, weight="bold", fill=MUTED)
    s.text(495, 362, "Dữ liệu", size=13, weight="bold", fill=MUTED)
    s.text(760, 362, "Người dùng (trình duyệt)", size=13, weight="bold", fill=MUTED)

    box(30, 380, 340, 50, ["Lấy các camera đang hoạt động", "(bỏ qua camera “ngừng hoạt động”)"])
    box(30, 450, 340, 50, ["next_frame(): lấy khung hình kế tiếp", "(CAM-A1: ảnh tiếp theo trong 25 ảnh)"])
    box(30, 520, 340, 110, [("process_frame() – app/services.py", "bold"),
                            "1. YOLOv8m phát hiện ô tô (tin cậy ≥ 0,35)",
                            "2. Gán xe vào 315 ô → có xe / trống",
                            "3. Ô đổi trạng thái → ghi sự kiện",
                            "4. Cập nhật cảnh báo, lưu ảnh kết quả"], fill=GREEN_BG, stroke=GREEN)
    box(30, 650, 340, 40, "Chờ 10 giây")
    for y0, y1 in ((430, 450), (500, 520), (630, 650)):
        s.line([(200, y0), (200, y1)])
    s.line([(30, 670), (18, 670), (18, 405), (30, 405)])
    s.note(30, 710, 340, 56, ["Camera lỗi: chuyển trạng thái “lỗi”, mở cảnh", "báo; vòng vẫn chạy tiếp các camera khác"],
           size=12.5)

    s.cylinder(410, 470, 170, 90, ["MySQL", "tlu_smart_parking"])
    s.box(410, 596, 170, 50, ["Thư mục media/", "(ảnh kết quả)"], size=13)
    s.line([(370, 540), (410, 540)])
    s.line([(370, 621), (410, 621)])
    s.line([(580, 530), (620, 530)])
    s.line([(580, 610), (620, 610)])
    s.label(390, 556, "ghi", size=11)
    s.label(600, 546, "đọc", size=11)

    box(620, 380, 340, 50, ["Mở 127.0.0.1:8000 → trang /login,", "đăng nhập → cookie phiên ký HMAC"])
    box(620, 450, 340, 50, ["Middleware kiểm tra phiên và quyền", "(chưa đăng nhập: 401; sai quyền: 403)"])
    box(620, 520, 340, 110, [("Tổng quan (Dashboard)", "bold"), "gọi /api/dashboard mỗi 5 giây → số ô,",
                             "tỷ lệ lấp đầy, ảnh kết quả mới nhất,", "sơ đồ 315 ô, sự kiện, cảnh báo"],
        fill=GREEN_BG, stroke=GREEN)
    box(620, 650, 340, 66, ["Bấm “Nhận diện ngay” hoặc tải ảnh lên:", "POST /api/cameras/{id}/detect",
                            "→ chạy process_frame() như vòng giám sát"])
    box(620, 736, 340, 50, ["Lịch sử, Thống kê, Cảnh báo; quản lý khu", "vực, camera, ô đỗ, ô tô, tài khoản"])
    for y0, y1 in ((430, 450), (500, 520), (630, 650), (716, 736)):
        s.line([(790, y0), (790, y1)])

    # Giai đoạn 4: dừng
    band(818, 70, "Giai đoạn 4. Dừng")
    s.text(495, 862, "Nhấn Ctrl+C ở cửa sổ máy chủ → huỷ vòng giám sát, tắt uvicorn. MySQL vẫn chạy cho lần sau "
           "(tắt bằng XAMPP hoặc tác vụ VS Code).", size=13)
    return s


def parking_lifecycle() -> Svg:
    """Vòng đời một lượt gửi xe: xe vào cổng -> trong bãi -> xe ra cổng (tài liệu giải thích nghiệp vụ)."""
    s = Svg(1200, 700)
    w, gap = 340, 26
    cols = [(30, "XE VÀO CỔNG"), (430, "TRONG BÃI"), (830, "XE RA CỔNG")]
    for x, title in cols:
        s.box(x, 20, w, 46, title, fill=BLUE, stroke=BLUE, color="#ffffff", weight="bold", size=15)
    gate_fill, guide_fill, fee_fill = FILL, (GREEN_BG, GREEN), ("#fff4e0", AMBER)
    steps = [
        [(["Camera cổng chụp ảnh ô tô đi vào"], 56, None),
         (["Đọc biển số: YOLOv8n tìm biển số", "→ YOLOv8n đọc ký tự → ghép chuỗi"], 56, None),
         ([("Đối chiếu danh sách ô tô đăng ký", "bold"), "• Đã đăng ký: biết chủ xe, đối tượng",
           "• Xe lạ: cảnh báo, vẫn cho vào", "• Không đọc được: nhân viên xử lý"], 100, None),
         (["Ghi lượt vào: thời điểm, biển số,", "đối tượng, ảnh kết quả"], 56, None),
         (["Gợi ý ô trống có đường đi ngắn nhất", "từ cổng; giữ chỗ ô đó 10 phút"], 56, guide_fill),
         (["Hiện ô, đường đi, chỉ dẫn bằng lời;", "cập nhật Bảng chỉ dẫn ở cổng"], 56, guide_fill)],
        [(["Người lái theo chỉ dẫn, đỗ xe vào ô"], 56, None),
         (["Camera bãi: YOLOv8m phát hiện ô tô", "(chu kỳ 10 giây, toàn bãi)"], 56, None),
         (["Gán xe vào vùng ô → ô chuyển", "“có xe”; ghi sự kiện, ảnh kết quả"], 56, None),
         (["Tính tỷ lệ lấp đầy; cảnh báo", "gần đầy (85%), đầy"], 56, None),
         (["Trang Thu phí: phí tạm tính", "nếu xe ra ngay lúc này"], 56, fee_fill)],
        [(["Camera cổng chụp ảnh ô tô đi ra"], 56, None),
         (["Đọc biển số, đối chiếu danh sách", "(giống lúc vào)"], 56, None),
         (["Ghi lượt ra; tìm lượt vào gần nhất", "của cùng biển số"], 56, None),
         (["Tính phí theo đối tượng", "và thời gian gửi"], 56, fee_fill),
         (["Lập phiếu thu: “Chờ thu” (phí > 0)", "hoặc “Miễn phí”"], 56, fee_fill),
         (["Nhân viên thu tiền, bấm “Đã thu”:", "lưu người thu, giờ thu;", "cộng vào doanh thu"], 74, fee_fill)],
    ]
    mids = []
    for (x, _), col in zip(cols, steps):
        y, col_mids = 86, []
        for i, (lines, h, style) in enumerate(col):
            fill, stroke = style if style else (gate_fill, LINE)
            s.box(x, y, w, h, lines, fill=fill, stroke=stroke, size=14)
            col_mids.append(y + h / 2)
            if i < len(col) - 1:
                s.line([(x + w / 2, y + h), (x + w / 2, y + h + gap)])
            y += h + gap
        mids.append(col_mids)
    # nối cột: xe vào bãi, xe ra về cổng
    for (x, _), (nx, _), a, b, text in [(cols[0], cols[1], mids[0][-1], mids[1][0], "vào bãi"),
                                       (cols[1], cols[2], mids[1][-1], mids[2][0], "ra cổng")]:
        mid_x = x + w + (nx - x - w) / 2
        s.line([(x + w, a), (mid_x, a), (mid_x, b), (nx, b)])
        s.label(mid_x, (a + b) / 2, text, size=12.5, fill=INK)
    s.note(440, 520, 320, 92, ["Camera bãi chạy liên tục cho cả bãi,", "không phụ thuộc từng lượt xe; điều",
                               "hướng luôn dùng trạng thái ô mới nhất"], size=13)
    # chú giải màu
    for i, (fill, stroke, text) in enumerate([(FILL, LINE, "nhận dạng"), (GREEN_BG, GREEN, "điều hướng"),
                                              ("#fff4e0", AMBER, "thu phí")]):
        x = 440 + i * 108
        s.rect(x, 640, 18, 18, fill=fill, stroke=stroke, rx=3)
        s.text(x + 26, 649, text, size=13, anchor="start", fill=MUTED)
    return s


def plate_pipeline() -> Svg:
    """Các bước đọc biển số: hai mô hình YOLOv8n và thuật toán ghép ký tự (tài liệu giải thích thuật toán)."""
    s = Svg(1200, 520)
    w, h = 255, 92
    xs = [30, 325, 620, 915]
    row1 = [
        [("Ảnh camera cổng", "bold"), "ảnh ô tô đi qua cổng", "(tải lên hoặc thư mục mẫu)"],
        [("YOLOv8n thứ nhất: tìm biển số", "bold"), "1 lớp · ảnh 320 · tin cậy ≥ 0,4", "giữ tối đa 3 biển"],
        [("Cắt vùng biển số", "bold"), "nới thêm 6% chiều ngang,", "12% chiều dọc mỗi phía"],
        [("YOLOv8n thứ hai: tìm ký tự", "bold"), "30 lớp · ảnh 256 · tin cậy ≥ 0,35", "NMS không phân biệt lớp"],
    ]
    row2 = [
        [("Bỏ hộp trùng", "bold"), "hai hộp có IoU ≥ 0,6:", "giữ ký tự tin cậy hơn"],
        [("Chia dòng", "bold"), "khoảng cách dọc lớn nhất", "> 0,5 × chiều cao ký tự → 2 dòng"],
        [("Sửa nhầm chữ – số", "bold"), "vị trí 1–2 và từ 5 trở đi: số;", "vị trí 3: chữ"],
        [("Kiểm tra định dạng", "bold"), "2 số + sê-ri + 4–5 số;", "hiển thị dạng 30A-123.45"],
    ]
    examples = ["3 0 A [4?] 1 2 3 4 S → bỏ [4?]", "dòng trên 30A · dòng dưới 1234S", "S ở vị trí 8 → 5",
                "30A12345 → 30A-123.45"]
    for i, x in enumerate(xs):
        s.box(x, 30, w, h, row1[i], fill=GREEN_BG if i in (1, 3) else FILL,
              stroke=GREEN if i in (1, 3) else LINE, size=14)
        s.box(x, 200, w, h, row2[i], size=14)
        s.text(x + w / 2, 312, f"Ví dụ: {examples[i]}", size=12.5, fill=MUTED, italic=True)
        if i < 3:
            s.line([(x + w, 76), (xs[i + 1], 76)])
            s.line([(x + w, 246), (xs[i + 1], 246)])
    s.line([(xs[3] + w / 2, 122), (xs[3] + w / 2, 156), (xs[0] + w / 2, 156), (xs[0] + w / 2, 200)])
    s.label(600, 156, "danh sách ký tự kèm hộp bao và độ tin cậy", size=12.5, fill=INK)
    s.line([(xs[3] + w, 246), (1186, 246), (1186, 404), (1080, 404)])
    s.box(440, 372, 640, 64, [("Đối chiếu danh sách ô tô", "bold"),
                               "khớp đúng, hoặc lệch đúng 1 ký tự (Levenshtein) với duy nhất 1 xe"], size=14)
    outcomes = [("Xe đã đăng ký", GREEN_BG, GREEN), ("Xe lạ: cảnh báo", RED_BG, RED),
                ("Chuỗi sai định dạng: “Không đọc được”", "#fff4e0", AMBER)]
    widths = [len(text) * 7.4 + 28 for text, _, _ in outcomes]
    x = 760 - (sum(widths) + 18 * (len(widths) - 1)) / 2
    s.text(x - 14, 474, "Kết quả của một lượt:", size=14, anchor="end", weight="bold")
    for (text, fill, stroke), tw in zip(outcomes, widths):
        s.box(x, 456, tw, 36, text, fill=fill, stroke=stroke, size=13.5, rx=18)
        x += tw + 18
    return s


DIAGRAMS = {
    "luong_chay_tong_the": run_flow,
    "usecase_tong_quat": usecase,
    "phan_ra_chuc_nang": bfd,
    "kien_truc_he_thong": architecture,
    "erd": erd,
    "erd_thu_phi_dieu_huong": erd_fees,
    "tuan_tu_nhan_dien": sequence,
    "tuan_tu_bien_so": gate_sequence,
    "luu_do_xac_dinh_o": flowchart,
    "trang_thai_canh_bao": alert_states,
    "quy_trinh_huan_luyen": training,
    "minh_hoa_gan_o": slot_demo,
    "vong_doi_luot_gui_xe": parking_lifecycle,
    "quy_trinh_doc_bien_so": plate_pipeline,
}


async def render(only: list[str]):
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    async with Browser(800, 600, scale=2) as browser:
        for name, build in DIAGRAMS.items():
            if only and name not in only:
                continue
            svg = build()
            path = svg.save(name)
            await browser.resize(svg.w, svg.h, 2)
            await browser.goto(path.as_uri(), settle=0.2)
            out = await browser.screenshot(PNG_DIR / f"{name}.png", selector="svg")
            print(f"{name}: {svg.w}x{svg.h} -> {out.relative_to(ROOT)}")


if __name__ == "__main__":
    asyncio.run(render(sys.argv[1:]))
