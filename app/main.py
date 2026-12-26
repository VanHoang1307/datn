"""FastAPI - REST API của TLU Smart Parking.

Chạy:  python -m uvicorn app.main:app --reload
Tài liệu API tự sinh: http://127.0.0.1:8000/docs
"""
import asyncio
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import auth, fees, gate, guide, plate_reader, services
from .config import MAX_UPLOAD_MB, MEDIA_DIR, WEB_DIR
from .database import SessionLocal, get_db
from .models import (FEE_CATEGORIES, Alert, Camera, DetectionRun, GateEvent, ParkingArea, ParkingFee, ParkingSlot,
                     SlotEvent, User, Vehicle)

AUTO_DETECT_SECONDS = int(os.getenv("TLU_AUTO_DETECT_SECONDS", "0"))  # 0 = tắt vòng tự động
WARM_UP_MODEL = os.getenv("TLU_WARM_UP", "1") == "1"
# Chống dò mật khẩu: tối đa 5 lần sai cho mỗi tên đăng nhập trong 5 phút.
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW_SECONDS = 300
_failed_logins: dict[str, list[float]] = {}


# ----------------------------------------------------------------- vòng giám sát
async def monitor_loop() -> None:
    """Định kỳ lấy khung hình từ mọi camera đang hoạt động và chạy nhận diện."""
    while True:
        await asyncio.to_thread(run_all_cameras)
        await asyncio.sleep(AUTO_DETECT_SECONDS)


def run_all_cameras() -> None:
    with SessionLocal() as db:
        for camera in db.scalars(select(Camera).where(Camera.status != "inactive")).all():
            try:
                frame, name = services.next_frame(camera)
                services.process_frame(db, camera, frame, name)
            except Exception as error:  # một camera lỗi không làm dừng cả vòng
                db.rollback()
                services.mark_camera_error(db, camera, error)


@asynccontextmanager
async def lifespan(_: FastAPI):
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)
    if WARM_UP_MODEL:
        # Nạp YOLOv8m ngay khi khởi động (lần đầu mất vài giây) thay vì ở lần nhận diện đầu tiên.
        await asyncio.to_thread(services.detector.warm_up)
    task = asyncio.create_task(monitor_loop()) if AUTO_DETECT_SECONDS > 0 else None
    yield
    if task:
        task.cancel()


app = FastAPI(title="TLU Smart Parking API", version="1.0.0", lifespan=lifespan)
MEDIA_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
app.mount("/media", StaticFiles(directory=MEDIA_DIR), name="media")

# ----------------------------------------------------------------- phân quyền
PUBLIC_PATHS = {"/api/auth/login"}
# Ghi (POST/PUT/DELETE) vào các nhóm này chỉ dành cho quản trị viên.
# Thu tiền (/api/fees/{id}/pay) và gợi ý chỗ trống thì nhân viên bãi xe được dùng; sửa bảng giá chỉ quản trị viên.
ADMIN_WRITE_PREFIXES = ("/api/areas", "/api/cameras", "/api/slots", "/api/vehicles", "/api/users", "/api/fees/rates")


@app.middleware("http")
async def auth_guard(request: Request, call_next):
    path = request.url.path
    if (path.startswith("/api/") or path.startswith("/media/")) and path not in PUBLIC_PATHS:
        user = await asyncio.to_thread(auth.user_from_token, request.cookies.get(auth.COOKIE_NAME))
        if user is None:
            return JSONResponse({"detail": "Chưa đăng nhập hoặc phiên đã hết hạn"}, status_code=401)
        is_write = request.method in ("POST", "PUT", "PATCH", "DELETE")
        if (is_write and path.startswith(ADMIN_WRITE_PREFIXES)
                and not path.endswith("/detect") and user.role != "admin"):
            return JSONResponse({"detail": "Chức năng này chỉ dành cho quản trị viên"}, status_code=403)
        request.state.user = user
    response = await call_next(request)
    if path in ("/", "/login") or path.startswith("/static/"):
        # Luôn hỏi lại server (304 nếu không đổi) để trình duyệt không dùng giao diện cũ sau khi cập nhật.
        response.headers["Cache-Control"] = "no-cache"
    return response


