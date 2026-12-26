"""Mô hình dữ liệu (ORM) của TLU Smart Parking.

Bảng                Chức năng trong đề cương
-----------------   --------------------------------------------------------
users               Đăng nhập, quản lý tài khoản quản trị
parking_areas       Quản lý khu vực bãi đỗ xe (+ ngưỡng cảnh báo gần đầy)
cameras             Quản lý camera giám sát, nguồn ảnh/video
parking_slots       Quản lý vị trí đỗ (vùng ROI) và trạng thái hiện tại
vehicles            Quản lý thông tin ô tô
detection_runs      Mỗi lần YOLOv8m xử lý một khung hình: số xe, số ô trống...
slot_events         Lịch sử thay đổi trạng thái từng ô (trống <-> có xe)
alerts              Cảnh báo gần đầy / đầy / lỗi camera
gate_events         Lượt xe qua cổng vào/ra: biển số đọc được, đối chiếu ô tô đã đăng ký (xe lạ)
fee_rates           Bảng giá gửi xe theo đối tượng (giảng viên, cán bộ, sinh viên, khách, xe lạ)
parking_fees        Phiếu thu phí: mỗi lượt xe ra (ghép với lượt vào) -> thời gian đỗ, số tiền, đã thu chưa
slot_suggestions    Lượt điều hướng: ô trống gợi ý cho xe vào cổng, đường đi trên sơ đồ bãi
"""
from datetime import datetime

from sqlalchemy import (
    JSON, Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(Enum("admin", "staff", name="user_role"), default="admin")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ParkingArea(Base):
    __tablename__ = "parking_areas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    near_full_percent: Mapped[int] = mapped_column(Integer, default=80)  # ngưỡng cảnh báo gần đầy
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Xoá khu vực thì xoá theo camera và vị trí đỗ. passive_deletes: để MySQL tự xoá dây chuyền
    # (ON DELETE CASCADE), SQLAlchemy không đặt area_id = NULL cho bản ghi con.
    cameras: Mapped[list["Camera"]] = relationship(back_populates="area", cascade="all, delete",
                                                   passive_deletes=True)
    slots: Mapped[list["ParkingSlot"]] = relationship(back_populates="area", cascade="all, delete",
                                                      passive_deletes=True)


class Camera(Base):
    __tablename__ = "cameras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    area_id: Mapped[int] = mapped_column(ForeignKey("parking_areas.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(100))
    source_type: Mapped[str] = mapped_column(
        Enum("image", "video", "rtsp", "webcam", name="camera_source"), default="image")
    source_url: Mapped[str | None] = mapped_column(String(500))  # đường dẫn ảnh/video hoặc URL RTSP
    status: Mapped[str] = mapped_column(
        Enum("active", "inactive", "error", name="camera_status"), default="active")
    frame_width: Mapped[int | None] = mapped_column(Integer)
    frame_height: Mapped[int | None] = mapped_column(Integer)
    last_frame_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    area: Mapped[ParkingArea] = relationship(back_populates="cameras")
    slots: Mapped[list["ParkingSlot"]] = relationship(back_populates="camera")


