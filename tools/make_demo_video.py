"""Quay video demo hệ thống TLU Smart Parking (khoảng 3 phút, không có tiếng).

Chrome không giao diện được điều khiển theo một kịch bản cố định: đăng nhập, Dashboard,
nhận diện ngay, xe vào cổng (đọc biển số, gợi ý ô trống, chỉ đường), xe ra cổng (tính phí,
bấm "Đã thu"), trang Thu phí, Bảng chỉ dẫn, lịch sử, thống kê, cảnh báo, quản lý vị trí đỗ
và ô tô, giao diện điện thoại. Khung hình lấy bằng Page.startScreencast; con trỏ chuột, vòng sáng khi bấm và
dòng chú thích được vẽ thêm khi dựng video. Video được ghi H.264 bằng OpenCV rồi nén lại
bằng tools/nen_video.ps1 (bộ chuyển mã có sẵn của Windows).

Yêu cầu: server đang chạy (mặc định http://127.0.0.1:8000), nên tắt vòng tự động
(start_demo.ps1 -AutoDetectSeconds 0) để thứ tự ảnh của camera mô phỏng cố định; tài khoản
admin như tools/capture_ui.py. Trước khi quay, script nhận diện liên tiếp tới khi ảnh hiện tại
là ANH_BAT_DAU, để Dashboard mở đầu bằng bãi khá đông và lần "Nhận diện ngay" trong video ra
ảnh kế tiếp gần đầy. Ảnh xe ở cổng lấy trong data/demo_cong: xe vào là một xe đã đăng ký
đang không ở trong bãi (nếu mọi xe đều trong bãi thì script cho một xe miễn phí ra trước), xe ra là một xe đang trong bãi có phí tạm tính > 0 (ưu tiên xe đã
đăng ký), nên số tiền trong video là phí thật theo thời gian xe đã gửi. Ô tô thêm trong video
được xoá ngay trong video.

Chạy:  python tools/make_demo_video.py            (quay rồi dựng video)
       python tools/make_demo_video.py --dung-lai  (chỉ dựng lại từ bản thu gần nhất)
Kết quả: docs/video/Demo_TLU_Smart_Parking.mp4 và docs/video/phu_de.srt
"""

import asyncio
import base64
import bisect
import json
import pickle
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_ui import BASE, TITLES, admin_password, api, login  # noqa: E402
from cdp_browser import Browser  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "video"
W, H, FPS = 1600, 900, 12
NAVY = (75, 41, 19)  # BGR của #13294B
FONT = "C:/Windows/Fonts/segoeui.ttf"
FONT_BOLD = "C:/Windows/Fonts/segoeuib.ttf"
LOGO = ROOT / "docs" / "bao_cao" / "logo_tlu.png"
ANH_BAT_DAU = "669_Rainy.jpg"  # 225/315 ô có xe; ảnh kế tiếp 670_Rainy.jpg có 302 ô có xe
DEMO_CONG = ROOT / "data" / "demo_cong"