def logged_in(request: Request) -> bool:
    return auth.user_from_token(request.cookies.get(auth.COOKIE_NAME)) is not None


@app.get("/", include_in_schema=False)
def app_page(request: Request):
    if not logged_in(request):
        return RedirectResponse("/login")
    return FileResponse(WEB_DIR / "app.html")


@app.get("/login", include_in_schema=False)
def login_page(request: Request):
    if logged_in(request):
        return RedirectResponse("/")
    return FileResponse(WEB_DIR / "login.html")


# ----------------------------------------------------------------- tài khoản
class LoginIn(BaseModel):
    username: str
    password: str


class PasswordIn(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8)


class UserIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    full_name: str = Field(max_length=100)
    role: str = Field("staff", pattern="^(admin|staff)$")
    is_active: bool = True
    password: str | None = Field(None, min_length=8, description="Bắt buộc khi tạo mới; để trống khi sửa nếu không đổi")


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str
    is_active: bool
    last_login_at: datetime | None
    created_at: datetime


@app.post("/api/auth/login", response_model=UserOut, tags=["Tài khoản"])
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
    key = data.username.strip().lower()
    now = time.monotonic()
    recent = [t for t in _failed_logins.get(key, []) if now - t < LOGIN_WINDOW_SECONDS]
    if len(recent) >= LOGIN_MAX_FAILURES:
        wait = int(LOGIN_WINDOW_SECONDS - (now - recent[0])) + 1
        raise HTTPException(429, f"Đăng nhập sai quá nhiều lần. Thử lại sau {wait} giây.")
    user = db.scalar(select(User).where(User.username == data.username))
    if user is None or not user.is_active or not auth.verify_password(data.password, user.password_hash):
        _failed_logins[key] = recent + [now]
        raise HTTPException(401, "Sai tên đăng nhập hoặc mật khẩu")
    _failed_logins.pop(key, None)
    user.last_login_at = datetime.now()
    db.commit()
    response.set_cookie(auth.COOKIE_NAME, auth.make_token(user), max_age=auth.SESSION_HOURS * 3600,
                        httponly=True, samesite="lax")
    return user


@app.post("/api/auth/logout", tags=["Tài khoản"])
def logout(response: Response):
    response.delete_cookie(auth.COOKIE_NAME)
    return {"ok": True}


@app.get("/api/auth/me", response_model=UserOut, tags=["Tài khoản"])
def me(request: Request):
    return request.state.user


@app.post("/api/auth/password", tags=["Tài khoản"])
def change_password(data: PasswordIn, request: Request, response: Response, db: Session = Depends(get_db)):
    user = db.get(User, request.state.user.id)
    if not auth.verify_password(data.current_password, user.password_hash):
        raise HTTPException(400, "Mật khẩu hiện tại không đúng")
    user.password_hash = auth.hash_password(data.new_password)
    db.commit()
    # Token cũ mất hiệu lực vì khoá ký phụ thuộc mật khẩu -> cấp token mới cho phiên hiện tại.
    response.set_cookie(auth.COOKIE_NAME, auth.make_token(user), max_age=auth.SESSION_HOURS * 3600,
                        httponly=True, samesite="lax")
    return {"ok": True}


@app.get("/api/users", response_model=list[UserOut], tags=["Tài khoản"])
def list_users(request: Request, db: Session = Depends(get_db)):
    if request.state.user.role != "admin":
        raise HTTPException(403, "Chức năng này chỉ dành cho quản trị viên")
    return db.scalars(select(User).order_by(User.id)).all()


@app.post("/api/users", response_model=UserOut, status_code=201, tags=["Tài khoản"])
def create_user(data: UserIn, db: Session = Depends(get_db)):
    if not data.password:
        raise HTTPException(422, "Cần nhập mật khẩu (ít nhất 8 ký tự) cho tài khoản mới")
    user = User(**data.model_dump(exclude={"password"}), password_hash=auth.hash_password(data.password))
    db.add(user)
    commit_or_409(db)
    return user


