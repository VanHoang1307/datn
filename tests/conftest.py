"""Cấu hình kiểm thử: CSDL riêng (tlu_smart_parking_test), thư mục ảnh tạm, tài khoản sinh ngẫu nhiên.

Chạy:  python -m pytest -q
Cần MySQL/MariaDB đang chạy (XAMPP). CSDL test bị xoá và tạo lại mỗi lần chạy.
"""
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

# Phải đặt biến môi trường TRƯỚC khi import app (config đọc lúc import).
os.environ["TLU_DATABASE_URL"] = os.getenv(
    "TLU_TEST_DATABASE_URL",
    "mysql+pymysql://root:@127.0.0.1:3306/tlu_smart_parking_test?charset=utf8mb4")
os.environ["TLU_MEDIA_DIR"] = tempfile.mkdtemp(prefix="tlu_test_media_")
os.environ["TLU_SECRET_KEY"] = secrets.token_hex(16)
os.environ["TLU_WARM_UP"] = "0"
os.environ["TLU_AUTO_DETECT_SECONDS"] = "0"
os.environ["TLU_MEDIA_KEEP"] = "3"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import auth, main, seed  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.models import Camera, ParkingArea, ParkingSlot, User  # noqa: E402

VAL_DIR = PROJECT / "datasets" / "PUCPR+_YOLO" / "images" / "val"
FULL_IMAGE = VAL_DIR / "1063_Cloudy.jpg"    # bãi gần kín (nhãn: 291 xe)
EMPTY_IMAGE = VAL_DIR / "1065_Cloudy.jpg"   # bãi gần trống (nhãn: 1 xe)
SMALL_IMAGE = PROJECT / "oto.jpg"
ADMIN_PASSWORD = secrets.token_urlsafe(12)
STAFF_PASSWORD = secrets.token_urlsafe(12)


@pytest.fixture(scope="session", autouse=True)
def database():
    seed.create_database()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    slots = json.loads((PROJECT / "data" / "slots_pucpr.json").read_text(encoding="utf-8"))["slots"]
    with SessionLocal() as db:
        db.add_all([
            User(username="admin", full_name="Admin test", role="admin",
                 password_hash=auth.hash_password(ADMIN_PASSWORD)),
            User(username="staff", full_name="Staff test", role="staff",
                 password_hash=auth.hash_password(STAFF_PASSWORD)),
        ])
        area = ParkingArea(code="TEST", name="Khu test PUCPR+", near_full_percent=80)
        db.add(area)
        db.flush()
        camera = Camera(area_id=area.id, name="CAM-TEST", source_type="image", source_url=str(VAL_DIR))
        db.add(camera)
        db.flush()
        db.add_all(ParkingSlot(area_id=area.id, camera_id=camera.id, code=s["code"], polygon=s["polygon"])
                   for s in slots)
        db.commit()
    yield
    engine.dispose()


def _login(client: TestClient, username: str, password: str) -> TestClient:
    response = client.post("/api/auth/login", json={"username": username, "password": password})
    assert response.status_code == 200, response.text
    return client


@pytest.fixture
def anon():
    with TestClient(main.app) as client:
        yield client


@pytest.fixture
def admin():
    with TestClient(main.app) as client:
        yield _login(client, "admin", ADMIN_PASSWORD)


@pytest.fixture
def staff():
    with TestClient(main.app) as client:
        yield _login(client, "staff", STAFF_PASSWORD)
