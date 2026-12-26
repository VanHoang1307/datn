"""Thu phí gửi xe theo đối tượng.

Khi xe ra cổng, hệ thống ghép lượt ra với lượt vào gần nhất của cùng biển số, tính thời gian đỗ và
số tiền theo bảng giá của đối tượng (giảng viên, cán bộ, sinh viên, khách đăng ký, xe lạ), rồi tạo
phiếu thu. Nhân viên bấm "Đã thu" khi nhận tiền.

Cách tính một lượt gửi (bảng fee_rates):
  - Đối tượng miễn phí, hoặc xe ra trong grace_minutes phút: 0 đồng (phiếu "miễn phí").
  - base_hours giờ đầu: base_fee; mỗi giờ tiếp theo (làm tròn lên): extra_hour_fee.
  - Có trần daily_cap cho mỗi 24 giờ đỗ (0 = không trần).
  - Không tìm thấy lượt vào (ví dụ lượt vào không đọc được biển số): tính một lượt base_fee.
"""
from __future__ import annotations

import math
from datetime import datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import FEE_CATEGORIES, FeeRate, GateEvent, ParkingFee

CATEGORY_TEXT = {"lecturer": "Giảng viên", "staff": "Cán bộ, nhân viên", "student": "Sinh viên",
                 "guest": "Khách đăng ký", "stranger": "Xe lạ (chưa đăng ký)"}
STATUS_TEXT = {"unpaid": "Chờ thu", "paid": "Đã thu", "free": "Miễn phí"}

# Bảng giá mặc định (quản trị viên sửa được trên trang Thu phí).
DEFAULT_RATES = {
    "lecturer": dict(is_free=True, base_hours=0, base_fee=0, extra_hour_fee=0, daily_cap=0, grace_minutes=0),
    "staff": dict(is_free=True, base_hours=0, base_fee=0, extra_hour_fee=0, daily_cap=0, grace_minutes=0),
    "student": dict(is_free=False, base_hours=4, base_fee=10_000, extra_hour_fee=5_000, daily_cap=30_000,
                    grace_minutes=10),
    "guest": dict(is_free=False, base_hours=4, base_fee=25_000, extra_hour_fee=10_000, daily_cap=100_000,
                  grace_minutes=10),
    "stranger": dict(is_free=False, base_hours=4, base_fee=30_000, extra_hour_fee=10_000, daily_cap=120_000,
                     grace_minutes=10),
}


def ensure_rates(db: Session) -> dict[str, FeeRate]:
    """Trả về bảng giá theo đối tượng; đối tượng nào chưa có thì thêm giá mặc định."""
    rates = {r.category: r for r in db.scalars(select(FeeRate)).all()}
    missing = [c for c in FEE_CATEGORIES if c not in rates]
    for category in missing:
        rates[category] = FeeRate(category=category, **DEFAULT_RATES[category])
        db.add(rates[category])
    if missing:
        db.commit()
    return rates


def compute_fee(rate: FeeRate, minutes: int | None) -> int:
    """Số tiền (đồng) cho một lượt gửi dài `minutes` phút; None = không biết giờ vào (tính 1 lượt)."""
    if rate.is_free:
        return 0
    if minutes is None:
        return rate.base_fee
    if minutes <= rate.grace_minutes:
        return 0
    extra_hours = max(0, math.ceil((minutes - rate.base_hours * 60) / 60))
    amount = rate.base_fee + extra_hours * rate.extra_hour_fee
    if rate.daily_cap > 0:
        days = max(1, math.ceil(minutes / (24 * 60)))
        amount = min(amount, rate.daily_cap * days)
    return amount


def category_of(event: GateEvent) -> str:
    return event.vehicle.owner_type if event.vehicle else "stranger"


def find_entry(db: Session, plate_key: str, before_id: int | None = None) -> GateEvent | None:
    """Lượt vào tương ứng: lượt gần nhất của biển số này, nếu lượt đó là "vào"."""
    query = select(GateEvent).where(GateEvent.plate_key == plate_key).order_by(GateEvent.id.desc())
    if before_id is not None:
        query = query.where(GateEvent.id < before_id)
    last = db.scalar(query)
    return last if last is not None and last.direction == "in" else None