@app.put("/api/users/{user_id}", response_model=UserOut, tags=["Tài khoản"])
def update_user(user_id: int, data: UserIn, request: Request, db: Session = Depends(get_db)):
    user = get_or_404(db, User, user_id)
    if user.id == request.state.user.id and (data.role != "admin" or not data.is_active):
        raise HTTPException(400, "Không thể tự hạ quyền hoặc khoá tài khoản đang đăng nhập")
    for key, value in data.model_dump(exclude={"password"}).items():
        setattr(user, key, value)
    if data.password:
        user.password_hash = auth.hash_password(data.password)
    commit_or_409(db)
    return user


@app.delete("/api/users/{user_id}", tags=["Tài khoản"])
def delete_user(user_id: int, request: Request, db: Session = Depends(get_db)):
    if user_id == request.state.user.id:
        raise HTTPException(400, "Không thể xoá tài khoản đang đăng nhập")
    db.delete(get_or_404(db, User, user_id))
    db.commit()
    return {"deleted": user_id}


# ----------------------------------------------------------------- schema
class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class AreaIn(BaseModel):
    code: str = Field(max_length=20)
    name: str = Field(max_length=100)
    description: str | None = None
    near_full_percent: int = Field(80, ge=1, le=100)


class AreaOut(AreaIn, ORM):
    id: int


class CameraIn(BaseModel):
    area_id: int
    name: str = Field(max_length=100)
    source_type: str = Field("image", pattern="^(image|video|rtsp|webcam)$")
    source_url: str | None = None
    status: str = Field("active", pattern="^(active|inactive|error)$")


class CameraOut(CameraIn, ORM):
    id: int
    frame_width: int | None
    frame_height: int | None
    last_frame_at: datetime | None


class SlotIn(BaseModel):
    area_id: int
    camera_id: int | None = None
    code: str = Field(max_length=20)
    polygon: list[list[float]] = Field(min_length=3, description="Toạ độ chuẩn hoá 0..1")
    is_active: bool = True


class SlotOut(SlotIn, ORM):
    id: int
    current_status: str
    status_updated_at: datetime | None


class VehicleIn(BaseModel):
    plate_number: str = Field(max_length=20)
    owner_name: str = Field(max_length=100)
    owner_type: str = Field("staff", pattern="^(lecturer|staff|student|guest)$")
    phone: str | None = None
    brand: str | None = None
    color: str | None = None
    note: str | None = None


class VehicleOut(VehicleIn, ORM):
    id: int


class RunOut(ORM):
    id: int
    camera_id: int
    captured_at: datetime
    source_name: str | None
    result_image: str | None
    car_count: int
    occupied_count: int
    free_count: int
    inference_ms: float
    model_name: str


# ----------------------------------------------------------------- CRUD chung
def get_or_404(db: Session, model, item_id: int):
    item = db.get(model, item_id)
    if item is None:
        raise HTTPException(404, f"Không tìm thấy {model.__tablename__} #{item_id}")
    return item


def register_crud(path: str, model, schema_in, schema_out, tag: str) -> None:
    def list_items(db: Session = Depends(get_db)):
        return db.scalars(select(model).order_by(model.id)).all()

    def get_item(item_id: int, db: Session = Depends(get_db)):
        return get_or_404(db, model, item_id)

    def create_item(data: schema_in, db: Session = Depends(get_db)):
        item = model(**data.model_dump())
        db.add(item)
        commit_or_409(db)
        return item

    def update_item(item_id: int, data: schema_in, db: Session = Depends(get_db)):
        item = get_or_404(db, model, item_id)
        for key, value in data.model_dump().items():
            setattr(item, key, value)
        commit_or_409(db)
        return item

    def delete_item(item_id: int, db: Session = Depends(get_db)):
        db.delete(get_or_404(db, model, item_id))
        db.commit()
        return {"deleted": item_id}

    app.get(path, response_model=list[schema_out], tags=[tag])(list_items)
    app.get(path + "/{item_id}", response_model=schema_out, tags=[tag])(get_item)
    app.post(path, response_model=schema_out, status_code=201, tags=[tag])(create_item)
    app.put(path + "/{item_id}", response_model=schema_out, tags=[tag])(update_item)
    app.delete(path + "/{item_id}", tags=[tag])(delete_item)