class Recorder:
    """Thu khung hình screencast, vị trí con trỏ và chú thích theo thời gian."""

    def __init__(self, b: Browser):
        self.b = b
        self.t0 = time.monotonic()
        self.frames: list[tuple[float, bytes]] = []
        self.cursor: list[tuple[float, float | None, float | None]] = []
        self.clicks: list[tuple[float, float, float]] = []
        self.captions: list[tuple[float, str]] = []
        self.pos = (W * 0.6, H * 0.55)

    def now(self) -> float:
        return time.monotonic() - self.t0

    def _on_frame(self, params):
        self.frames.append((self.now(), base64.b64decode(params["data"])))
        asyncio.ensure_future(self.b.send("Page.screencastFrameAck", sessionId=params["sessionId"]))

    async def start(self):
        self.b.on("Page.screencastFrame", self._on_frame)
        await self.b.send("Page.startScreencast", format="jpeg", quality=88, maxWidth=W, maxHeight=H)
        self.cursor.append((self.now(), *self.pos))

    async def stop(self):
        await self.b.send("Page.stopScreencast")
        self.b.off("Page.screencastFrame", self._on_frame)

    def caption(self, text: str):
        self.captions.append((self.now(), text))

    def hide_cursor(self):
        self.cursor.append((self.now(), None, None))

    async def wait(self, seconds: float):
        await asyncio.sleep(seconds)

    async def move(self, x: float, y: float, duration: float = 0.55):
        x0, y0 = self.pos
        steps = max(6, int(duration * 24))
        for i in range(1, steps + 1):
            k = i / steps
            k = k * k * (3 - 2 * k)  # chuyển động mượt đầu và cuối
            px, py = x0 + (x - x0) * k, y0 + (y - y0) * k
            await self.b.mouse("mouseMoved", px, py)
            self.cursor.append((self.now(), px, py))
            await asyncio.sleep(duration / steps)
        self.pos = (x, y)

    async def click(self, selector: str, pause: float = 0.25):
        await self.b.eval(f"document.querySelector({json.dumps(selector)}).scrollIntoView({{block: 'nearest'}}); true")
        r = await self.b.rect(selector)
        x, y = r["x"] + r["width"] / 2, r["y"] + r["height"] / 2
        await self.move(x, y)
        await asyncio.sleep(0.12)
        self.clicks.append((self.now(), x, y))
        await self.b.mouse("mousePressed", x, y)
        await self.b.mouse("mouseReleased", x, y)
        await asyncio.sleep(pause)

    async def type(self, selector: str, text: str, delay: float = 0.07):
        await self.click(selector, pause=0.15)
        for char in text:
            await self.b.send("Input.insertText", text=char)
            await asyncio.sleep(delay)

    async def pick_file(self, selector: str, path: Path):
        """Chọn tệp cho ô <input type=file> như người dùng chọn ảnh (gán tệp bằng DataTransfer)."""
        r = await self.b.rect(selector)
        x, y = r["x"] + 60, r["y"] + r["height"] / 2
        await self.move(x, y)
        await asyncio.sleep(0.12)
        self.clicks.append((self.now(), x, y))
        data = base64.b64encode(path.read_bytes()).decode()
        await self.b.eval(
            "(() => { const bytes = Uint8Array.from(atob(%s), (c) => c.charCodeAt(0));"
            " const dt = new DataTransfer(); dt.items.add(new File([bytes], %s, {type: 'image/jpeg'}));"
            " const el = document.querySelector(%s); el.files = dt.files;"
            " el.dispatchEvent(new Event('change', {bubbles: true})); return 1; })()"
            % (json.dumps(data), json.dumps(path.name), json.dumps(selector)))
        await asyncio.sleep(0.5)

    async def scroll_to(self, selector: str, margin: float = 24, duration: float = 1.2) -> float:
        """Cuộn mượt cho phần tử nằm trọn trong khung nhìn; trả về quãng đã cuộn."""
        r = await self.b.rect(selector)
        dy = max(0.0, r["y"] + r["height"] + margin - H)
        if dy:
            await self.scroll(dy, duration)
        return dy

    async def scroll(self, dy: float, duration: float = 1.6):
        steps = int(duration * 30)
        for _ in range(steps):
            await self.b.eval(f"window.scrollBy(0, {dy / steps}); true")
            await asyncio.sleep(duration / steps)


async def goto_page(rec: Recorder, page: str, ready: str, settle: float = 1.2):
    """Bấm mục trên thanh bên như người dùng rồi chờ trang hiển thị xong."""
    await rec.click(f'#sidebar a[href="{page}"]')
    title = json.dumps(TITLES[page] + " |")
    await rec.b.wait_for(f"document.title.startsWith({title}) && !document.querySelector('#view > .empty')"
                         f" && ({ready})", timeout=20)
    await rec.wait(settle)


async def close_modal(rec: Recorder, modal: str):
    await rec.click(f"{modal} .modal-header .btn-close", pause=0.6)


