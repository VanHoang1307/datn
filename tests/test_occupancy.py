"""Kiểm thử đơn vị thuật toán xác định trạng thái ô đỗ (app/occupancy.py)."""
from app.occupancy import compute_slot_status, overlap_ratio, point_in_polygon, polygon_to_rect

W, H = 1000, 500
# Hai ô cạnh nhau: ô A x 100..200, ô B x 200..300, cùng y 100..200 (pixel)
SLOT_A = [[0.1, 0.2], [0.2, 0.2], [0.2, 0.4], [0.1, 0.4]]
SLOT_B = [[0.2, 0.2], [0.3, 0.2], [0.3, 0.4], [0.2, 0.4]]
SLOTS = [("A01", SLOT_A), ("A02", SLOT_B)]


def status(cars):
    return {r.code: r.occupied for r in compute_slot_status(SLOTS, cars, W, H, 0.3)}


def test_polygon_to_rect_converts_normalised_coordinates():
    assert polygon_to_rect(SLOT_A, W, H) == (100, 100, 200, 200)


def test_point_in_polygon():
    poly = [(100, 100), (200, 100), (200, 200), (100, 200)]
    assert point_in_polygon(150, 150, poly)
    assert not point_in_polygon(250, 150, poly)


def test_overlap_ratio_is_relative_to_slot_area():
    assert overlap_ratio((0, 0, 100, 100), (50, 0, 150, 100)) == 0.5
    assert overlap_ratio((0, 0, 100, 100), (200, 200, 300, 300)) == 0.0


def test_no_cars_means_all_slots_free():
    assert status([]) == {"A01": False, "A02": False}


def test_car_inside_slot_marks_it_occupied():
    assert status([((110, 110, 190, 190), 0.9)]) == {"A01": True, "A02": False}


def test_car_spanning_two_slots_is_assigned_to_one_only():
    # Xe lệch sang ô B nhiều hơn (tâm x = 215 nằm trong ô B).
    assert status([((160, 110, 270, 190), 0.9)]) == {"A01": False, "A02": True}


def test_small_overlap_without_centre_is_ignored():
    # Chỉ chạm mép ô A 10% diện tích, tâm nằm ngoài cả hai ô.
    assert status([((90, 180, 110, 260), 0.9)]) == {"A01": False, "A02": False}


def test_two_cars_in_one_slot_keep_highest_confidence():
    results = compute_slot_status(SLOTS, [((110, 110, 190, 190), 0.5), ((120, 120, 180, 180), 0.8)], W, H)
    slot_a = results[0]
    assert slot_a.occupied and slot_a.confidence == 0.8 and slot_a.car_index == 1
