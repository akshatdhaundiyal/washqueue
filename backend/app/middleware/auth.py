from fastapi import Header, HTTPException, Request, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.database import get_db
    from app.security import verify_admin_pin, verify_user_token, is_rate_limited, record_failure
except ImportError:
    from ..database import get_db
    from ..security import verify_admin_pin, verify_user_token, is_rate_limited, record_failure

async def require_admin_pin(
    request: Request,
    x_admin_pin: str = Header(None, alias="X-Admin-PIN"),
    db: AsyncSession = Depends(get_db)
):
    """
    FastAPI Security Dependency that verifies the Admin PIN header against
    the database-backed salted hash. Repeated failures from one IP are throttled.
    """
    ip = request.client.host if request.client else "unknown"
    if is_rate_limited(f"pin:{ip}"):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many failed attempts. Try again later.")

    if not x_admin_pin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Missing Admin PIN header."
        )

    is_valid = await verify_admin_pin(x_admin_pin, db)
    if not is_valid:
        record_failure(f"pin:{ip}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Invalid Admin PIN."
        )
    return True

def _token_user_id(authorization: str | None) -> str | None:
    if authorization and authorization.lower().startswith("bearer "):
        return verify_user_token(authorization[7:].strip())
    return None

async def current_user_id(authorization: str = Header(None)) -> str:
    """Resolves the signed-in resident from 'Authorization: Bearer <token>'."""
    uid = _token_user_id(authorization)
    if not uid:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required.")
    return uid

async def optional_admin(
    x_admin_pin: str = Header(None, alias="X-Admin-PIN"),
    db: AsyncSession = Depends(get_db)
) -> bool:
    """True when a valid admin PIN header is present; never raises (does not count toward throttling)."""
    return bool(x_admin_pin) and await verify_admin_pin(x_admin_pin, db)