async def scenario(b: Browser, rec: Recorder, gate: dict):
    dash_ready = ("document.querySelector('#mTotal')?.textContent !== '—'"
                  " && document.querySelector('#cameraFrame img')?.complete")
    crud_ready = "document.querySelectorAll('#crudRows tr').length > 0"

    await b.goto(f"{BASE}/login", settle=0.5)
    await rec.start()
    rec.caption("Đăng nhập bằng tài khoản quản trị")
    await rec.wait(1.2)
    await rec.type("#username", "admin")
    await rec.type("#password", admin_password(), delay=0.05)
    await rec.wait(0.4)
    await rec.click("#loginButton")
    await b.wait_for(f"location.pathname === '/' && ({dash_ready})", timeout=30)

    rec.caption("Tổng quan: tổng số ô, ô có xe, ô trống, tỷ lệ lấp đầy; tự làm mới mỗi 5 giây")
    await rec.wait(1.5)
    await rec.move(330, 290)
    await rec.wait(1.5)
    await rec.move(760, 290)
    await rec.wait(2.0)

    rec.caption("“Nhận diện ngay”: YOLOv8m phát hiện ô tô trên ảnh camera và cập nhật trạng thái 315 ô")
    await rec.click("#detectNow")
    await b.wait_for("!document.querySelector('#detectNow').disabled", timeout=60)
    await rec.wait(1.0)
    r = await b.rect("#cameraFrame")
    await rec.move(r["x"] + r["width"] * 0.55, r["y"] + r["height"] * 0.5)
    rec.caption("Ảnh kết quả: khung đỏ là ô có xe, khung xanh là ô trống, hộp vàng là ô tô phát hiện được")
    await rec.wait(4.0)

    rec.caption("Biểu đồ tình trạng sử dụng, diễn biến lấp đầy và sơ đồ 315 ô theo 12 hàng A–L")
    await rec.move(W * 0.5, H * 0.6)
    await rec.scroll(620)
    await rec.wait(3.5)
    await rec.scroll(-620, 1.0)

    if gate.get("in"):
        rec.caption("Cổng vào/ra: chọn ảnh xe ở cổng; hai mô hình YOLOv8n tìm biển số rồi đọc từng ký tự")
        await goto_page(rec, "#gate", "document.querySelector('#gateFile')")
        await rec.pick_file("#gateFile", DEMO_CONG / gate["in"])
        await rec.click("#gateUpload")
        await b.wait_for("document.querySelector('#gateResult .plate') && (!document.querySelector('#guideFrame')"
                         " || document.querySelector('#guideFrame img')?.complete)", timeout=60)
        rec.caption("Xe đã đăng ký: biển số khớp danh sách ô tô, hiện chủ xe và đối tượng")
        r = await b.rect("#gateResult .plate")
        await rec.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        await rec.wait(3.0)
        if await b.eval("!!document.querySelector('#guideFrame')"):
            rec.caption("Gợi ý ô trống gần cổng nhất theo đường đi (Dijkstra trên sơ đồ lối đi), giữ chỗ 10 phút cho xe này")
            dy = await rec.scroll_to("#guideFrame")
            r = await b.rect("#gateResult .guide-box .slot-badge")
            await rec.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
            await rec.wait(2.5)
            r = await b.rect("#guideFrame")
            await rec.move(r["x"] + r["width"] * 0.6, r["y"] + r["height"] * 0.5)
            await rec.wait(3.5)
            await rec.scroll(-dy, 0.8)

    if gate.get("out"):
        rec.caption("Xe ra: tìm lượt vào gần nhất của cùng biển số, tính phí theo đối tượng và thời gian gửi")
        if not gate.get("in"):
            await goto_page(rec, "#gate", "document.querySelector('#gateFile')")
        await rec.click('label[for="dirOut"]', pause=0.4)
        await rec.pick_file("#gateFile", DEMO_CONG / gate["out"])
        await rec.click("#gateUpload")
        await b.wait_for("document.querySelector('#gateResult .fee-box')", timeout=60)
        await rec.wait(0.8)
        dy = await rec.scroll_to("#gateResult .fee-box")
        r = await b.rect("#gateResult .fee-amount")
        await rec.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        await rec.wait(3.5)
        rec.caption("Nhân viên thu tiền rồi bấm “Đã thu”: phiếu ghi người thu, giờ thu; không thể thu hai lần")
        await rec.click("#gateResult button[data-pay]", pause=1.5)
        await rec.wait(2.0)
        await rec.scroll(-dy, 0.8)

        rec.caption("Thu phí: tiền đã thu hôm nay, phiếu chờ thu, doanh thu 7 ngày và bảng giá theo đối tượng")
        await goto_page(rec, "#fees", "document.querySelectorAll('#rateRows tr').length > 0", settle=1.5)
        r = await b.rect("#rateRows")
        await rec.move(r["x"] + r["width"] * 0.4, r["y"] + r["height"] * 0.4)
        await rec.wait(3.0)
        rec.caption("Xe đang trong bãi kèm phí tạm tính nếu ra lúc này; quản trị viên sửa bảng giá trên giao diện")
        await rec.scroll_to("#insideRows", duration=1.4)
        await rec.wait(3.0)

    if gate:
        rec.caption("Bảng chỉ dẫn đặt ở cổng: số chỗ trống theo làn, ô mời xe tiếp theo và đường đi trên ảnh camera")
        await goto_page(rec, "#guide", "document.querySelector('#boardFrame img')?.complete", settle=1.5)
        await rec.wait(3.0)
        rec.caption("“Gợi ý chỗ cho xe tiếp theo”: ô vừa gợi ý được giữ, xe sau được mời vào ô khác")
        await rec.click("#guideNext", pause=1.0)
        await b.wait_for("document.querySelector('#boardFrame img')?.complete", timeout=20)
        r = await b.rect(".board-next")
        await rec.move(r["x"] + r["width"] / 2, r["y"] + r["height"] / 2)
        await rec.wait(3.5)

    rec.caption("Lịch sử: mỗi lần một ô đổi trạng thái được ghi lại, có thể lọc theo mã ô")
    await goto_page(rec, "#history", "document.querySelectorAll('#eventTable tr').length > 1")
    slot = await b.eval("document.querySelector('#eventTable tr b')?.textContent || 'A01'")
    await rec.wait(1.0)
    await rec.type("#eventSearch", slot, delay=0.15)
    await rec.wait(2.5)

    rec.caption("Từng lần nhận diện: số xe, thời gian suy luận và ảnh kết quả")
    await rec.click('[data-bs-target="#tabRuns"]', pause=1.2)
    await b.eval("Promise.all([...document.querySelectorAll('#runTable img')].slice(0, 8)"
                 ".map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; })))")
    await rec.click("#runTable img.thumb", pause=1.5)
    await rec.wait(2.5)
    await close_modal(rec, "#imageModal")
    if gate:
        rec.caption("Lượt xe vào/ra: biển số, kết quả đối chiếu, ô gợi ý hoặc phí của từng lượt")
        await rec.click('[data-bs-target="#tabGate"]', pause=1.0)
        await b.wait_for("document.querySelectorAll('#gateHistory tr').length > 1", timeout=20)
        await rec.wait(3.0)

    rec.caption("Thống kê: tỷ lệ lấp đầy theo giờ, giờ cao điểm và độ chính xác của mô hình")
    await goto_page(rec, "#stats", "document.querySelector('#evalBox table')", settle=2.0)
    await rec.wait(1.5)
    await rec.scroll(560, 1.4)
    await rec.wait(2.5)
    await rec.scroll(-560, 0.8)

    rec.caption("Cảnh báo: gần đầy (≥ 85%), đầy và lỗi camera; tự đóng khi tình trạng trở lại bình thường")
    await goto_page(rec, "#alerts", "document.querySelector('#view table')")
    await rec.wait(3.5)

    rec.caption("Quản lý vị trí đỗ: tìm kiếm, sửa mã ô, vùng ô, trạng thái hoạt động")
    await goto_page(rec, "#slots", crud_ready, settle=0.8)
    await rec.type("#crudSearch", "C1", delay=0.15)
    await rec.wait(1.0)
    await rec.click("#crudRows [data-edit]", pause=1.0)
    await rec.wait(2.5)
    await close_modal(rec, "#formModal")

    rec.caption("Quản lý ô tô: thêm một xe mới")
    await goto_page(rec, "#vehicles", crud_ready, settle=0.8)
    await rec.click("#crudAdd", pause=0.8)
    await rec.type("#f_plate_number", "29A-999.99")
    await rec.type("#f_owner_name", "Xe thử nghiệm")
    await b.eval("document.querySelector('#f_owner_type').value = 'guest'; true")
    await rec.type("#f_brand", "Hyundai Accent")
    await rec.type("#f_color", "Bạc")
    await rec.type("#f_note", "Thêm trong video demo")
    await rec.wait(0.5)
    await rec.click('#formModal button[type="submit"]', pause=1.2)
    await b.wait_for("[...document.querySelectorAll('#crudRows td')].some(td => td.textContent.includes('29A-999.99'))")
    await rec.type("#crudSearch", "29A-999", delay=0.12)
    await rec.wait(2.0)

    rec.caption("Xoá xe vừa thêm (có hộp thoại xác nhận trước khi xoá)")
    await rec.click("#crudRows [data-delete]", pause=1.5)
    await rec.wait(1.5)

    rec.caption("Camera: nguồn ảnh, video, RTSP hoặc webcam; khu vực: ngưỡng cảnh báo")
    await goto_page(rec, "#cameras", crud_ready, settle=0.8)
    await rec.wait(2.5)
    await goto_page(rec, "#areas", crud_ready, settle=0.8)
    await rec.wait(2.5)

    rec.caption("Giao diện đáp ứng: dùng được trên điện thoại")
    rec.hide_cursor()
    await b.resize(390, 844, 2, mobile=True)
    await b.eval("location.hash = '#dashboard'; window.scrollTo(0, 0); true")
    await b.wait_for(dash_ready, timeout=20)
    await rec.wait(3.0)
    await b.eval("document.querySelector('#menuToggle').click(); true")
    await rec.wait(2.5)
    await b.eval("document.querySelector('#menuToggle').click(); true")
    await rec.wait(1.0)
    await rec.stop()


