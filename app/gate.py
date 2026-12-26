"""Camera cổng vào/ra: ảnh -> đọc biển số -> đối chiếu bảng Ô tô -> ghi lượt vào/ra, cảnh báo xe lạ.

Xe vào: gợi ý ô trống gần nhất (app/guide.py). Xe ra: tính phí gửi xe (app/fees.py).
"""
from __future__ import annotations

import threading
from datetime import datetime, time
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import detector, fees, guide, plate_reader
from .config import GATE_DEMO_DIR, GATE_NAME, MEDIA_DIR, MEDIA_KEEP_PER_CAMERA
from .models import GateEvent, Vehicle
from .plate_text import normalize

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
STATUS_TEXT = {"registered": "Xe đã đăng ký", "stranger": "Xe lạ", "unreadable": "Không đọc được biển số"}
_demo_cursor = 0
_lock = threading.Lock()


def next_demo_frame() -> tuple[Path, str]:
    """Camera cổng mô phỏng: lần lượt các ảnh trong GATE_DEMO_DIR (lặp vòng)."""
    global _demo_cursor
    files = sorted(p for p in GATE_DEMO_DIR.glob("*") if p.suffix.lower() in IMAGE_EXTENSIONS) \
        if GATE_DEMO_DIR.is_dir() else []
    if not files:
        raise FileNotFoundError(f"Không có ảnh mẫu camera cổng trong {GATE_DEMO_DIR}")
    with _lock:
        path = files[_demo_cursor % len(files)]
        _demo_cursor += 1
    return path, path.name


