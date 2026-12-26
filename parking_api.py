"""FastAPI demo API for TLU Smart Parking (sample data only)."""
from datetime import datetime
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
WEB_DIR = BASE_DIR / "web"
app = FastAPI(title="TLU Smart Parking API", version="0.1.0")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(WEB_DIR / "dashboard_v2.html")


@app.get("/api/test-image", include_in_schema=False)
def get_test_image():
    image_path = BASE_DIR / "oto.jpg"
    if image_path.is_file():
        return FileResponse(image_path, media_type="image/jpeg")
    return {"detail": "oto.jpg not found"}

@app.get("/api/dashboard")
def get_dashboard():
    total_slots, occupied_slots = 20, 8
    return {
        "total_slots": total_slots,
        "occupied_slots": occupied_slots,
        "available_slots": total_slots - occupied_slots,
        "occupancy_percent": round(occupied_slots / total_slots * 100),
        "camera_status": "demo",
        "data_mode": "sample",
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "slots": [{"id": f"A{i:02d}", "occupied": i <= occupied_slots} for i in range(1, total_slots + 1)],
        "recent_events": [
            {"time": "09:42:18", "slot": "A08", "event": "Phát hiện ô tô", "status": "Đã ghi nhận"},
            {"time": "09:38:51", "slot": "A03", "event": "Ô đỗ chuyển sang trống", "status": "Đã cập nhật"},
            {"time": "09:31:06", "slot": "A12", "event": "Phát hiện ô tô", "status": "Đã ghi nhận"},
        ],
    }
