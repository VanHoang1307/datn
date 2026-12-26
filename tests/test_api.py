"""Kiểm thử tích hợp REST API: đăng nhập, phân quyền, quản lý dữ liệu, kiểm tra đầu vào."""
from app import main

from .conftest import ADMIN_PASSWORD


# ------------------------------------------------------------------ đăng nhập & phiên
def test_pages_redirect_to_login_when_signed_out(anon):
    response = anon.get("/", follow_redirects=False)
    assert response.status_code == 307 and response.headers["location"] == "/login"
    assert anon.get("/login").status_code == 200


def test_api_and_media_require_login(anon):
    for path in ("/api/dashboard", "/api/areas", "/api/users", "/media/khong-co.jpg"):
        assert anon.get(path).status_code == 401, path


def test_login_with_wrong_password_fails(anon):
    response = anon.post("/api/auth/login", json={"username": "admin", "password": "sai-mat-khau"})
    assert response.status_code == 401
    main._failed_logins.clear()


def test_login_sets_session_and_logout_clears_it(anon):
    response = anon.post("/api/auth/login", json={"username": "admin", "password": ADMIN_PASSWORD})
    assert response.status_code == 200
    assert "password_hash" not in response.json()
    assert anon.get("/api/auth/me").json()["role"] == "admin"
    assert anon.get("/", follow_redirects=False).status_code == 200
    anon.post("/api/auth/logout")
    assert anon.get("/api/auth/me").status_code == 401


def test_repeated_wrong_passwords_are_rate_limited(anon):
    for _ in range(main.LOGIN_MAX_FAILURES):
        assert anon.post("/api/auth/login", json={"username": "ke_do_mat_khau", "password": "x"}).status_code == 401
    assert anon.post("/api/auth/login", json={"username": "ke_do_mat_khau", "password": "x"}).status_code == 429
    main._failed_logins.clear()


# ------------------------------------------------------------------ phân quyền
def test_staff_can_read_but_not_modify(staff):
    assert staff.get("/api/vehicles").status_code == 200
    assert staff.get("/api/slots").status_code == 200
    assert staff.post("/api/vehicles", json={"plate_number": "30A-000.01", "owner_name": "X"}).status_code == 403
    assert staff.delete("/api/slots/1").status_code == 403
    assert staff.put("/api/areas/1", json={"code": "TEST", "name": "Đổi tên"}).status_code == 403
    assert staff.get("/api/users").status_code == 403


# ------------------------------------------------------------------ quản lý dữ liệu
def test_vehicle_crud_and_validation(admin):
    data = {"plate_number": "29A-123.45", "owner_name": "Nguyễn Văn A", "owner_type": "lecturer"}
    created = admin.post("/api/vehicles", json=data)
    assert created.status_code == 201
    vehicle_id = created.json()["id"]
    assert admin.post("/api/vehicles", json=data).status_code == 409  # biển số trùng
    assert admin.post("/api/vehicles", json={**data, "plate_number": "29A-1", "owner_type": "khac"}).status_code == 422
    updated = admin.put(f"/api/vehicles/{vehicle_id}", json={**data, "color": "Trắng"})
    assert updated.status_code == 200 and updated.json()["color"] == "Trắng"
    assert admin.delete(f"/api/vehicles/{vehicle_id}").status_code == 200
    assert admin.get(f"/api/vehicles/{vehicle_id}").status_code == 404


def test_area_and_slot_validation(admin):
    assert admin.post("/api/areas", json={"code": "X", "name": "X", "near_full_percent": 150}).status_code == 422
    assert admin.post("/api/areas", json={"code": "TEST", "name": "Trùng mã"}).status_code == 409
    bad_polygon = {"area_id": 1, "code": "Z99", "polygon": [[0.1, 0.1], [0.2, 0.2]]}
    assert admin.post("/api/slots", json=bad_polygon).status_code == 422
    assert admin.post("/api/slots", json={**bad_polygon, "area_id": 9999,
                                          "polygon": [[0, 0], [0.1, 0], [0.1, 0.1]]}).status_code == 409
    # xoá khu vực thì camera và vị trí đỗ của khu vực bị xoá theo (không lỗi 500)
    area = admin.post("/api/areas", json={"code": "XOA", "name": "Khu sẽ xoá"}).json()
    camera = admin.post("/api/cameras", json={"area_id": area["id"], "name": "CAM-XOA",
                                              "source_type": "image", "source_url": "khong_co"}).json()
    slot = admin.post("/api/slots", json={"area_id": area["id"], "camera_id": camera["id"], "code": "X01",
                                          "polygon": [[0, 0], [0.1, 0], [0.1, 0.1]]}).json()
    assert admin.delete(f"/api/areas/{area['id']}").status_code == 200
    assert admin.get(f"/api/cameras/{camera['id']}").status_code == 404
    assert admin.get(f"/api/slots/{slot['id']}").status_code == 404


def test_user_management_rules(admin):
    assert admin.post("/api/users", json={"username": "nv1", "full_name": "NV", "role": "staff"}).status_code == 422
    assert admin.post("/api/users", json={"username": "có dấu", "full_name": "NV", "password": "12345678"}).status_code == 422
    me = admin.get("/api/auth/me").json()
    demote = {"username": "admin", "full_name": "Admin", "role": "staff", "is_active": True}
    assert admin.put(f"/api/users/{me['id']}", json=demote).status_code == 400
    assert admin.delete(f"/api/users/{me['id']}").status_code == 400


def test_change_password_flow(admin, anon):
    created = admin.post("/api/users", json={"username": "doi_mk", "full_name": "Đổi MK", "role": "staff",
                                             "password": "mat-khau-cu-1"})
    assert created.status_code == 201
    anon.post("/api/auth/login", json={"username": "doi_mk", "password": "mat-khau-cu-1"})
    assert anon.post("/api/auth/password", json={"current_password": "sai", "new_password": "mat-khau-moi-2"}).status_code == 400
    assert anon.post("/api/auth/password", json={"current_password": "mat-khau-cu-1", "new_password": "ngan"}).status_code == 422
    assert anon.post("/api/auth/password", json={"current_password": "mat-khau-cu-1", "new_password": "mat-khau-moi-2"}).status_code == 200
    assert anon.get("/api/auth/me").status_code == 200  # phiên hiện tại được cấp token mới
    anon.post("/api/auth/logout")
    assert anon.post("/api/auth/login", json={"username": "doi_mk", "password": "mat-khau-cu-1"}).status_code == 401
    assert anon.post("/api/auth/login", json={"username": "doi_mk", "password": "mat-khau-moi-2"}).status_code == 200
    main._failed_logins.clear()
