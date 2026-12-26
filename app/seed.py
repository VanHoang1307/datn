"""Tạo CSDL, các bảng và dữ liệu mẫu (khu vực, camera mô phỏng, vị trí đỗ PUCPR+, ô tô mẫu, bảng giá).

Chạy từ thư mục đồ án:  python -m app.seed
Chạy lại an toàn: chỉ thêm những gì chưa có.
"""
import json
import os
import secrets

from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url

from .auth import hash_password
from .fees import ensure_rates
from .config import BASE_DIR, DATABASE_URL
from .database import Base, SessionLocal, engine
from .models import Camera, ParkingArea, ParkingSlot, User, Vehicle
from .plate_text import normalize

SLOTS_FILE = BASE_DIR / "data" / "slots_pucpr.json"
ADMIN_PASSWORD_FILE = BASE_DIR / "data" / "admin_password.txt"
DEMO_SOURCE = "datasets/PUCPR+_YOLO/images/val"  # ảnh test, mô hình chưa từng thấy khi huấn luyện

# Ô tô mẫu (chủ xe hư cấu) để demo camera cổng: 10 trong 17 biển số của ảnh mẫu data/demo_cong
# được đăng ký sẵn; 5 biển số còn lại sẽ là "xe lạ".
DEMO_VEHICLES = [
    ("51F-324.88", "Nguyễn Văn An", "lecturer"), ("51G-251.81", "Trần Thị Bình", "lecturer"),
    ("51A-654.74", "Lê Minh Châu", "staff"), ("51G-394.66", "Phạm Quốc Dũng", "lecturer"),
    ("51F-065.32", "Hoàng Thu Hà", "staff"), ("51G-006.72", "Vũ Đức Hải", "lecturer"),
    ("51F-795.12", "Đặng Thị Lan", "staff"), ("51G-102.09", "Bùi Văn Long", "student"),
    ("51F-882.70", "Đỗ Thị Mai", "lecturer"), ("51F-161.59", "Ngô Văn Nam", "staff"),
]


def create_database() -> None:
    url = make_url(DATABASE_URL)
    server = create_engine(url.set(database=""))
    with server.begin() as conn:
        conn.execute(text(
            f"CREATE DATABASE IF NOT EXISTS `{url.database}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"))
    server.dispose()


def main() -> None:
    create_database()
    Base.metadata.create_all(engine)
    print("Đã tạo/kiểm tra các bảng:", ", ".join(Base.metadata.tables))

    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)) is None:
            # Mật khẩu lấy từ biến môi trường, nếu không có thì sinh ngẫu nhiên và
            # ghi ra file cục bộ (đã nằm trong .gitignore). Nên đổi sau khi đăng nhập.
            password = os.getenv("TLU_ADMIN_PASSWORD") or secrets.token_urlsafe(9)
            db.add(User(username="admin", full_name="Quản trị viên", role="admin",
                        password_hash=hash_password(password)))
            db.commit()
            if not os.getenv("TLU_ADMIN_PASSWORD"):
                ADMIN_PASSWORD_FILE.write_text(
                    f"Tài khoản: admin\nMật khẩu: {password}\n"
                    "(Sinh tự động bởi app/seed.py. Hãy đổi mật khẩu sau khi đăng nhập rồi xoá file này.)\n",
                    encoding="utf-8")
                print(f"Đã tạo tài khoản admin. Mật khẩu ghi trong {ADMIN_PASSWORD_FILE}")

        area = db.scalar(select(ParkingArea).where(ParkingArea.code == "PUCPR"))
        if area is None:
            area = ParkingArea(code="PUCPR", name="Khu A - Bãi mô phỏng PUCPR+",
                               description="Camera cố định nhìn từ trên cao, dữ liệu PUCPR+",
                               near_full_percent=85)
            db.add(area)
            db.flush()

        camera = db.scalar(select(Camera).where(Camera.area_id == area.id, Camera.name == "CAM-A1"))
        if camera is None:
            camera = Camera(area_id=area.id, name="CAM-A1", source_type="image",
                            source_url=DEMO_SOURCE, status="active")
            db.add(camera)
            db.flush()

        if not SLOTS_FILE.is_file():
            raise SystemExit(f"Thiếu {SLOTS_FILE}. Hãy chạy: python tools/generate_slots_pucpr.py")
        data = json.loads(SLOTS_FILE.read_text(encoding="utf-8"))
        camera.frame_width, camera.frame_height = data["frame_width"], data["frame_height"]
        existing = set(db.scalars(select(ParkingSlot.code).where(ParkingSlot.area_id == area.id)))
        added = 0
        for slot in data["slots"]:
            if slot["code"] not in existing:
                db.add(ParkingSlot(area_id=area.id, camera_id=camera.id,
                                   code=slot["code"], polygon=slot["polygon"]))
                added += 1
        db.commit()
        print(f"Khu vực '{area.name}' (id={area.id}), camera {camera.name} (id={camera.id}), "
              f"thêm {added} vị trí đỗ (tổng {len(existing) + added}).")

        known = {normalize(p) for p in db.scalars(select(Vehicle.plate_number))}
        new = [Vehicle(plate_number=plate, owner_name=owner, owner_type=kind,
                       note="Dữ liệu mẫu demo camera cổng (chủ xe hư cấu)")
               for plate, owner, kind in DEMO_VEHICLES if normalize(plate) not in known]
        db.add_all(new)
        db.commit()
        print(f"Thêm {len(new)} ô tô mẫu cho demo camera cổng (tổng {len(known) + len(new)} ô tô).")
        rates = ensure_rates(db)
        print(f"Bảng giá gửi xe: {len(rates)} đối tượng (sửa trên trang Thu phí).")


if __name__ == "__main__":
    main()