def edit_distance(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def find_vehicle(db: Session, plate: str) -> tuple[Vehicle | None, bool]:
    """Tìm ô tô đã đăng ký theo biển số. Trả về (xe, khớp_chính_xác).

    Không khớp chính xác thì chấp nhận xe DUY NHẤT lệch 1 ký tự (mô hình đọc nhầm 1 ký tự),
    để không báo nhầm xe của cán bộ là xe lạ.
    """
    key = normalize(plate)
    vehicles = db.scalars(select(Vehicle)).all()
    for v in vehicles:
        if normalize(v.plate_number) == key:
            return v, True
    near = [v for v in vehicles if edit_distance(normalize(v.plate_number), key) == 1]
    return (near[0], False) if len(near) == 1 else (None, False)


def process_gate(db: Session, frame: bytes | Path, source_name: str, direction: str,
                 gate: str = GATE_NAME, now: datetime | None = None) -> GateEvent:
    """Đọc biển số, đối chiếu bảng Ô tô, ghi lượt; xe ra thì tạo phiếu thu, xe vào thì gợi ý ô trống."""
    image = detector.read_image(frame)
    reads, elapsed_ms = plate_reader.read_plates(image)
    chosen = plate_reader.best(reads)
    vehicle, note = None, None
    if chosen is None:
        status, note = "unreadable", "Không tìm thấy biển số trên ảnh"
    elif not chosen.valid:
        status, note = "unreadable", "Chuỗi ký tự đọc được không đúng định dạng biển số"
    else:
        vehicle, exact = find_vehicle(db, chosen.text)
        status = "registered" if vehicle else "stranger"
        if vehicle and not exact:
            note = f"Khớp gần đúng với {vehicle.plate_number} (lệch 1 ký tự)"
        elif not vehicle:
            note = "Biển số chưa có trong danh sách ô tô đăng ký"

    now = now or datetime.now()
    relative = Path("gate") / f"{now:%Y%m%d_%H%M%S_%f}.jpg"
    detector.save_image(plate_reader.draw(image, reads), MEDIA_DIR / relative)
    event = GateEvent(
        gate=gate, direction=direction, occurred_at=now, status=status, note=note,
        plate_number=(chosen.text or None) if chosen else None,
        # Khớp gần đúng: dùng biển số đã đăng ký làm khoá để lượt vào và lượt ra ghép đúng một xe.
        plate_key=normalize(vehicle.plate_number) if vehicle else (
            normalize(chosen.text) if chosen and chosen.valid else None),
        plate_confidence=round(chosen.confidence, 3) if chosen and chosen.text else None,
        vehicle=vehicle,
        source_name=source_name, result_image=relative.as_posix(), inference_ms=round(elapsed_ms, 1),
        detections=[r.to_dict() for r in reads],
    )
    db.add(event)
    db.flush()  # cần id của lượt để ghép lượt vào/ra
    if direction == "out":
        fees.create_for_exit(db, event)      # xe ra: tính phí theo thời gian đỗ và đối tượng
    else:
        guide.suggest(db, event, now)        # xe vào: gợi ý ô trống gần cổng nhất và đường đi
    db.commit()
    prune_media(db)
    return event


def prune_media(db: Session) -> None:
    """Giữ MEDIA_KEEP_PER_CAMERA ảnh camera cổng mới nhất, xoá ảnh cũ hơn."""
    if MEDIA_KEEP_PER_CAMERA <= 0:
        return
    old = db.scalars(select(GateEvent).where(GateEvent.result_image.is_not(None))
                     .order_by(GateEvent.id.desc()).offset(MEDIA_KEEP_PER_CAMERA)).all()
    for event in old:
        (MEDIA_DIR / event.result_image).unlink(missing_ok=True)
        event.result_image = None
    if old:
        db.commit()


def event_dict(e: GateEvent) -> dict:
    v = e.vehicle
    return {
        "id": e.id, "time": e.occurred_at.isoformat(timespec="seconds"), "gate": e.gate,
        "direction": e.direction, "plate_number": e.plate_number, "status": e.status,
        "status_text": STATUS_TEXT[e.status], "confidence": e.plate_confidence, "note": e.note,
        "vehicle": {"id": v.id, "plate_number": v.plate_number, "owner_name": v.owner_name,
                    "owner_type": v.owner_type} if v else None,
        "source_name": e.source_name, "result_image": e.result_image, "inference_ms": e.inference_ms,
        "plates": e.detections or [],
        "fee": fees.fee_dict(e.fee) if e.fee else None,
        "guide": guide.suggestion_dict(e.suggestion),
    }


def vehicles_inside(db: Session) -> list[GateEvent]:
    """Xe đang trong bãi = biển số có lượt gần nhất là "vào"."""
    latest = select(func.max(GateEvent.id)).where(GateEvent.plate_key.is_not(None)).group_by(GateEvent.plate_key)
    return db.scalars(select(GateEvent).where(GateEvent.id.in_(latest), GateEvent.direction == "in")
                      .order_by(GateEvent.id.desc())).all()


def summary(db: Session) -> dict:
    since = datetime.combine(datetime.now().date(), time.min)
    counts = dict.fromkeys(("in", "out", "registered", "stranger", "unreadable"), 0)
    for direction, status, n in db.execute(
            select(GateEvent.direction, GateEvent.status, func.count())
            .where(GateEvent.occurred_at >= since).group_by(GateEvent.direction, GateEvent.status)):
        counts[direction] += n
        counts[status] += n
    inside = vehicles_inside(db)
    recent = db.scalars(select(GateEvent).order_by(GateEvent.id.desc()).limit(8)).all()
    last_stranger = db.scalar(select(GateEvent).where(GateEvent.status == "stranger")
                              .order_by(GateEvent.id.desc()))
    return {
        "today": counts,
        "inside_count": len(inside),
        "inside": [{"plate_number": e.plate_number, "since": e.occurred_at.isoformat(timespec="seconds"),
                    "status": e.status, "owner_name": e.vehicle.owner_name if e.vehicle else None}
                   for e in inside[:50]],
        "recent": [event_dict(e) for e in recent],
        "last_stranger": event_dict(last_stranger) if last_stranger else None,
        "model_ready": plate_reader.available(),
        "fee_today": fees.collected_today(db),
    }
