"""Kiểm thử thu phí: cách tính tiền theo bảng giá, phiếu thu khi xe ra, xác nhận thu tiền, phân quyền."""
from datetime import datetime, timedelta

from app import fees
from app.database import SessionLocal
from app.models import FeeRate, GateEvent

from .test_gate import fake_reader, plate, recognize  # noqa: F401  (fake_reader là fixture)


def rate(**kw) -> FeeRate:
    base = dict(is_free=False, base_hours=4, base_fee=10_000, extra_hour_fee=5_000, daily_cap=30_000, grace_minutes=10)
    return FeeRate(category="student", **{**base, **kw})


def test_compute_fee_rules():
    r = rate()
    assert fees.compute_fee(r, 5) == 0                 # ra trong 10 phút đầu: miễn phí
    assert fees.compute_fee(r, 11) == 10_000           # lượt đầu
    assert fees.compute_fee(r, 240) == 10_000          # đúng 4 giờ: vẫn là lượt đầu
    assert fees.compute_fee(r, 241) == 15_000          # quá 4 giờ 1 phút: làm tròn lên 1 giờ
    assert fees.compute_fee(r, 6 * 60 + 30) == 25_000  # 6,5 giờ: lượt đầu + 3 giờ
    assert fees.compute_fee(r, 20 * 60) == 30_000      # chạm trần 30.000 đ/ngày
    assert fees.compute_fee(r, 30 * 60) == 60_000      # sang ngày thứ hai: trần nhân đôi
    assert fees.compute_fee(r, None) == 10_000         # không rõ giờ vào: tính một lượt
    assert fees.compute_fee(rate(is_free=True), 600) == 0
    assert fees.compute_fee(rate(daily_cap=0), 30 * 60) == 10_000 + 26 * 5_000
    assert fees.duration_text(None) == "không rõ giờ vào"
    assert fees.duration_text(135) == "2 giờ 15 phút" and fees.duration_text(1500) == "1 ngày 1 giờ 0 phút"


def back_date(event_id: int, hours: float) -> None:
    with SessionLocal() as db:
        db.get(GateEvent, event_id).occurred_at = datetime.now() - timedelta(hours=hours)
        db.commit()


def test_exit_creates_fee_and_staff_collects_it(admin, staff, fake_reader):  # noqa: F811
    admin.put("/api/fees/rates/student", json={"is_free": False, "base_hours": 4, "base_fee": 10000,
                                                "extra_hour_fee": 5000, "daily_cap": 30000, "grace_minutes": 10})
    car = admin.post("/api/vehicles", json={"plate_number": "29K-555.01", "owner_name": "Sinh viên Test",
                                            "owner_type": "student"}).json()
    before = admin.get("/api/fees/summary").json()
    fake_reader["reads"] = [plate("29K-555.01")]
    entry = recognize(staff, "in").json()
    assert entry["fee"] is None
    back_date(entry["id"], 5)                          # xe đã vào từ 5 giờ trước

    leave = recognize(staff, "out").json()
    fee = leave["fee"]
    assert fee["category"] == "student" and fee["entry_event_id"] == entry["id"]
    assert fee["minutes"] in (300, 299) and fee["amount"] == 15_000 and fee["status"] == "unpaid"
    after = admin.get("/api/fees/summary").json()
    assert after["unpaid"]["count"] == before["unpaid"]["count"] + 1

    paid = staff.post(f"/api/fees/{fee['id']}/pay")   # nhân viên bãi xe được thu tiền
    assert paid.status_code == 200, paid.text
    assert paid.json()["status"] == "paid" and paid.json()["collected_by"] == "Staff test"
    assert staff.post(f"/api/fees/{fee['id']}/pay").status_code == 409   # không thu hai lần
    summary = admin.get("/api/fees/summary").json()
    assert summary["today"]["collected"] == before["today"]["collected"] + 15_000
    assert summary["by_day"][-1]["amount"] >= 15_000
    assert [f["id"] for f in admin.get("/api/fees?q=29k555").json()] == [fee["id"]]
    assert all(f["status"] == "paid" for f in admin.get("/api/fees?status=paid").json())
    admin.delete(f"/api/vehicles/{car['id']}")


def test_free_categories_grace_period_and_missing_entry(admin, fake_reader):  # noqa: F811
    admin.post("/api/vehicles", json={"plate_number": "29K-555.02", "owner_name": "Giảng viên Test",
                                      "owner_type": "lecturer"})
    fake_reader["reads"] = [plate("29K-555.02")]
    entry = recognize(admin, "in").json()
    back_date(entry["id"], 9)
    lecturer = recognize(admin, "out").json()["fee"]
    assert lecturer["amount"] == 0 and lecturer["status"] == "free"     # giảng viên miễn phí

    fake_reader["reads"] = [plate("77A-123.45")]                        # xe lạ: vào rồi ra ngay
    recognize(admin, "in")
    quick = recognize(admin, "out").json()["fee"]
    assert quick["category"] == "stranger" and quick["status"] == "free" and "phút đầu" in quick["note"]

    fake_reader["reads"] = [plate("77A-543.21")]                        # xe lạ ra mà không có lượt vào
    orphan = recognize(admin, "out").json()["fee"]
    assert orphan["entry_event_id"] is None and orphan["amount"] == 30_000 and "lượt vào" in orphan["note"]

    fake_reader["reads"] = []                                           # không đọc được biển số: thu thủ công
    assert recognize(admin, "out").json()["fee"] is None


def test_rates_admin_only_and_validation(admin, staff):
    rates = admin.get("/api/fees/rates").json()
    assert [r["category"] for r in rates] == ["lecturer", "staff", "student", "guest", "stranger"]
    body = {"is_free": False, "base_hours": 3, "base_fee": 20000, "extra_hour_fee": 8000, "daily_cap": 0,
            "grace_minutes": 5}
    assert staff.put("/api/fees/rates/guest", json=body).status_code == 403
    updated = admin.put("/api/fees/rates/guest", json=body).json()
    assert updated["base_fee"] == 20000 and updated["base_hours"] == 3
    assert admin.put("/api/fees/rates/xe_dap", json=body).status_code == 404
    assert admin.put("/api/fees/rates/guest", json={**body, "base_fee": -1}).status_code == 422
    admin.put("/api/fees/rates/guest", json={**fees.DEFAULT_RATES["guest"]})
    assert admin.post("/api/fees/999999/pay").status_code == 404
