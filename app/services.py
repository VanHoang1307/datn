"""Luồng xử lý chính: Camera -> YOLOv8m -> trạng thái ô đỗ -> CSDL (lịch sử, cảnh báo)."""
from __future__ import annotations

import threading
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import detector
from .config import (
    ALERT_HYSTERESIS_PERCENT, BASE_DIR, MEDIA_DIR, MEDIA_KEEP_PER_CAMERA, SLOT_CONFIRM_FRAMES,
    SLOT_OVERLAP_THRESHOLD,
)
from .models import Alert, Camera, DetectionRun, ParkingArea, ParkingSlot, SlotEvent
from .occupancy import compute_slot_status

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
_frame_cursor: dict[int, int] = {}  # camera_id -> chỉ số ảnh kế tiếp (camera mô phỏng)
_camera_locks: defaultdict[int, threading.Lock] = defaultdict(threading.Lock)


def resolve_source(camera: Camera) -> Path:
    path = Path(camera.source_url or "")
    return path if path.is_absolute() else BASE_DIR / path


def next_frame(camera: Camera) -> tuple[bytes | Path, str]:
    """Lấy khung hình kế tiếp từ nguồn của camera.

    - image: source_url là 1 file ảnh hoặc 1 thư mục ảnh (phát lần lượt, lặp vòng)
             => camera mô phỏng từ dữ liệu tự thu thập/PUCPR+.
    - video/rtsp/webcam: đọc 1 khung hình qua OpenCV.
    """
    if camera.source_type == "image":
        source = resolve_source(camera)
        if source.is_dir():
            files = sorted(p for p in source.iterdir() if p.suffix.lower() in IMAGE_EXTENSIONS)
            if not files:
                raise FileNotFoundError(f"Thư mục không có ảnh: {source}")
            index = _frame_cursor.get(camera.id, 0) % len(files)
            _frame_cursor[camera.id] = index + 1
            return files[index], files[index].name
        if source.is_file():
            return source, source.name
        raise FileNotFoundError(f"Không tìm thấy nguồn ảnh: {source}")

    import cv2
    if camera.source_type == "webcam":
        target = int(camera.source_url or 0)
    elif camera.source_type == "video":
        target = str(resolve_source(camera))
    else:
        target = camera.source_url
    cap = cv2.VideoCapture(target)
    try:
        if camera.source_type == "video":
            total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
            position = _frame_cursor.get(camera.id, 0) % total
            cap.set(cv2.CAP_PROP_POS_FRAMES, position)
            _frame_cursor[camera.id] = position + int(cap.get(cv2.CAP_PROP_FPS) or 25) * 5  # nhảy ~5 giây
        ok, frame = cap.read()
    finally:
        cap.release()
    if not ok:
        raise ConnectionError(f"Không đọc được khung hình từ camera {camera.name}")
    ok, buf = cv2.imencode(".jpg", frame)
    return buf.tobytes(), f"{camera.source_type}-{datetime.now():%H%M%S}.jpg"


def process_frame(db: Session, camera: Camera, frame: bytes | Path, source_name: str) -> DetectionRun:
    # Vòng tự động và nút "Nhận diện ngay" có thể gọi cùng lúc: xử lý tuần tự theo camera,
    # nếu không một lần chạy có thể so sánh với trạng thái ô đã cũ và ghi đè sai.
    with _camera_locks[camera.id]:
        db.commit()  # kết thúc giao dịch cũ -> đọc được dữ liệu lần chạy trước vừa ghi
        return _process_frame(db, camera, frame, source_name)


def _process_frame(db: Session, camera: Camera, frame: bytes | Path, source_name: str) -> DetectionRun:
    image = detector.read_image(frame)
    height, width = image.shape[:2]
    slots = db.scalars(
        select(ParkingSlot)
        .where(ParkingSlot.camera_id == camera.id, ParkingSlot.is_active.is_(True))
        .order_by(ParkingSlot.code)
        .execution_options(populate_existing=True)
    ).all()
    slot_defs = [(s.code, s.polygon) for s in slots]

    cars, elapsed_ms = detector.detect_cars(image)
    results = compute_slot_status(slot_defs, cars, width, height, SLOT_OVERLAP_THRESHOLD)

    now = datetime.now()
    relative = Path(f"camera_{camera.id}") / f"{now:%Y%m%d_%H%M%S_%f}.jpg"
    detector.save_image(detector.draw_result(image, slot_defs, results, cars), MEDIA_DIR / relative)

    run = DetectionRun(
        camera_id=camera.id, captured_at=now, source_name=source_name,
        result_image=relative.as_posix(), car_count=len(cars),
        occupied_count=0, free_count=0,
        inference_ms=round(elapsed_ms, 1), model_name=detector.model_name(),
        detections=[{"box": [round(v, 1) for v in box], "conf": round(conf, 3)} for box, conf in cars],
    )
    db.add(run)
    db.flush()

    for slot, res in zip(slots, results):
        new_status = "occupied" if res.occupied else "free"
        if not _confirmed(slot, new_status):
            continue
        if slot.current_status != new_status:
            # Lần đầu (unknown) chỉ khởi tạo trạng thái, không ghi thành sự kiện.
            if slot.current_status != "unknown":
                db.add(SlotEvent(
                    slot_id=slot.id, run_id=run.id, occurred_at=now,
                    event_type="occupied" if res.occupied else "freed",
                    confidence=res.confidence,
                ))
            slot.current_status = new_status
            slot.status_updated_at = now

    # Số liệu của lần chạy = trạng thái ô sau khi cập nhật (khớp với Dashboard).
    run.occupied_count = sum(s.current_status == "occupied" for s in slots)
    run.free_count = len(slots) - run.occupied_count

    # Camera xử lý được khung hình -> đóng cảnh báo lỗi còn mở của nó (kể cả khi admin đã
    # tự đặt lại trạng thái "active" trước đó).
    for alert in db.scalars(select(Alert).where(
            Alert.area_id == camera.area_id, Alert.level == "camera_error",
            Alert.resolved_at.is_(None), Alert.message.contains(_camera_tag(camera)))):
        alert.resolved_at = now
    camera.status = "active"
    camera.last_frame_at = now
    camera.frame_width, camera.frame_height = width, height
    db.flush()
    update_alerts(db, camera.area)
    db.commit()
    prune_media(db, camera.id)
    return run