class ParkingSlot(Base):
    __tablename__ = "parking_slots"
    __table_args__ = (UniqueConstraint("area_id", "code", name="uq_slot_area_code"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    area_id: Mapped[int] = mapped_column(ForeignKey("parking_areas.id", ondelete="CASCADE"))
    camera_id: Mapped[int | None] = mapped_column(ForeignKey("cameras.id", ondelete="SET NULL"))
    code: Mapped[str] = mapped_column(String(20))
    # Đa giác vùng ô đỗ trên khung hình camera, toạ độ chuẩn hoá 0..1: [[x, y], ...]
    polygon: Mapped[list] = mapped_column(JSON)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    current_status: Mapped[str] = mapped_column(
        Enum("free", "occupied", "unknown", name="slot_status"), default="unknown")
    status_updated_at: Mapped[datetime | None] = mapped_column(DateTime)

    area: Mapped[ParkingArea] = relationship(back_populates="slots")
    camera: Mapped[Camera | None] = relationship(back_populates="slots")


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    plate_number: Mapped[str] = mapped_column(String(20), unique=True)
    owner_name: Mapped[str] = mapped_column(String(100))
    owner_type: Mapped[str] = mapped_column(
        Enum("lecturer", "staff", "student", "guest", name="owner_type"), default="staff")
    phone: Mapped[str | None] = mapped_column(String(20))
    brand: Mapped[str | None] = mapped_column(String(50))
    color: Mapped[str | None] = mapped_column(String(30))
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DetectionRun(Base):
    __tablename__ = "detection_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    camera_id: Mapped[int] = mapped_column(ForeignKey("cameras.id", ondelete="CASCADE"), index=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    source_name: Mapped[str | None] = mapped_column(String(255))
    result_image: Mapped[str | None] = mapped_column(String(255))   # đường dẫn tương đối trong media/
    car_count: Mapped[int] = mapped_column(Integer)
    occupied_count: Mapped[int] = mapped_column(Integer)
    free_count: Mapped[int] = mapped_column(Integer)
    inference_ms: Mapped[float] = mapped_column(Float)
    model_name: Mapped[str] = mapped_column(String(100))
    detections: Mapped[list | None] = mapped_column(JSON)  # [{box:[x1,y1,x2,y2], conf}]

    camera: Mapped[Camera] = relationship()


class SlotEvent(Base):
    __tablename__ = "slot_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slot_id: Mapped[int] = mapped_column(ForeignKey("parking_slots.id", ondelete="CASCADE"), index=True)
    run_id: Mapped[int | None] = mapped_column(ForeignKey("detection_runs.id", ondelete="SET NULL"))
    event_type: Mapped[str] = mapped_column(Enum("occupied", "freed", name="slot_event_type"))
    confidence: Mapped[float | None] = mapped_column(Float)
    occurred_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    slot: Mapped[ParkingSlot] = relationship()


class Alert(Base):
    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    area_id: Mapped[int] = mapped_column(ForeignKey("parking_areas.id", ondelete="CASCADE"))
    level: Mapped[str] = mapped_column(Enum("near_full", "full", "camera_error", name="alert_level"))
    message: Mapped[str] = mapped_column(String(255))
    occupancy_percent: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime)

    area: Mapped[ParkingArea] = relationship()


class GateEvent(Base):
    """Một lượt xe qua cổng: ảnh camera cổng -> đọc biển số (YOLOv8n) -> đối chiếu bảng vehicles."""
    __tablename__ = "gate_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gate: Mapped[str] = mapped_column(String(50))
    direction: Mapped[str] = mapped_column(Enum("in", "out", name="gate_direction"))
    # Biển số dạng hiển thị (51G-290.34); khi không đúng định dạng thì là chuỗi đọc được (có thể thiếu ký tự).
    plate_number: Mapped[str | None] = mapped_column(String(20))
    # Biển số chuẩn hoá (51G29034) để so khớp và tính xe đang trong bãi; NULL khi không đọc được.
    plate_key: Mapped[str | None] = mapped_column(String(20), index=True)
    plate_confidence: Mapped[float | None] = mapped_column(Float)
    # registered: xe đã đăng ký | stranger: xe lạ (biển số hợp lệ nhưng chưa có trong bảng Ô tô)
    # unreadable: không tìm thấy hoặc không đọc được biển số
    status: Mapped[str] = mapped_column(Enum("registered", "stranger", "unreadable", name="gate_status"))
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    note: Mapped[str | None] = mapped_column(String(255))
    source_name: Mapped[str | None] = mapped_column(String(255))
    result_image: Mapped[str | None] = mapped_column(String(255))   # đường dẫn tương đối trong media/
    inference_ms: Mapped[float] = mapped_column(Float)
    detections: Mapped[list | None] = mapped_column(JSON)  # [{box, text, plate_conf, char_conf}]
    occurred_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    vehicle: Mapped[Vehicle | None] = relationship()
    # Lượt ra -> phiếu thu phí; lượt vào -> ô trống được gợi ý (điều hướng).
    fee: Mapped["ParkingFee | None"] = relationship(foreign_keys="ParkingFee.exit_event_id",
                                                    back_populates="exit_event", uselist=False)
    suggestion: Mapped["SlotSuggestion | None"] = relationship(back_populates="gate_event", uselist=False)


FEE_CATEGORIES = ("lecturer", "staff", "student", "guest", "stranger")


class FeeRate(Base):
    """Bảng giá theo đối tượng: lượt đầu (base_hours giờ) giá base_fee, sau đó cộng extra_hour_fee mỗi giờ.

    stranger = xe lạ (biển số chưa đăng ký). Miễn phí khi is_free hoặc khi xe ra trong grace_minutes phút.
    daily_cap: trần mỗi 24 giờ đỗ (0 = không giới hạn).
    """
    __tablename__ = "fee_rates"

    category: Mapped[str] = mapped_column(Enum(*FEE_CATEGORIES, name="fee_category"), primary_key=True)
    is_free: Mapped[bool] = mapped_column(Boolean, default=False)
    base_hours: Mapped[int] = mapped_column(Integer, default=4)
    base_fee: Mapped[int] = mapped_column(Integer, default=0)          # đồng
    extra_hour_fee: Mapped[int] = mapped_column(Integer, default=0)    # đồng mỗi giờ vượt base_hours
    daily_cap: Mapped[int] = mapped_column(Integer, default=0)         # đồng mỗi 24 giờ, 0 = không trần
    grace_minutes: Mapped[int] = mapped_column(Integer, default=10)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=func.now())


