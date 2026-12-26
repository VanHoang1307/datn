"""Kiểm thử camera cổng vào/ra: đối chiếu biển số, xe lạ, xe đang trong bãi, phân quyền, lỗi đầu vào.

Phần đọc biển số được thay bằng kết quả giả (monkeypatch) để kiểm thử logic nghiệp vụ độc lập với
mô hình; test cuối dùng mô hình thật nếu đã huấn luyện.
"""
import shutil

import pytest

from app import gate, plate_reader
from app.plate_reader import PlateRead
from app.plate_text import is_valid

from .conftest import PROJECT, SMALL_IMAGE


@pytest.fixture
def fake_reader(monkeypatch):
    result = {"reads": []}
    monkeypatch.setattr(plate_reader, "available", lambda: True)
    monkeypatch.setattr(plate_reader, "read_plates", lambda image, max_plates=3: (result["reads"], 12.0))
    return result


def recognize(client, direction="in", path=SMALL_IMAGE):
    with open(path, "rb") as f:
        return client.post("/api/gate/recognize", data={"direction": direction},
                           files={"file": (path.name, f, "image/jpeg")})


def plate(text, conf=0.9):
    return PlateRead((10, 10, 90, 40), conf, text, conf)


def test_registered_stranger_unreadable_and_vehicles_inside(admin, staff, fake_reader):
    before = admin.get("/api/gate/summary").json()["today"]
    vehicle = admin.post("/api/vehicles", json={"plate_number": "51G-290.34", "owner_name": "Nguyễn Văn Test",
                                                "owner_type": "lecturer"}).json()

    fake_reader["reads"] = [plate("51G-290.34")]
    entry = recognize(staff, "in")                     # nhân viên bãi xe được dùng chức năng cổng
    assert entry.status_code == 200, entry.text
    entry = entry.json()
    assert entry["status"] == "registered" and entry["vehicle"]["owner_name"] == "Nguyễn Văn Test"
    assert admin.get(f"/media/{entry['result_image']}").status_code == 200

    fake_reader["reads"] = [plate("51G-290.84", 0.7)]  # đọc nhầm 1 ký tự: vẫn nhận ra xe đã đăng ký
    leave = recognize(admin, "out").json()
    assert leave["status"] == "registered" and "gần đúng" in leave["note"]

    fake_reader["reads"] = [plate("ABC12", 0.6), plate("30A-999.99", 0.8)]  # ưu tiên chuỗi đúng định dạng
    stranger = recognize(admin, "in").json()
    assert stranger["status"] == "stranger" and stranger["vehicle"] is None
    assert stranger["plate_number"] == "30A-999.99" and len(stranger["plates"]) == 2

    fake_reader["reads"] = []
    unreadable = recognize(admin, "in").json()
    assert unreadable["status"] == "unreadable" and unreadable["plate_number"] is None

    summary = admin.get("/api/gate/summary").json()
    assert summary["today"]["in"] == before["in"] + 3 and summary["today"]["out"] == before["out"] + 1
    assert summary["today"]["stranger"] == before["stranger"] + 1
    inside = [x["plate_number"] for x in summary["inside"]]
    assert "30A-999.99" in inside and "51G-290.34" not in inside   # xe đã đăng ký vào rồi ra
    assert summary["last_stranger"]["id"] == stranger["id"]
    assert summary["recent"][0]["id"] == unreadable["id"]

    assert [e["id"] for e in admin.get("/api/gate/events?status=stranger").json()][:1] == [stranger["id"]]
    assert {e["id"] for e in admin.get("/api/gate/events?q=51g-290").json()} >= {entry["id"], leave["id"]}
    assert all(e["direction"] == "out" for e in admin.get("/api/gate/events?direction=out").json())

    # Xoá ô tô: lịch sử ra/vào vẫn giữ, chỉ bỏ liên kết.
    assert admin.delete(f"/api/vehicles/{vehicle['id']}").status_code == 200
    kept = [e for e in admin.get("/api/gate/events").json() if e["id"] == entry["id"]][0]
    assert kept["vehicle"] is None and kept["status"] == "registered"


def test_demo_camera_is_used_when_no_file_is_uploaded(admin, fake_reader, monkeypatch, tmp_path):
    shutil.copy(SMALL_IMAGE, tmp_path / "cong_01.jpg")
    monkeypatch.setattr(gate, "GATE_DEMO_DIR", tmp_path)
    response = admin.post("/api/gate/recognize", data={"direction": "out"})
    assert response.status_code == 200, response.text
    assert response.json()["source_name"] == "cong_01.jpg" and response.json()["direction"] == "out"
    monkeypatch.setattr(gate, "GATE_DEMO_DIR", tmp_path / "khong_co")
    assert admin.post("/api/gate/recognize", data={"direction": "in"}).status_code == 422


def test_invalid_requests_are_rejected(admin, anon, fake_reader, monkeypatch):
    assert admin.post("/api/gate/recognize", data={"direction": "len"}).status_code == 422
    bad = admin.post("/api/gate/recognize", data={"direction": "in"},
                     files={"file": ("x.jpg", b"khong phai anh", "image/jpeg")})
    assert bad.status_code == 422
    assert anon.post("/api/gate/recognize", data={"direction": "in"}).status_code == 401
    assert anon.get("/api/gate/summary").status_code == 401
    monkeypatch.setattr(plate_reader, "available", lambda: False)
    assert recognize(admin).status_code == 503


def test_edit_distance_and_ambiguous_near_match(admin, fake_reader):
    assert gate.edit_distance("51G29034", "51G29084") == 1
    assert gate.edit_distance("51G29034", "51G2903") == 1
    assert gate.edit_distance("30A12345", "51G29034") > 1
    # Lệch 1 ký tự với HAI ô tô: không đoán bừa, coi là xe lạ.
    ids = [admin.post("/api/vehicles", json={"plate_number": p, "owner_name": "Chủ xe thử",
                                             "owner_type": "guest"}).json()["id"] for p in ("88A-111.12", "88A-111.13")]
    fake_reader["reads"] = [plate("88A-111.10")]
    result = recognize(admin, "in").json()
    assert result["status"] == "stranger" and result["vehicle"] is None
    for i in ids:
        admin.delete(f"/api/vehicles/{i}")


DEMO_DIR = PROJECT / "data" / "demo_cong"


@pytest.mark.skipif(not plate_reader.available() or not DEMO_DIR.is_dir(), reason="chưa huấn luyện mô hình biển số")
def test_real_models_read_demo_gate_images():
    """Mô hình thật: đa số ảnh camera cổng mẫu phải đọc được biển số đúng định dạng."""
    from app import detector
    images = sorted(DEMO_DIR.glob("*.jpg"))
    texts = [plate_reader.best(plate_reader.read_plates(detector.read_image(p))[0]) for p in images]
    valid = [t for t in texts if t and is_valid(t.text)]
    assert len(valid) >= 0.8 * len(images)
