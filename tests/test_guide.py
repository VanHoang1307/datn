"""Kiểm thử điều hướng tới chỗ trống: tìm đường trên đồ thị, chọn ô gần nhất, giữ chỗ, bảng chỉ dẫn."""
import pytest
from sqlalchemy import delete, select, update

from app import guide
from app.database import SessionLocal
from app.models import ParkingSlot, SlotSuggestion

from .test_gate import fake_reader, plate, recognize  # noqa: F401  (fake_reader là fixture)

# Đồ thị nhỏ: cổng ở mép phải, một đường vào đi sang trái tới A, làn 1 từ A sang B; hàng X nằm dưới làn 1.
GRAPH = {"frame": [100, 100], "entrance": "CONG", "entrance_label": "Cổng",
         "nodes": {"CONG": [1.0, 0.5], "A": [0.6, 0.5], "B": [0.0, 0.5], "C": [0.6, 0.0]},
         "edges": [["CONG", "A", "lối vào"], ["A", "B", "làn 1"], ["A", "C", "làn 2"]],
         "rows": {"X": ["A", "B"], "Y": ["A", "C"]}}


def square(cx, cy, r=0.03):
    return [[cx - r, cy - r], [cx + r, cy - r], [cx + r, cy + r], [cx - r, cy + r]]


def test_router_shortest_route_and_directions():
    router = guide.Router(GRAPH)
    near, points, names = router.route("X1", square(0.5, 0.6))
    far, _, _ = router.route("X2", square(0.1, 0.6))
    assert near < far
    # cổng -> A (40) -> điểm chiếu (0.5, 0.5) (10) -> tâm ô (10)
    assert abs(near - 60) < 1e-6 and names == ["lối vào", "làn 1"]
    assert points[0] == (1.0, 0.5) and points[-1] == pytest.approx((0.5, 0.6))
    steps = guide.directions(router, points, names, "X1")
    assert steps[0] == "Từ cổng đi theo lối vào"
    assert "bên trái" in steps[-1]                       # đi về phía tây, ô ở phía nam -> bên trái
    _, p2, n2 = router.route("Y1", square(0.65, 0.2))
    assert guide.directions(router, p2, n2, "Y1")[1] == "Rẽ phải vào làn 2"   # tây -> bắc: rẽ phải
    assert guide.turn((0, 0), (1, 0), (1, -1), 100, 100) == "left"            # đông -> bắc: rẽ trái
    assert guide.turn((0, 0), (1, 0), (2, 0.1), 100, 100) == "straight"
    # Hàng không gắn làn: đi thẳng từ cổng.
    total, pts, nm = router.route("Z9", square(0.9, 0.9))
    assert nm == [] and len(pts) == 2


def set_free(codes: list[str]) -> None:
    with SessionLocal() as db:
        db.execute(delete(SlotSuggestion))
        db.execute(update(ParkingSlot).values(current_status="occupied"))
        db.execute(update(ParkingSlot).where(ParkingSlot.code.in_(codes)).values(current_status="free"))
        db.commit()


def test_suggest_nearest_free_slot_and_hold_it(admin, staff):
    set_free(["A05", "I27", "G10"])
    first = staff.post("/api/guide/suggest")             # nhân viên được gợi ý chỗ
    assert first.status_code == 200, first.text
    first = first.json()
    assert first["slot"] == "I27" and first["route"][0] == guide.load_graph()["nodes"]["CONG"]
    assert first["steps"][-1].startswith("Ô I27")
    second = admin.post("/api/guide/suggest").json()
    third = admin.post("/api/guide/suggest").json()
    assert [second["slot"], third["slot"]] == ["G10", "A05"]   # I27 đang giữ chỗ; G10 gần cổng hơn A05
    assert admin.post("/api/guide/suggest").status_code == 409  # mọi ô trống đều đang giữ chỗ

    board = admin.get("/api/guide/board").json()
    assert board["free"] == 3 and board["held"] == 3 and board["available"] == 0 and board["next"] is None
    lanes = {l["name"]: l for l in board["lanes"]}
    assert lanes["làn H–I"]["free"] == 1 and lanes["làn H–I"]["available"] == 0
    assert board["lanes"][0]["distance"] <= board["lanes"][-1]["distance"]   # làn gần cổng trước
    assert [r["slot"] for r in board["recent"][:3]] == ["A05", "G10", "I27"]
    held = [s["id"] for s in admin.get("/api/dashboard").json()["slots"] if s["held"]]
    assert sorted(held) == ["A05", "G10", "I27"]


def test_gate_entry_gets_suggestion_and_full_lot(admin, fake_reader):  # noqa: F811
    set_free(["C20", "H05"])
    fake_reader["reads"] = [plate("36A-246.80")]
    entry = recognize(admin, "in").json()
    # C20 gần cổng hơn H05 (đường đi 1055 so với 1284 điểm ảnh)
    assert entry["guide"]["slot"] == "C20" and entry["guide"]["plate_number"] == "36A-246.80"
    assert entry["guide"]["gate_event_id"] == entry["id"]
    listed = [e for e in admin.get("/api/gate/events?q=36a246").json() if e["id"] == entry["id"]][0]
    assert listed["guide"]["slot"] == "C20"
    assert recognize(admin, "out").json()["guide"] is None   # xe ra: không gợi ý

    set_free([])                                             # bãi đầy: vẫn ghi lượt vào, không có gợi ý
    full = recognize(admin, "in").json()
    assert full["guide"] is None and full["status"] == "stranger"
    assert admin.get("/api/guide/board").json()["next"] is None
    with SessionLocal() as db:
        db.execute(delete(SlotSuggestion))
        db.execute(update(ParkingSlot).values(current_status="unknown"))
        db.commit()
        assert db.scalar(select(ParkingSlot).where(ParkingSlot.current_status != "unknown")) is None
