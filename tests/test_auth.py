"""Kiểm thử đơn vị băm mật khẩu và token phiên đăng nhập (app/auth.py)."""
import base64
import time

from app import auth
from app.database import SessionLocal
from app.models import User


def test_hash_password_uses_random_salt_and_verifies():
    first, second = auth.hash_password("matkhau-123"), auth.hash_password("matkhau-123")
    assert first != second  # salt khác nhau
    assert auth.verify_password("matkhau-123", first)
    assert not auth.verify_password("sai-mat-khau", first)
    assert not auth.verify_password("bat-ky", "chuoi-khong-hop-le")


def _new_user(db, username, active=True):
    user = User(username=username, full_name=username, role="staff", is_active=active,
                password_hash=auth.hash_password("matkhau-ban-dau"))
    db.add(user)
    db.commit()
    return user


def test_token_round_trip_and_tampering():
    with SessionLocal() as db:
        user = _new_user(db, "token_user")
    token = auth.make_token(user)
    assert auth.user_from_token(token).id == user.id
    user_id, expires, signature = base64.urlsafe_b64decode(token).decode().split(":")
    forged = base64.urlsafe_b64encode(f"{user_id}:{int(expires) + 999999}:{signature}".encode()).decode()
    assert auth.user_from_token(forged) is None
    assert auth.user_from_token("khong-phai-token") is None
    assert auth.user_from_token(None) is None


def test_expired_token_is_rejected(monkeypatch):
    with SessionLocal() as db:
        user = _new_user(db, "expire_user")
    token = auth.make_token(user)
    monkeypatch.setattr(time, "time", lambda: 10 ** 12)
    assert auth.user_from_token(token) is None


def test_password_change_and_lock_invalidate_token():
    with SessionLocal() as db:
        user = _new_user(db, "change_user")
        token = auth.make_token(user)
        user.password_hash = auth.hash_password("mat-khau-moi")
        db.commit()
        assert auth.user_from_token(token) is None

        token = auth.make_token(user)
        user.is_active = False
        db.commit()
        assert auth.user_from_token(token) is None
