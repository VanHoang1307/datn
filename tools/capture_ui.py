"""Chụp ảnh giao diện web cho báo cáo và slide.

Yêu cầu server đang chạy (mặc định http://127.0.0.1:8000). Đăng nhập bằng tài khoản
admin: mật khẩu lấy từ biến TLU_ADMIN_PASSWORD hoặc dòng "Mật khẩu:" trong
data/admin_password.txt. Nếu bảng ô tô đang trống, script thêm 4 xe mẫu (ghi chú
"Dữ liệu mẫu") để trang Ô tô có nội dung. Nếu đã có mô hình biển số, script cho một số ảnh trong
data/demo_cong qua cổng (vào/ra) để chụp trang Cổng vào/ra (xe vào kèm ô gợi ý, xe ra kèm phiếu thu),
trang Thu phí và Bảng chỉ dẫn. Ảnh xe ra lấy một xe đang trong bãi có phí tạm tính > 0 (đã vào từ trước),
nên số tiền trên ảnh là phí thật theo thời gian xe đã gửi.

Chạy:  python tools/capture_ui.py            -> ảnh PNG trong docs/hinh/giao_dien/
"""

import asyncio
import base64
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cdp_browser import Browser  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "hinh" / "giao_dien"
BASE = os.environ.get("TLU_BASE_URL", "http://127.0.0.1:8000")

SAMPLE_VEHICLES = [
    {"plate_number": "29A-123.45", "owner_name": "Nguyễn Văn An", "owner_type": "lecturer",
     "brand": "Toyota Vios", "color": "Trắng", "note": "Dữ liệu mẫu"},
    {"plate_number": "30G-456.78", "owner_name": "Trần Thị Bình", "owner_type": "staff",
     "brand": "Honda City", "color": "Đỏ", "note": "Dữ liệu mẫu"},
    {"plate_number": "29H-246.80", "owner_name": "Lê Minh Châu", "owner_type": "student",
     "brand": "Kia Morning", "color": "Xám", "note": "Dữ liệu mẫu"},
    {"plate_number": "30E-135.79", "owner_name": "Phạm Quốc Dũng", "owner_type": "guest",
     "brand": "Mazda 3", "color": "Xanh", "note": "Dữ liệu mẫu"},
]


def admin_password() -> str:
    if os.environ.get("TLU_ADMIN_PASSWORD"):
        return os.environ["TLU_ADMIN_PASSWORD"]
    for line in (ROOT / "data" / "admin_password.txt").read_text(encoding="utf-8").splitlines():
        if line.lower().startswith("mật khẩu:"):
            return line.split(":", 1)[1].strip()
    raise SystemExit("Không tìm thấy mật khẩu admin: đặt biến TLU_ADMIN_PASSWORD.")


async def login(b: Browser, username: str, password: str):
    await b.goto(f"{BASE}/login")
    await b.eval(f"document.querySelector('#username').value = {json.dumps(username)};"
                 f"document.querySelector('#password').value = {json.dumps(password)};"
                 "document.querySelector('#loginButton').click(); true")
    await b.wait_for("location.pathname === '/' && document.querySelector('#view')")


async def api(b: Browser, path: str, method: str = "GET", body=None):
    opts = {"method": method, "headers": {"Content-Type": "application/json"}}
    if body is not None:
        opts["body"] = json.dumps(body)
    return await b.eval(f"fetch({json.dumps(path)}, {json.dumps(opts)}).then(r => r.json())")


async def prepare_data(b: Browser) -> dict:
    """Thêm xe mẫu nếu trống; nhận diện tới khi gặp khung hình bãi gần đầy để có cảnh báo."""
    if not await api(b, "/api/vehicles"):
        for v in SAMPLE_VEHICLES:
            await api(b, "/api/vehicles", "POST", v)
        print("Đã thêm 4 xe mẫu")
    cameras = await api(b, "/api/cameras")
    camera = cameras[0]
    for _ in range(30):
        run = await api(b, f"/api/cameras/{camera['id']}/detect", "POST")
        total = run["occupied_count"] + run["free_count"]
        # bỏ qua lần nạp mô hình đầu tiên để thời gian suy luận hiển thị là thời gian thường
        if total and run["occupied_count"] / total >= 0.9 and run["inference_ms"] < 2000:
            print(f"Khung hình #{run['id']}: {run['occupied_count']}/{total} ô có xe")
            return run
    return run


# Lượt qua cổng dùng để chụp ảnh: (ảnh mẫu, hướng). Ảnh 141 là xe lạ; xe 20 vào rồi ra.
GATE_SEQUENCE = [("CarLongPlate20.jpg", "in"), ("CarLongPlate223.jpg", "in"), ("CarLongPlate455.jpg", "in"),
                 ("CarLongPlate20.jpg", "out"), ("CarLongPlate141.jpg", "in"), ("CarLongPlate552.jpg", "in")]