# ------------------------------------------------------------------ Dựng video

def font(size: int, bold: bool = False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def card(lines: list[tuple[str, int, bool, tuple]], logo: bool = True) -> np.ndarray:
    img = Image.new("RGB", (W, H), (19, 41, 75))
    d = ImageDraw.Draw(img)
    y = 230
    if logo and LOGO.is_file():
        mark = Image.open(LOGO).convert("RGBA")
        mark = mark.resize((int(mark.width * 110 / mark.height), 110))
        box = Image.new("RGBA", (mark.width + 28, mark.height + 20), (246, 247, 249, 255))
        box.alpha_composite(mark, (14, 10))
        img.paste(box, (120, y - 150), box)
        y += 20
    for text, size, bold, color in lines:
        d.text((120, y), text, font=font(size, bold), fill=color)
        y += int(size * 1.45)
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)


def caption_overlay(text: str) -> tuple[np.ndarray, np.ndarray, int]:
    """Ảnh chú thích (BGR) và mặt nạ alpha, đặt ở đáy khung hình."""
    f = font(26)
    pad = 18
    width = int(f.getlength(text)) + pad * 2 + 10
    img = Image.new("RGBA", (width, 58), (19, 41, 75, 230))
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 6, 58), fill=(243, 160, 111, 255))
    d.text((pad + 6, 11), text, font=f, fill=(246, 247, 249, 255))
    arr = np.array(img)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), arr[:, :, 3:4] / 255.0, width


