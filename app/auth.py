"""Đăng nhập & phân quyền.

- Mật khẩu băm bằng PBKDF2-SHA256 (thư viện chuẩn hashlib), có salt riêng.
- Phiên đăng nhập: cookie HttpOnly chứa token ký HMAC "user_id:hạn dùng".
  Khoá ký gồm khoá bí mật của hệ thống + mã băm mật khẩu hiện tại của người dùng,
  nên khi đổi mật khẩu mọi phiên cũ tự mất hiệu lực.
"""
import base64
import hashlib
import hmac
import os
import secrets
import time

from .config import BASE_DIR
from .database import SessionLocal
from .models import User

COOKIE_NAME = "tlu_session"
SESSION_HOURS = 12
PBKDF2_ROUNDS = 240_000
SECRET_FILE = BASE_DIR / "data" / "secret_key.txt"
_secret: bytes | None = None


def secret_key() -> bytes:
    global _secret
    if _secret is None:
        value = os.getenv("TLU_SECRET_KEY")
        if not value:
            if not SECRET_FILE.is_file():
                SECRET_FILE.parent.mkdir(parents=True, exist_ok=True)
                SECRET_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
            value = SECRET_FILE.read_text(encoding="utf-8").strip()
        _secret = value.encode()
    return _secret


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PBKDF2_ROUNDS)
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, rounds, salt, expected = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(rounds))
    return hmac.compare_digest(digest.hex(), expected)


def _sign(payload: str, password_hash: str) -> str:
    return hmac.new(secret_key() + password_hash.encode(), payload.encode(), hashlib.sha256).hexdigest()


def make_token(user: User) -> str:
    payload = f"{user.id}:{int(time.time()) + SESSION_HOURS * 3600}"
    raw = f"{payload}:{_sign(payload, user.password_hash)}"
    return base64.urlsafe_b64encode(raw.encode()).decode()


def user_from_token(token: str | None) -> User | None:
    """Trả về người dùng còn hoạt động nếu token hợp lệ, ngược lại None."""
    if not token:
        return None
    try:
        user_id, expires, signature = base64.urlsafe_b64decode(token.encode()).decode().split(":")
        if int(expires) < time.time():
            return None
    except (ValueError, UnicodeDecodeError):
        return None
    with SessionLocal() as db:
        user = db.get(User, int(user_id))
        if user is None or not user.is_active:
            return None
        if not hmac.compare_digest(signature, _sign(f"{user_id}:{expires}", user.password_hash)):
            return None
        return user