async def gate_upload(b: Browser, path: Path, direction: str) -> dict:
    """Gửi một ảnh cổng lên API như khi nhân viên tải ảnh trên giao diện."""
    data = base64.b64encode(path.read_bytes()).decode()
    return await b.eval(
        "(async () => { const bytes = Uint8Array.from(atob(%s), (c) => c.charCodeAt(0));"
        " const f = new FormData(); f.append('direction', %s);"
        " f.append('file', new Blob([bytes], {type: 'image/jpeg'}), %s);"
        " const r = await fetch('/api/gate/recognize', {method: 'POST', body: f}); return r.json(); })()"
        % (json.dumps(data), json.dumps(direction), json.dumps(path.name)))


async def prepare_gate(b: Browser) -> dict:
    """Cho các ảnh mẫu qua cổng; trả về lượt cuối của mỗi kết quả (registered, stranger...)."""
    if not (await api(b, "/api/gate/summary")).get("model_ready"):
        print("Bỏ qua trang Cổng vào/ra: chưa có mô hình biển số")
        return {}
    found = {}
    for name, direction in GATE_SEQUENCE:
        event = await gate_upload(b, ROOT / "data" / "demo_cong" / name, direction)
        found[event["status"]] = event
        if direction == "in" and event["status"] == "registered" and event.get("guide"):
            found["entry"] = event                  # xe đã đăng ký vào, có ô gợi ý
        print(f"Cổng: {name} {direction} -> {event.get('plate_number')} ({event['status']})")
    exit_event = await exit_with_fee(b)
    if exit_event:
        found["exit"] = exit_event
    return found


async def exit_with_fee(b: Browser) -> dict | None:
    """Cho một xe đang trong bãi (phải trả phí, đã gửi lâu nhất) ra cổng để có phiếu thu thật."""
    inside = (await api(b, "/api/fees/summary"))["inside"]
    for car in sorted((x for x in inside if x.get("quote")), key=lambda x: x["since"]):
        events = await api(b, "/api/gate/events?direction=in&q=" + car["plate_number"])
        image = ROOT / "data" / "demo_cong" / (events[0]["source_name"] if events else "")
        if not events or not image.is_file() or events[0]["plate_number"] != car["plate_number"]:
            continue
        event = await gate_upload(b, image, "out")
        if event.get("fee") and event["fee"]["amount"] > 0:
            print(f"Cổng: {image.name} out -> {event['plate_number']} phí {event['fee']['amount']}")
            return event
    print("Không có xe nào trong bãi phải trả phí: bỏ qua ảnh xe ra kèm phiếu thu")
    return None


TITLES = {"#dashboard": "Tổng quan", "#gate": "Cổng vào/ra", "#fees": "Thu phí", "#guide": "Bảng chỉ dẫn", "#history": "Lịch sử", "#stats": "Thống kê", "#alerts": "Cảnh báo",
          "#areas": "Khu vực bãi đỗ", "#slots": "Vị trí đỗ", "#cameras": "Camera", "#vehicles": "Ô tô",
          "#users": "Tài khoản"}


async def show(b: Browser, page: str, ready: str, settle: float = 1.6):
    """Chuyển trang SPA và chờ trang mới (theo tiêu đề) hiển thị xong nội dung."""
    await b.eval(f"location.hash = {json.dumps(page)}; window.scrollTo(0, 0); true")
    title = json.dumps(TITLES[page] + " |")
    await b.wait_for(f"document.title.startsWith({title}) && !document.querySelector('#view > .empty')"
                     f" && ({ready})")
    await asyncio.sleep(settle)  # chờ hiệu ứng biểu đồ, ảnh