class ParkingFee(Base):
    """Phiếu thu: tạo tự động khi xe ra cổng (ghép với lượt vào gần nhất của cùng biển số)."""
    __tablename__ = "parking_fees"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    exit_event_id: Mapped[int] = mapped_column(ForeignKey("gate_events.id", ondelete="CASCADE"), unique=True)
    entry_event_id: Mapped[int | None] = mapped_column(ForeignKey("gate_events.id", ondelete="SET NULL"))
    plate_number: Mapped[str] = mapped_column(String(20), index=True)
    category: Mapped[str] = mapped_column(Enum(*FEE_CATEGORIES, name="fee_category"))
    vehicle_id: Mapped[int | None] = mapped_column(ForeignKey("vehicles.id", ondelete="SET NULL"))
    entered_at: Mapped[datetime | None] = mapped_column(DateTime)
    exited_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    minutes: Mapped[int | None] = mapped_column(Integer)
    amount: Mapped[int] = mapped_column(Integer)                       # đồng
    # unpaid: chờ thu | paid: đã thu | free: miễn phí (đối tượng miễn phí hoặc ra trong thời gian miễn phí)
    status: Mapped[str] = mapped_column(Enum("unpaid", "paid", "free", name="fee_status"), index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, index=True)
    collected_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    note: Mapped[str | None] = mapped_column(String(255))

    exit_event: Mapped[GateEvent] = relationship(foreign_keys=[exit_event_id], back_populates="fee")
    vehicle: Mapped[Vehicle | None] = relationship()
    collector: Mapped[User | None] = relationship()


class SlotSuggestion(Base):
    """Điều hướng: ô trống gần lối vào nhất (theo đường đi) được gợi ý cho một xe vào cổng."""
    __tablename__ = "slot_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gate_event_id: Mapped[int | None] = mapped_column(ForeignKey("gate_events.id", ondelete="CASCADE"), unique=True)
    area_id: Mapped[int] = mapped_column(ForeignKey("parking_areas.id", ondelete="CASCADE"))
    slot_id: Mapped[int] = mapped_column(ForeignKey("parking_slots.id", ondelete="CASCADE"), index=True)
    plate_number: Mapped[str | None] = mapped_column(String(20))
    distance: Mapped[float] = mapped_column(Float)      # độ dài đường đi trên ảnh camera (điểm ảnh)
    route: Mapped[list] = mapped_column(JSON)           # [[x, y], ...] toạ độ chuẩn hoá 0..1, từ lối vào tới ô
    steps: Mapped[list] = mapped_column(JSON)           # các bước chỉ đường bằng lời
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)

    gate_event: Mapped[GateEvent | None] = relationship(back_populates="suggestion")
    slot: Mapped[ParkingSlot] = relationship()