_pending: dict[int, tuple[str, int]] = {}  # slot_id -> (trạng thái mới đang chờ, số khung hình liên tiếp)


def _confirmed(slot: ParkingSlot, new_status: str) -> bool:
    """Chống nhiễu: chỉ chấp nhận trạng thái mới khi lặp lại SLOT_CONFIRM_FRAMES lần liên tiếp."""
    if SLOT_CONFIRM_FRAMES <= 1 or slot.current_status in (new_status, "unknown"):
        _pending.pop(slot.id, None)
        return True
    status, count = _pending.get(slot.id, (new_status, 0))
    count = count + 1 if status == new_status else 1
    if count >= SLOT_CONFIRM_FRAMES:
        _pending.pop(slot.id, None)
        return True
    _pending[slot.id] = (new_status, count)
    return False


def prune_media(db: Session, camera_id: int) -> None:
    """Giữ MEDIA_KEEP_PER_CAMERA ảnh kết quả mới nhất của camera, xoá ảnh cũ hơn."""
    if MEDIA_KEEP_PER_CAMERA <= 0:
        return
    old_runs = db.scalars(
        select(DetectionRun)
        .where(DetectionRun.camera_id == camera_id, DetectionRun.result_image.is_not(None))
        .order_by(DetectionRun.id.desc())
        .offset(MEDIA_KEEP_PER_CAMERA)
    ).all()
    for run in old_runs:
        (MEDIA_DIR / run.result_image).unlink(missing_ok=True)
        run.result_image = None
    if old_runs:
        db.commit()


def area_occupancy(db: Session, area_id: int) -> tuple[int, int]:
    slots = db.scalars(select(ParkingSlot).where(
        ParkingSlot.area_id == area_id, ParkingSlot.is_active.is_(True))).all()
    return len(slots), sum(s.current_status == "occupied" for s in slots)


def update_alerts(db: Session, area: ParkingArea) -> None:
    """Mở cảnh báo khi vượt ngưỡng gần đầy/đầy; tự đóng khi tỷ lệ giảm xuống."""
    total, occupied = area_occupancy(db, area.id)
    if not total:
        return
    percent = occupied / total * 100
    open_alerts = db.scalars(select(Alert).where(
        Alert.area_id == area.id, Alert.resolved_at.is_(None),
        Alert.level.in_(["near_full", "full"]))).all()

    if occupied >= total:
        level = "full"
    elif percent >= area.near_full_percent:
        level = "near_full"
    elif (any(a.level in ("near_full", "full") for a in open_alerts)
          and percent >= area.near_full_percent - ALERT_HYSTERESIS_PERCENT):
        level = "near_full"  # trong vùng trễ: giữ cảnh báo, không đóng/mở liên tục
    else:
        level = None

    for alert in open_alerts:
        if alert.level != level:
            alert.resolved_at = datetime.now()
    if level and not any(a.level == level for a in open_alerts):
        text = "Bãi xe đã đầy" if level == "full" else "Bãi xe sắp đầy"
        db.add(Alert(
            area_id=area.id, level=level, occupancy_percent=round(percent, 1),
            message=f"{text}: {area.name} ({occupied}/{total} vị trí, {percent:.0f}%)",
        ))


def _camera_tag(camera: Camera) -> str:
    return f"camera {camera.name}:"


def mark_camera_error(db: Session, camera: Camera, error: Exception) -> None:
    camera.status = "error"
    exists = db.scalar(select(Alert).where(
        Alert.area_id == camera.area_id, Alert.level == "camera_error", Alert.resolved_at.is_(None),
        Alert.message.contains(_camera_tag(camera))))
    if not exists:
        db.add(Alert(area_id=camera.area_id, level="camera_error",
                     message=f"Lỗi {_camera_tag(camera)} {str(error)[:180]}"))
    db.commit()
