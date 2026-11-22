import hashlib
import hmac
import secrets
import time
from typing import Optional, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.models import SystemSetting
    from app.config import settings
except ImportError:
    from .models import SystemSetting
    from .config import settings

PBKDF2_ITERATIONS = 100_000

TOKEN_TTL_SECONDS = 7 * 24 * 3600
_FAIL_LIMIT, _FAIL_WINDOW = 10, 300
_failures: dict = {}

def is_rate_limited(key: str) -> bool:
    """True if `key` (e.g. client IP) has too many recent failed credential checks."""
    now = time.time()
    recent = [t for t in _failures.get(key, []) if now - t < _FAIL_WINDOW]
    _failures[key] = recent
    return len(recent) >= _FAIL_LIMIT

def record_failure(key: str) -> None:
    _failures.setdefault(key, []).append(time.time())

def create_user_token(user_id) -> str:
    """Signed, expiring resident session token: '<user_id>.<expiry>.<sig>'."""
    payload = f"{user_id}.{int(time.time()) + TOKEN_TTL_SECONDS}"
    sig = hmac.new(f"session:{settings.secret_key}".encode(), payload.encode(), "sha256").hexdigest()
    return f"{payload}.{sig}"

def verify_user_token(token: str) -> Optional[str]:
    """Returns the user id string if the token is valid and unexpired, else None."""
    parts = (token or "").split(".")
    if len(parts) != 3 or not parts[1].isdigit() or int(parts[1]) < time.time():
        return None
    expected = hmac.new(f"session:{settings.secret_key}".encode(), f"{parts[0]}.{parts[1]}".encode(), "sha256").hexdigest()
    return parts[0] if hmac.compare_digest(parts[2], expected) else None

def hash_credential(secret: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """
    Hashes a password or PIN using PBKDF2-HMAC-SHA256 with 100,000 iterations
    and a cryptographically secure random salt.
    """
    if not salt:
        salt = secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS
    )
    return derived.hex(), salt

def verify_credential(secret: str, salt: str, expected_hash: str) -> bool:
    """Verifies a credential against an expected hash in constant time."""
    if not secret or not salt or not expected_hash:
        return False
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        salt.encode("utf-8"),
        PBKDF2_ITERATIONS
    )
    return hmac.compare_digest(derived.hex(), expected_hash)

async def verify_admin_pin(pin: str, db: AsyncSession) -> bool:
    """
    Verifies the Operator Admin PIN against the database system_settings table.
    Falls back to settings.admin_pin if env override is present.
    """
    if not pin or not isinstance(pin, str):
        return False

    # Check environment override if explicitly configured
    if settings.admin_pin and hmac.compare_digest(pin.strip().encode(), settings.admin_pin.strip().encode()):
        return True

    # Check database system_settings
    h_res = await db.execute(select(SystemSetting).where(SystemSetting.key == "admin_pin_hash"))
    s_res = await db.execute(select(SystemSetting).where(SystemSetting.key == "admin_pin_salt"))
    
    h_row = h_res.scalar_one_or_none()
    s_row = s_res.scalar_one_or_none()

    if h_row and s_row:
        return verify_credential(pin.strip(), s_row.value, h_row.value)

    return False

async def set_admin_pin(pin: str, db: AsyncSession):
    """Saves a newly configured Admin PIN to system_settings as a salted hash."""
    clean_pin = pin.strip()
    hashed, salt = hash_credential(clean_pin)

    for k, v in [("admin_pin_hash", hashed), ("admin_pin_salt", salt)]:
        row = await db.execute(select(SystemSetting).where(SystemSetting.key == k))
        item = row.scalar_one_or_none()
        if item:
            item.value = v
        else:
            db.add(SystemSetting(key=k, value=v))
    await db.commit()

