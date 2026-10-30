import hashlib
import hmac
import secrets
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
    if settings.admin_pin and pin.strip() == settings.admin_pin.strip():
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