def cursor_sprite() -> tuple[np.ndarray, np.ndarray]:
    img = Image.new("RGBA", (26, 36), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pts = [(1, 1), (1, 27), (8, 21), (13, 33), (18, 31), (13, 19), (22, 19)]
    d.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    d.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=2)
    arr = np.array(img)
    return cv2.cvtColor(arr[:, :, :3], cv2.COLOR_RGB2BGR), arr[:, :, 3:4] / 255.0


def blend(frame, img, alpha, x, y, fade=1.0):
    h, w = img.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, frame.shape[1]), min(y + h, frame.shape[0])
    if x1 <= x0 or y1 <= y0:
        return
    sub = frame[y0:y1, x0:x1].astype(np.float32)
    a = alpha[y0 - y:y1 - y, x0 - x:x1 - x] * fade
    frame[y0:y1, x0:x1] = (sub * (1 - a) + img[y0 - y:y1 - y, x0 - x:x1 - x] * a).astype(np.uint8)


def fit(frame: np.ndarray) -> np.ndarray:
    """Đặt khung hình nhỏ hơn (giao diện điện thoại) vào giữa nền tối."""
    h, w = frame.shape[:2]
    if (w, h) == (W, H):
        return frame
    k = min(W / w, (H - 20) / h)
    frame = cv2.resize(frame, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA)
    canvas = np.full((H, W, 3), (60, 48, 40), np.uint8)
    y, x = (H - frame.shape[0]) // 2, (W - frame.shape[1]) // 2
    canvas[y:y + frame.shape[0], x:x + frame.shape[1]] = frame
    return canvas


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def render(rec: Recorder, raw_path: Path, srt_path: Path):
    intro = card([("TLU Smart Parking", 72, True, (246, 247, 249)),
                  ("Video demo: giám sát bãi đỗ ô tô bằng camera và YOLOv8m", 34, False, (201, 214, 234)),
                  ("nhận dạng biển số, thu phí và điều hướng tới chỗ trống", 34, False, (201, 214, 234)),
                  ("", 20, False, (0, 0, 0)),
                  ("Sinh viên: Nguyễn Văn Hoàng · 2251162015 · 64HTTT2", 28, False, (201, 214, 234)),
                  ("Giảng viên hướng dẫn: ThS. Nguyễn Văn Nam", 28, False, (201, 214, 234))])
    outro = card([("Cảm ơn thầy cô đã theo dõi", 64, True, (246, 247, 249)),
                  ("Mã nguồn, báo cáo và hướng dẫn chạy: thư mục đồ án, README_Demo_TLU_Smart_Parking.md",
                   28, False, (201, 214, 234))])
    INTRO, OUTRO = 4.0, 3.0

    times = [t for t, _ in rec.frames]
    start = times[0]
    end = max(times[-1], rec.captions[-1][0]) + 0.5
    cur_img, cur_a = cursor_sprite()
    captions = [(t, caption_overlay(text), text) for t, text in rec.captions]
    cap_times = [t for t, *_ in captions]
    cursor_times = [t for t, *_ in rec.cursor]

    writer = cv2.VideoWriter(str(raw_path), cv2.CAP_MSMF, cv2.VideoWriter_fourcc(*"avc1"), FPS, (W, H))
    if not writer.isOpened():
        raise RuntimeError("Không mở được bộ ghi H.264 (Media Foundation).")
    for i in range(int(INTRO * FPS)):
        k = min(1.0, i / (0.6 * FPS))
        writer.write((intro * k).astype(np.uint8))

    cache_idx, cache = -1, None
    t = start
    while t < end:
        idx = max(0, bisect.bisect_right(times, t) - 1)
        if idx != cache_idx:
            data = np.frombuffer(rec.frames[idx][1], np.uint8)
            cache, cache_idx = fit(cv2.imdecode(data, cv2.IMREAD_COLOR)), idx
        frame = cache.copy()
        rt = t
        # con trỏ và vòng sáng khi bấm
        ci = bisect.bisect_right(cursor_times, rt) - 1
        if ci >= 0 and rec.cursor[ci][1] is not None:
            _, cx, cy = rec.cursor[ci]
            for ct, kx, ky in rec.clicks:
                age = rt - ct
                if 0 <= age < 0.6:
                    overlay = frame.copy()
                    cv2.circle(overlay, (int(kx), int(ky)), int(14 + 40 * age), (27, 80, 196), -1, cv2.LINE_AA)
                    frame = cv2.addWeighted(overlay, 0.35 * (1 - age / 0.6), frame, 1 - 0.35 * (1 - age / 0.6), 0)
            blend(frame, cur_img, cur_a, int(cx) - 1, int(cy) - 1)
        # chú thích
        ki = bisect.bisect_right(cap_times, rt) - 1
        if ki >= 0:
            ct, (img, alpha, width), _ = captions[ki]
            fade = min(1.0, (rt - ct) / 0.3)
            blend(frame, img, alpha, (W - width) // 2, H - 92, fade)
        writer.write(frame)
        t += 1 / FPS

    for i in range(int(OUTRO * FPS)):
        writer.write(outro)
    writer.release()

    # phụ đề .srt (đã cộng phần mở đầu)
    lines = []
    for n, (ct, _, text) in enumerate(captions, 1):
        t1 = cap_times[n] if n < len(captions) else end
        a, z = ct - start + INTRO, t1 - start + INTRO
        lines += [str(n), f"{srt_time(a)} --> {srt_time(z)}", text, ""]
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return INTRO + (end - start) + OUTRO


async def let_out(b: Browser, name: str) -> dict:
    """Cho xe trong ảnh data/demo_cong/<name> ra cổng (như bấm "Xe ra" trên trang Cổng vào/ra)."""
    data = base64.b64encode((DEMO_CONG / name).read_bytes()).decode()
    return await b.eval(f"""(async () => {{
        const blob = await (await fetch("data:image/jpeg;base64,{data}")).blob();
        const form = new FormData();
        form.append("direction", "out");
        form.append("file", blob, {json.dumps(name)});
        return (await fetch("/api/gate/recognize", {{method: "POST", body: form}})).json();
    }})()""")


async def choose_gate_images(b: Browser) -> dict:
    """Chọn ảnh xe vào (xe đã đăng ký, đang ngoài bãi) và ảnh xe ra (xe trong bãi có phí > 0)."""
    if not (await api(b, "/api/gate/summary")).get("model_ready"):
        print("Bỏ qua cảnh cổng vào/ra: chưa có mô hình biển số")
        return {}
    lines = (DEMO_CONG / "dap_an.csv").read_text(encoding="utf-8").splitlines()[1:]
    answers = [tuple(line.split(",")) for line in lines if line.strip()]
    inside = (await api(b, "/api/fees/summary"))["inside"]
    inside_plates = {x["plate_number"] for x in inside}
    registered = {v["plate_number"] for v in await api(b, "/api/vehicles")}
    chosen = {}
    for name, plate in answers:
        if plate in registered and plate not in inside_plates and (DEMO_CONG / name).is_file():
            chosen["in"] = name
            break
    if "in" not in chosen:
        # Mọi xe đăng ký đều đang trong bãi: cho xe miễn phí vào lâu nhất ra trước khi quay, để nó vào lại trong video.
        by_plate = {plate: name for name, plate in answers if plate in registered and (DEMO_CONG / name).is_file()}
        free = sorted((x for x in inside if not x.get("quote") and x["plate_number"] in by_plate), key=lambda x: x["since"])
        if free:
            chosen["in"] = by_plate[free[0]["plate_number"]]
            await let_out(b, chosen["in"])
            print(f"Cho xe {free[0]['plate_number']} ra trước khi quay để có cảnh xe vào")
    for car in sorted((x for x in inside if x.get("quote")), key=lambda x: (x.get("category") == "stranger", x["since"])):
        events = await api(b, "/api/gate/events?direction=in&q=" + car["plate_number"])
        if events and events[0]["plate_number"] == car["plate_number"] and (DEMO_CONG / events[0]["source_name"]).is_file():
            chosen["out"] = events[0]["source_name"]
            print(f"Xe ra: {car['plate_number']} ({car.get('category')}), phí tạm tính {car['quote']}")
            break
    print("Ảnh cổng:", chosen)
    return chosen


async def prepare() -> dict:
    """Phiên riêng (hồ sơ trình duyệt riêng): nhận diện tới khi ảnh hiện tại là ANH_BAT_DAU, chọn ảnh cổng."""
    async with Browser(1024, 700, 1.0) as b:
        await login(b, "admin", admin_password())
        camera = (await api(b, "/api/cameras"))[0]
        for _ in range(40):
            run = await api(b, f"/api/cameras/{camera['id']}/detect", "POST")
            if run.get("source_name") == ANH_BAT_DAU:
                print(f"Ảnh hiện tại: {ANH_BAT_DAU}, {run['occupied_count']} ô có xe")
                break
        else:
            print("Không gặp", ANH_BAT_DAU, "- quay với ảnh hiện có")
        return await choose_gate_images(b)


async def record() -> Recorder:
    gate = await prepare()
    async with Browser(W, H, 1.0) as b:
        # Hộp thoại xác nhận xoá: đồng ý như người dùng bấm OK.
        b.on("Page.javascriptDialogOpening",
             lambda p: asyncio.ensure_future(b.send("Page.handleJavaScriptDialog", accept=True)))
        rec = Recorder(b)
        await scenario(b, rec, gate)
    rec.b = None
    return rec


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # OpenCV (Media Foundation) không ghi được vào đường dẫn có ký tự tiếng Việt: dùng thư mục tạm.
    tmp = Path(tempfile.gettempdir())
    saved = tmp / "tlu_demo_ban_thu.pkl"
    if "--dung-lai" in sys.argv:
        rec = pickle.loads(saved.read_bytes())
    else:
        rec = asyncio.run(record())
        saved.write_bytes(pickle.dumps(rec))
    print(f"Bản thu: {len(rec.frames)} khung hình, {len(rec.captions)} cảnh")
    raw = tmp / "tlu_demo_tam.mp4"
    final = OUT_DIR / "Demo_TLU_Smart_Parking.mp4"
    duration = render(rec, raw, OUT_DIR / "phu_de.srt")
    print(f"Thời lượng: {duration:.0f} giây")
    result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                             str(Path(__file__).with_name("nen_video.ps1")), "-In", str(raw), "-Out", str(final),
                             "-Kbps", "2500"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(result.stdout.strip() or result.stderr.strip())
    if result.returncode == 0 and final.is_file():
        raw.unlink()
        print(final.relative_to(ROOT))
    else:
        print("Nén thất bại, bản chưa nén ở:", raw)


if __name__ == "__main__":
    main()