def commit_or_409(db: Session) -> None:
    from sqlalchemy.exc import IntegrityError
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(409, f"Dữ liệu trùng hoặc tham chiếu không hợp lệ: {error.orig}") from error


register_crud("/api/areas", ParkingArea, AreaIn, AreaOut, "Khu vực bãi đỗ")
register_crud("/api/cameras", Camera, CameraIn, CameraOut, "Camera")
register_crud("/api/slots", ParkingSlot, SlotIn, SlotOut, "Vị trí đỗ")
register_crud("/api/vehicles", Vehicle, VehicleIn, VehicleOut, "Ô tô")


# ----------------------------------------------------------------- nhận diện
@app.post("/api/cameras/{camera_id}/detect", response_model=RunOut, tags=["Nhận diện"])
def detect_camera(camera_id: int, file: UploadFile | None = File(None), db: Session = Depends(get_db)):
    """Chạy YOLOv8m cho camera: dùng ảnh tải lên, nếu không có thì lấy khung hình kế tiếp từ nguồn camera."""
    camera = get_or_404(db, Camera, camera_id)
    if file is not None:
        # Ảnh do người dùng tải lên: lỗi định dạng/dung lượng là lỗi đầu vào, không phải lỗi camera.
        frame = file.file.read(int(MAX_UPLOAD_MB * 1024 * 1024) + 1)
        if len(frame) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"Ảnh vượt quá {MAX_UPLOAD_MB:g} MB")
        try:
            return services.process_frame(db, camera, frame, file.filename or "upload.jpg")
        except ValueError as error:
            db.rollback()
            raise HTTPException(422, f"File tải lên không phải ảnh hợp lệ: {error}") from error
    try:
        frame, name = services.next_frame(camera)
        return services.process_frame(db, camera, frame, name)
    except (FileNotFoundError, ConnectionError, ValueError) as error:
        db.rollback()
        services.mark_camera_error(db, camera, error)
        raise HTTPException(422, str(error)) from error


@app.get("/api/runs", response_model=list[RunOut], tags=["Nhận diện"])
def list_runs(camera_id: int | None = None, area_id: int | None = None,
              limit: int = Query(20, le=500), db: Session = Depends(get_db)):
    query = select(DetectionRun).order_by(DetectionRun.id.desc()).limit(limit)
    if camera_id:
        query = query.where(DetectionRun.camera_id == camera_id)
    if area_id:
        # Đọc detection_runs theo khoá chính từ mới đến cũ, dừng khi đủ `limit` (xem list_events).
        query = query.prefix_with("STRAIGHT_JOIN", dialect="mysql").join(Camera).where(Camera.area_id == area_id)
    return db.scalars(query).all()


# ----------------------------------------------------------------- camera cổng vào/ra (biển số)
def read_upload(file: UploadFile) -> bytes:
    data = file.file.read(int(MAX_UPLOAD_MB * 1024 * 1024) + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"Ảnh vượt quá {MAX_UPLOAD_MB:g} MB")
    return data


@app.post("/api/gate/recognize", tags=["Cổng vào/ra"])
def gate_recognize(direction: str = Form("in", pattern="^(in|out)$"), file: UploadFile | None = File(None),
                   db: Session = Depends(get_db)):
    """Đọc biển số xe qua cổng, đối chiếu bảng Ô tô và ghi lượt vào/ra.

    Dùng ảnh tải lên; nếu không có thì lấy ảnh kế tiếp của camera cổng mô phỏng (data/demo_cong).
    """
    if not plate_reader.available():
        raise HTTPException(503, "Chưa có mô hình nhận diện biển số. Hãy chạy: "
                                 "python tools/train_plates.py bien_so  và  python tools/train_plates.py ky_tu")
    if file is not None:
        frame, name = read_upload(file), file.filename or "upload.jpg"
    else:
        try:
            frame, name = gate.next_demo_frame()
        except FileNotFoundError as error:
            raise HTTPException(422, str(error)) from error
    try:
        return gate.event_dict(gate.process_gate(db, frame, name, direction))
    except ValueError as error:
        db.rollback()
        raise HTTPException(422, f"File tải lên không phải ảnh hợp lệ: {error}") from error