def create_for_exit(db: Session, exit_event: GateEvent) -> ParkingFee | None:
    """Tạo phiếu thu cho lượt ra (chưa commit). Lượt ra không đọc được biển số: không tạo, thu thủ công."""
    if exit_event.direction != "out" or not exit_event.plate_key:
        return None
    rate = ensure_rates(db)[category_of(exit_event)]
    entry = find_entry(db, exit_event.plate_key, exit_event.id)
    minutes = None
    note = None
    if entry is not None:
        minutes = max(0, int((exit_event.occurred_at - entry.occurred_at).total_seconds() // 60))
    else:
        note = "Không tìm thấy lượt vào của biển số này: tính một lượt"
    amount = compute_fee(rate, minutes)
    if amount == 0 and not rate.is_free:
        note = f"Ra trong {rate.grace_minutes} phút đầu: miễn phí"
    fee = ParkingFee(
        exit_event_id=exit_event.id, entry_event_id=entry.id if entry else None,
        plate_number=exit_event.plate_number, category=category_of(exit_event), vehicle_id=exit_event.vehicle_id,
        entered_at=entry.occurred_at if entry else None, exited_at=exit_event.occurred_at,
        minutes=minutes, amount=amount, status="unpaid" if amount > 0 else "free", note=note,
    )
    db.add(fee)
    return fee


def quote(db: Session, entry: GateEvent, now: datetime | None = None) -> int:
    """Phí tạm tính nếu xe đang trong bãi ra ngay bây giờ."""
    now = now or datetime.now()
    minutes = max(0, int((now - entry.occurred_at).total_seconds() // 60))
    return compute_fee(ensure_rates(db)[category_of(entry)], minutes)


def duration_text(minutes: int | None) -> str:
    if minutes is None:
        return "không rõ giờ vào"
    hours, mins = divmod(minutes, 60)
    if hours >= 24:
        days, hours = divmod(hours, 24)
        return f"{days} ngày {hours} giờ {mins} phút"
    return f"{hours} giờ {mins} phút" if hours else f"{mins} phút"


def fee_dict(f: ParkingFee) -> dict:
    iso = lambda t: t.isoformat(timespec="seconds") if t else None  # noqa: E731
    return {
        "id": f.id, "exit_event_id": f.exit_event_id, "entry_event_id": f.entry_event_id,
        "plate_number": f.plate_number, "category": f.category, "category_text": CATEGORY_TEXT[f.category],
        "owner_name": f.vehicle.owner_name if f.vehicle else None,
        "entered_at": iso(f.entered_at), "exited_at": iso(f.exited_at), "minutes": f.minutes,
        "duration_text": duration_text(f.minutes), "amount": f.amount,
        "status": f.status, "status_text": STATUS_TEXT[f.status], "paid_at": iso(f.paid_at),
        "collected_by": f.collector.full_name if f.collector else None, "note": f.note,
    }


def rate_dict(r: FeeRate) -> dict:
    return {"id": r.category, "category": r.category, "category_text": CATEGORY_TEXT[r.category],
            "is_free": r.is_free, "base_hours": r.base_hours, "base_fee": r.base_fee,
            "extra_hour_fee": r.extra_hour_fee, "daily_cap": r.daily_cap, "grace_minutes": r.grace_minutes}


def collected_today(db: Session) -> int:
    today = datetime.combine(datetime.now().date(), time.min)
    return int(db.scalar(select(func.coalesce(func.sum(ParkingFee.amount), 0)).where(
        ParkingFee.status == "paid", ParkingFee.paid_at >= today)))


def summary(db: Session, days: int = 7) -> dict:
    """Doanh thu hôm nay và theo ngày (theo thời điểm thu tiền), số phiếu chờ thu, xe trong bãi (phí tạm tính)."""
    from .gate import vehicles_inside  # tránh import vòng

    today = datetime.combine(datetime.now().date(), time.min)
    collected = func.coalesce(func.sum(ParkingFee.amount), 0)
    paid_today, paid_count = db.execute(select(collected, func.count()).where(
        ParkingFee.status == "paid", ParkingFee.paid_at >= today)).one()
    unpaid_amount, unpaid_count = db.execute(select(collected, func.count()).where(
        ParkingFee.status == "unpaid")).one()
    free_today = db.scalar(select(func.count()).where(ParkingFee.status == "free", ParkingFee.exited_at >= today))
    exits_today = db.scalar(select(func.count()).where(ParkingFee.exited_at >= today))

    start = today - timedelta(days=days - 1)
    day = func.date(ParkingFee.paid_at)
    by_day = {str(d): int(v) for d, v in db.execute(
        select(day, func.sum(ParkingFee.amount)).where(ParkingFee.status == "paid", ParkingFee.paid_at >= start)
        .group_by(day))}
    by_category = {c: int(v) for c, v in db.execute(
        select(ParkingFee.category, func.sum(ParkingFee.amount)).where(
            ParkingFee.status == "paid", ParkingFee.paid_at >= today).group_by(ParkingFee.category))}

    now = datetime.now()
    inside = [{"plate_number": e.plate_number, "since": e.occurred_at.isoformat(timespec="seconds"),
               "category": category_of(e), "category_text": CATEGORY_TEXT[category_of(e)],
               "owner_name": e.vehicle.owner_name if e.vehicle else None,
               "duration_text": duration_text(int((now - e.occurred_at).total_seconds() // 60)),
               "quote": quote(db, e, now)} for e in vehicles_inside(db)[:100]]
    return {
        "today": {"collected": int(paid_today), "paid_count": paid_count, "free_count": free_today,
                  "exits": exits_today},
        "unpaid": {"amount": int(unpaid_amount), "count": unpaid_count},
        "by_day": [{"day": (start + timedelta(days=i)).date().isoformat(),
                    "amount": by_day.get((start + timedelta(days=i)).date().isoformat(), 0)} for i in range(days)],
        "by_category_today": {c: by_category.get(c, 0) for c in FEE_CATEGORIES},
        "inside": inside,
        "inside_quote_total": sum(x["quote"] for x in inside),
    }