async def shot(b: Browser, name: str, **kw):
    path = await b.screenshot(OUT / f"{name}.png", **kw)
    print("  ", path.relative_to(ROOT))


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    async with Browser(1440, 900, scale=1.5) as b:
        await b.goto(f"{BASE}/login")
        await shot(b, "dang_nhap")
        await login(b, "admin", admin_password())
        run = await prepare_data(b)
        gate_events = await prepare_gate(b)
        # Tắt hiệu ứng của Chart.js để ảnh chụp luôn có biểu đồ vẽ xong
        await b.eval("Chart.defaults.animation = false; Chart.defaults.animations = {}; true")

        dash_ready = ("document.querySelector('#mTotal')?.textContent !== '—'"
                      " && document.querySelector('#cameraFrame img')?.complete")
        await show(b, "#dashboard", dash_ready, settle=2.5)
        await shot(b, "dashboard")
        await shot(b, "dashboard_toan_trang", full_page=True)
        await b.eval("document.querySelector('#slotMap').closest('.card').id = 'capSlots';"
                     "document.querySelector('#usageChart').closest('.row > div').id = 'capCharts'; true")
        await shot(b, "dashboard_so_do_o", selector="#capSlots")
        await shot(b, "dashboard_bieu_do", selector="#capCharts", padding=6)

        if gate_events:
            await b.eval("document.querySelector('#gateMini').closest('.card').id = 'capGate'; true")
            await shot(b, "dashboard_cong", selector="#capGate", padding=6)
            await show(b, "#gate", "document.querySelectorAll('#gateRows tr').length > 0")
            await b.resize(1440, 1000, 1.5)          # cao hơn một chút để thấy hết ảnh đường đi trong kết quả
            for status, name in [("entry", "cong_vao_ra"), ("stranger", "cong_xe_la"), ("exit", "cong_xe_ra")]:
                event = gate_events.get(status) or (gate_events.get("registered") if status == "entry" else None)
                if event:
                    radio = "#dirOut" if event["direction"] == "out" else "#dirIn"   # nút chiều xe khớp kết quả
                    await b.eval(f"document.querySelector('{radio}').checked = true;"
                                 f" showGateResult({json.dumps(event)});"
                                 " Promise.all([...document.querySelectorAll('#gateFrame img, #guideFrame img')].map((i) =>"
                                 " i.complete ? 1 : new Promise((r) => { i.onload = i.onerror = r; })))")
                    # Ảnh đường đi được nạp sau (gọi API bảng chỉ dẫn): chờ ảnh đó tải xong
                    await b.wait_for("!document.querySelector('#guideFrame')"
                                     " || document.querySelector('#guideFrame img')?.complete")
                    await asyncio.sleep(0.8)
                    await shot(b, name)
            await b.resize(1440, 900, 1.5)

        if gate_events.get("exit"):
            # Thu tiền phiếu vừa lập để trang Thu phí có cả phiếu đã thu, chờ thu và cột doanh thu
            await api(b, f"/api/fees/{gate_events['exit']['fee']['id']}/pay", "POST")
        await show(b, "#fees", "document.querySelectorAll('#rateRows tr').length > 0", settle=1.5)
        await shot(b, "thu_phi", full_page=True)
        # Vòng giám sát có thể đã đổi trạng thái bãi: gợi ý mới theo trạng thái hiện tại cho bảng chỉ dẫn
        await api(b, "/api/guide/suggest", "POST")
        await show(b, "#guide", "document.querySelector('#boardFrame img')?.complete", settle=1.5)
        await shot(b, "bang_chi_dan", full_page=True)

        await show(b, "#history", "document.querySelectorAll('#eventTable tr').length > 1")
        await shot(b, "lich_su_su_kien")
        await b.eval("document.querySelector('[data-bs-target=\"#tabRuns\"]').click(); true")
        await asyncio.sleep(1.2)
        await b.eval("Promise.all([...document.querySelectorAll('#runTable img')].slice(0, 12)"
                     ".map(i => i.complete ? 1 : new Promise(r => { i.onload = i.onerror = r; })))")
        await shot(b, "lich_su_lan_nhan_dien")
        await b.click("#runTable img.thumb")
        await asyncio.sleep(1.5)
        await shot(b, "xem_anh_ket_qua")
        await b.eval("bootstrap.Modal.getInstance(document.querySelector('#imageModal'))?.hide(); true")
        await asyncio.sleep(0.6)
        if gate_events:
            await b.eval("document.querySelector('[data-bs-target=\"#tabGate\"]').click(); true")
            await b.wait_for("document.querySelectorAll('#gateHistory tr').length > 1")
            await asyncio.sleep(1.2)
            await shot(b, "lich_su_cong")

        await show(b, "#stats", "document.querySelector('#evalBox table')", settle=2.2)
        await shot(b, "thong_ke", full_page=True)
        await show(b, "#alerts", "document.querySelector('#view table')")
        await shot(b, "canh_bao")

        crud_ready = "document.querySelectorAll('#crudRows tr').length > 0"
        for page, name in [("#areas", "quan_ly_khu_vuc"), ("#slots", "quan_ly_vi_tri"),
                           ("#cameras", "quan_ly_camera"), ("#vehicles", "quan_ly_o_to"),
                           ("#users", "quan_ly_tai_khoan")]:
            await show(b, page, crud_ready, settle=1.0)
            await shot(b, name)

        await show(b, "#slots", crud_ready, settle=0.8)
        await b.click("#crudRows [data-edit]")
        await asyncio.sleep(1.0)
        await shot(b, "form_sua_vi_tri")
        await b.eval("bootstrap.Modal.getInstance(document.querySelector('#formModal'))?.hide(); true")
        await asyncio.sleep(0.6)
        await show(b, "#vehicles", crud_ready, settle=0.8)
        await b.click("#crudAdd")
        await asyncio.sleep(1.0)
        await shot(b, "form_them_o_to")
        await b.eval("bootstrap.Modal.getInstance(document.querySelector('#formModal'))?.hide(); true")
        await asyncio.sleep(0.6)

        await b.resize(390, 844, 3, mobile=True)
        await show(b, "#dashboard", dash_ready, settle=2.0)
        await shot(b, "dien_thoai_dashboard")
        await b.click("#menuToggle")
        await asyncio.sleep(0.8)
        await shot(b, "dien_thoai_menu")

    if run.get("result_image"):
        src = ROOT / "media" / run["result_image"]
        if src.is_file():
            shutil.copyfile(src, OUT.parent / "ket_qua_nhan_dien.jpg")
            print("   docs/hinh/ket_qua_nhan_dien.jpg")


if __name__ == "__main__":
    asyncio.run(main())