@app.get("/api/gate/events", tags=["Cổng vào/ra"])
def gate_events(status: str | None = Query(None, pattern="^(registered|stranger|unreadable)$"),
                direction: str | None = Query(None, pattern="^(in|out)$"), q: str | None = None,
                limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    query = select(GateEvent).order_by(GateEvent.id.desc()).limit(limit)
    if status:
        query = query.where(GateEvent.status == status)
    if direction:
        query = query.where(GateEvent.direction == direction)
    if q and gate.normalize(q):
        query = query.where(GateEvent.plate_key.contains(gate.normalize(q)))
    return [gate.event_dict(e) for e in db.scalars(query).all()]


@app.get("/api/gate/summary", tags=["Cổng vào/ra"])
def gate_summary(db: Session = Depends(get_db)):
    """Số lượt vào/ra, xe lạ trong ngày; xe đang trong bãi; các lượt gần nhất."""
    return gate.summary(db)


# ----------------------------------------------------------------- thu phí
class FeeRateIn(BaseModel):
    is_free: bool = False
    base_hours: int = Field(4, ge=0, le=72, description="Số giờ của lượt đầu")
    base_fee: int = Field(0, ge=0, le=10_000_000, description="Giá lượt đầu (đồng)")
    extra_hour_fee: int = Field(0, ge=0, le=10_000_000, description="Mỗi giờ tiếp theo (đồng)")
    daily_cap: int = Field(0, ge=0, le=100_000_000, description="Trần mỗi 24 giờ (đồng), 0 = không trần")
    grace_minutes: int = Field(10, ge=0, le=240, description="Ra trong số phút này thì miễn phí")


@app.get("/api/fees/rates", tags=["Thu phí"])
def list_fee_rates(db: Session = Depends(get_db)):
    rates = fees.ensure_rates(db)
    return [fees.rate_dict(rates[c]) for c in FEE_CATEGORIES]


@app.put("/api/fees/rates/{category}", tags=["Thu phí"])
def update_fee_rate(category: str, data: FeeRateIn, db: Session = Depends(get_db)):
    if category not in FEE_CATEGORIES:
        raise HTTPException(404, f"Không có đối tượng {category}")
    rate = fees.ensure_rates(db)[category]
    for key, value in data.model_dump().items():
        setattr(rate, key, value)
    db.commit()
    return fees.rate_dict(rate)


@app.get("/api/fees", tags=["Thu phí"])
def list_fees(status: str | None = Query(None, pattern="^(unpaid|paid|free)$"), q: str | None = None,
              limit: int = Query(100, ge=1, le=500), db: Session = Depends(get_db)):
    """Phiếu thu phí (mới nhất trước), lọc theo trạng thái và biển số."""
    query = select(ParkingFee).order_by(ParkingFee.id.desc()).limit(limit)
    if status:
        query = query.where(ParkingFee.status == status)
    if q and gate.normalize(q):
        query = query.join(GateEvent, GateEvent.id == ParkingFee.exit_event_id).where(
            GateEvent.plate_key.contains(gate.normalize(q)))
    return [fees.fee_dict(f) for f in db.scalars(query).all()]


@app.post("/api/fees/{fee_id}/pay", tags=["Thu phí"])
def pay_fee(fee_id: int, request: Request, db: Session = Depends(get_db)):
    """Nhân viên xác nhận đã thu tiền của phiếu."""
    fee = get_or_404(db, ParkingFee, fee_id)
    if fee.status != "unpaid":
        raise HTTPException(409, f"Phiếu #{fee.id} không cần thu ({fees.STATUS_TEXT[fee.status].lower()})")
    fee.status, fee.paid_at = "paid", datetime.now()
    fee.collector = db.get(User, request.state.user.id)
    db.commit()
    return fees.fee_dict(fee)


@app.get("/api/fees/summary", tags=["Thu phí"])
def fee_summary(days: int = Query(7, ge=1, le=31), db: Session = Depends(get_db)):
    """Doanh thu hôm nay và theo ngày, phiếu chờ thu, xe đang trong bãi kèm phí tạm tính."""
    return fees.summary(db, days)


# ----------------------------------------------------------------- điều hướng tới chỗ trống
@app.get("/api/guide/board", tags=["Điều hướng"])
def guide_board(db: Session = Depends(get_db)):
    """Bảng chỉ dẫn: chỗ trống theo làn xe (gần cổng trước), ô đang giữ chỗ, các lượt gợi ý gần đây."""
    return guide.board(db)


@app.post("/api/guide/suggest", tags=["Điều hướng"])
def guide_suggest(db: Session = Depends(get_db)):
    """Gợi ý ô trống gần cổng nhất cho xe kế tiếp (khi không qua camera cổng)."""
    suggestion = guide.suggest(db)
    if suggestion is None:
        raise HTTPException(409, "Bãi đã hết chỗ trống (hoặc mọi ô trống đang được giữ chỗ)")
    db.commit()
    return guide.suggestion_dict(suggestion)


# ----------------------------------------------------------------- lịch sử, thống kê, cảnh báo
@app.get("/api/events", tags=["Lịch sử & thống kê"])
def list_events(area_id: int | None = None, limit: int = Query(50, le=500), db: Session = Depends(get_db)):
    # STRAIGHT_JOIN: đọc slot_events theo chỉ mục occurred_at từ mới đến cũ rồi dừng khi đủ `limit` dòng.
    # Không có gợi ý này, MariaDB đi từ parking_slots rồi sắp xếp toàn bộ slot_events: với khoảng
    # 300 nghìn sự kiện, truy vấn mất hơn 30 giây thay vì vài mili giây.
    query = (select(SlotEvent, ParkingSlot).prefix_with("STRAIGHT_JOIN", dialect="mysql")
             .join(ParkingSlot)
             .order_by(SlotEvent.occurred_at.desc(), SlotEvent.id.desc()).limit(limit))
    if area_id:
        query = query.where(ParkingSlot.area_id == area_id)
    return [{
        "id": e.id, "time": e.occurred_at.isoformat(timespec="seconds"), "slot": s.code,
        "event_type": e.event_type, "confidence": e.confidence, "run_id": e.run_id,
    } for e, s in db.execute(query).all()]


@app.get("/api/stats/occupancy", tags=["Lịch sử & thống kê"])
def occupancy_stats(area_id: int, hours: int = Query(24, ge=1, le=24 * 31), db: Session = Depends(get_db)):
    """Tỷ lệ lấp đầy trung bình theo giờ (từ các lần nhận diện)."""
    since = datetime.now() - timedelta(hours=hours)
    bucket = func.date_format(DetectionRun.captured_at, "%Y-%m-%d %H:00")
    rows = db.execute(
        select(bucket.label("hour"),
               func.avg(DetectionRun.occupied_count).label("occupied"),
               func.avg(DetectionRun.occupied_count + DetectionRun.free_count).label("total"),
               func.count().label("runs"))
        .join(Camera).where(Camera.area_id == area_id, DetectionRun.captured_at >= since)
        .group_by(bucket).order_by(bucket)
    ).all()
    return [{
        "hour": r.hour, "runs": r.runs, "avg_occupied": round(float(r.occupied), 1),
        "occupancy_percent": round(float(r.occupied) / float(r.total) * 100, 1) if r.total else 0,
    } for r in rows]


@app.get("/api/alerts", tags=["Lịch sử & thống kê"])
def list_alerts(open_only: bool = True, limit: int = Query(20, le=200), db: Session = Depends(get_db)):
    query = select(Alert).order_by(Alert.id.desc()).limit(limit)
    if open_only:
        query = query.where(Alert.resolved_at.is_(None))
    return [{
        "id": a.id, "area_id": a.area_id, "level": a.level, "message": a.message,
        "occupancy_percent": a.occupancy_percent, "created_at": a.created_at.isoformat(timespec="seconds"),
        "resolved_at": a.resolved_at.isoformat(timespec="seconds") if a.resolved_at else None,
    } for a in db.scalars(query).all()]


@app.get("/api/dashboard", tags=["Dashboard"])
def dashboard(area_id: int | None = None, db: Session = Depends(get_db)):
    """Số liệu tổng hợp cho Dashboard, lấy từ CSDL."""
    area = db.get(ParkingArea, area_id) if area_id else db.scalar(select(ParkingArea).order_by(ParkingArea.id))
    if area is None:
        raise HTTPException(404, "Chưa có khu vực bãi đỗ nào. Hãy chạy: python -m app.seed")
    slots = db.scalars(select(ParkingSlot).where(
        ParkingSlot.area_id == area.id, ParkingSlot.is_active.is_(True)).order_by(ParkingSlot.code)).all()
    total = len(slots)
    occupied = sum(s.current_status == "occupied" for s in slots)
    held = guide.held_slot_ids(db, area.id)  # ô vừa gợi ý cho xe vào cổng (đang giữ chỗ)
    cameras = db.scalars(select(Camera).where(Camera.area_id == area.id)).all()
    last_run = db.scalar(select(DetectionRun).prefix_with("STRAIGHT_JOIN", dialect="mysql").join(Camera)
                         .where(Camera.area_id == area.id).order_by(DetectionRun.id.desc()).limit(1))
    return {
        "area": {"id": area.id, "code": area.code, "name": area.name, "near_full_percent": area.near_full_percent},
        "total_slots": total,
        "occupied_slots": occupied,
        "available_slots": total - occupied,
        "occupancy_percent": round(occupied / total * 100) if total else 0,
        "camera_status": [{"id": c.id, "name": c.name, "status": c.status} for c in cameras],
        "data_mode": "live" if last_run else "empty",
        "updated_at": (last_run.captured_at if last_run else datetime.now()).astimezone().isoformat(timespec="seconds"),
        "last_run": RunOut.model_validate(last_run).model_dump(mode="json") if last_run else None,
        "slots": [{"id": s.code, "occupied": s.current_status == "occupied", "status": s.current_status,
                   "held": s.id in held} for s in slots],
        "recent_events": [{
            **e, "time": e["time"][11:],
            "event": "Phát hiện ô tô" if e["event_type"] == "occupied" else "Ô đỗ chuyển sang trống",
            "status": "Đã ghi nhận",
        } for e in list_events(area_id=area.id, limit=8, db=db)],
        "alerts": [a for a in list_alerts(open_only=True, limit=5, db=db) if a["area_id"] == area.id],
    }


@app.get("/api/evaluation", tags=["Lịch sử & thống kê"])
def evaluation():
    """Kết quả đánh giá độ chính xác gần nhất (sinh bởi tools/evaluate_slots.py)."""
    import json
    from .config import BASE_DIR
    report = BASE_DIR / "reports" / "evaluation.json"
    if not report.is_file():
        raise HTTPException(404, "Chưa có kết quả đánh giá. Hãy chạy: python tools/evaluate_slots.py")
    return json.loads(report.read_text(encoding="utf-8"))


@app.get("/api/evaluation/plates", tags=["Lịch sử & thống kê"])
def plate_evaluation():
    """Kết quả đánh giá nhận diện biển số (sinh bởi tools/evaluate_plates.py)."""
    import json
    from .config import BASE_DIR
    report = BASE_DIR / "reports" / "plate_evaluation.json"
    if not report.is_file():
        raise HTTPException(404, "Chưa có kết quả đánh giá biển số. Hãy chạy: python tools/evaluate_plates.py")
    return json.loads(report.read_text(encoding="utf-8"))
