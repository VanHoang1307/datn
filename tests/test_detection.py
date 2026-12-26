"""Kiểm thử luồng nhận diện end-to-end: ảnh -> YOLOv8m -> trạng thái ô -> lịch sử, thống kê, cảnh báo.

Các test này nạp mô hình YOLOv8m thật nên chạy chậm hơn (vài giây mỗi ảnh trên CPU).
"""
import types
from datetime import datetime

from sqlalchemy import select

from app import main, services
from app.database import SessionLocal
from app.models import Alert, ParkingArea, ParkingSlot

from .conftest import EMPTY_IMAGE, FULL_IMAGE, SMALL_IMAGE

CAMERA_ID = 1  # CAM-TEST, tạo trong conftest


def upload(client, path, camera_id=CAMERA_ID):
    with open(path, "rb") as f:
        return client.post(f"/api/cameras/{camera_id}/detect", files={"file": (path.name, f, "image/jpeg")})


def test_full_then_empty_lot_updates_slots_events_and_alerts(admin):
    full = upload(admin, FULL_IMAGE)
    assert full.status_code == 200, full.text
    run = full.json()
    assert 280 <= run["car_count"] <= 320          # nhãn gốc: 291 xe
    assert run["occupied_count"] + run["free_count"] == 315

    dash = admin.get("/api/dashboard").json()
    assert dash["occupied_slots"] == run["occupied_count"]   # Dashboard khớp với lần nhận diện
    assert dash["occupancy_percent"] >= 80
    assert any(a["level"] in ("near_full", "full") for a in dash["alerts"])
    assert admin.get(f"/media/{run['result_image']}").status_code == 200
    assert admin.get("/api/events").json() == []    # lần đầu chỉ khởi tạo trạng thái

    empty = upload(admin, EMPTY_IMAGE).json()
    assert empty["car_count"] <= 3 and empty["occupied_count"] <= 3
    events = admin.get("/api/events?limit=500").json()
    freed = [e for e in events if e["event_type"] == "freed"]
    assert len(freed) == run["occupied_count"] - empty["occupied_count"] + sum(e["event_type"] == "occupied" for e in events)
    dash = admin.get("/api/dashboard").json()
    assert dash["alerts"] == []                     # bãi trống -> cảnh báo tự đóng

    stats = admin.get("/api/stats/occupancy?area_id=1&hours=1").json()
    assert stats and stats[-1]["runs"] >= 2
    assert len(admin.get("/api/runs?area_id=1").json()) >= 2


def test_invalid_or_oversized_upload_is_rejected_without_camera_error(admin, monkeypatch):
    response = admin.post(f"/api/cameras/{CAMERA_ID}/detect", files={"file": ("x.jpg", b"khong phai anh", "image/jpeg")})
    assert response.status_code == 422
    monkeypatch.setattr(main, "MAX_UPLOAD_MB", 0.001)
    with open(SMALL_IMAGE, "rb") as f:
        response = admin.post(f"/api/cameras/{CAMERA_ID}/detect", files={"file": ("big.jpg", f, "image/jpeg")})
    assert response.status_code == 413
    assert admin.get(f"/api/cameras/{CAMERA_ID}").json()["status"] == "active"


def test_camera_error_alert_recovery_and_media_pruning(admin):
    camera = admin.post("/api/cameras", json={"area_id": 1, "name": "CAM-LOI", "source_type": "image",
                                             "source_url": "khong/ton/tai.jpg"}).json()
    assert admin.post(f"/api/cameras/{camera['id']}/detect").status_code == 422
    assert admin.get(f"/api/cameras/{camera['id']}").json()["status"] == "error"
    assert any("CAM-LOI" in a["message"] for a in admin.get("/api/alerts").json())

    fixed = {**{k: camera[k] for k in ("area_id", "name", "source_type", "status")}, "source_url": str(SMALL_IMAGE)}
    assert admin.put(f"/api/cameras/{camera['id']}", json=fixed).status_code == 200
    runs = [admin.post(f"/api/cameras/{camera['id']}/detect") for _ in range(4)]
    assert all(r.status_code == 200 for r in runs)
    assert admin.get(f"/api/cameras/{camera['id']}").json()["status"] == "active"
    assert not any("CAM-LOI" in a["message"] for a in admin.get("/api/alerts").json())  # đã tự đóng

    # TLU_MEDIA_KEEP=3 trong conftest: chỉ giữ 3 ảnh mới nhất.
    kept = [r["result_image"] for r in admin.get(f"/api/runs?camera_id={camera['id']}").json()]
    assert kept[:3] == [r.json()["result_image"] for r in runs[::-1][:3]]
    assert kept[3:] == [None]
    assert admin.get(f"/media/{runs[0].json()['result_image']}").status_code == 404


def test_near_full_alert_has_hysteresis():
    """Gần đầy ở ngưỡng 85%: giảm xuống 82% vẫn giữ cảnh báo, xuống dưới 80% mới đóng."""
    with SessionLocal() as db:
        area = ParkingArea(code="HYST", name="Khu trễ", near_full_percent=85)
        db.add(area)
        db.flush()
        slots = [ParkingSlot(area_id=area.id, code=f"H{i:03d}", polygon=[[0, 0], [1, 0], [1, 1]],
                             current_status="free") for i in range(100)]
        db.add_all(slots)

        def set_occupied(n):
            for i, slot in enumerate(slots):
                slot.current_status = "occupied" if i < n else "free"
            db.flush()
            services.update_alerts(db, area)
            db.flush()
            return db.scalars(select(Alert).where(Alert.area_id == area.id, Alert.resolved_at.is_(None))).all()

        assert [a.level for a in set_occupied(86)] == ["near_full"]
        assert [a.level for a in set_occupied(82)] == ["near_full"]   # trong vùng trễ
        assert set_occupied(79) == []
        assert set_occupied(84) == []                                 # chưa vượt ngưỡng lại
        assert [a.level for a in set_occupied(100)] == ["full"]
        db.rollback()


def test_slot_change_needs_confirmation_frames(monkeypatch):
    monkeypatch.setattr(services, "SLOT_CONFIRM_FRAMES", 2)
    slot = types.SimpleNamespace(id=-1, current_status="free", status_updated_at=datetime.now())
    assert services._confirmed(slot, "free")              # không đổi trạng thái
    assert not services._confirmed(slot, "occupied")      # khung 1: chờ xác nhận
    assert services._confirmed(slot, "free")              # nhiễu: quay lại trạng thái cũ -> huỷ chờ
    assert not services._confirmed(slot, "occupied")      # đếm lại từ đầu
    assert services._confirmed(slot, "occupied")          # 2 khung liên tiếp -> chấp nhận
