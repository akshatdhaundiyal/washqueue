from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.database import get_db
    from app.security import verify_admin_pin
except ImportError:
    from ..database import get_db
    from ..security import verify_admin_pin

async def require_admin_pin(
    x_admin_pin: str = Header(None, alias="X-Admin-PIN"),
    db: AsyncSession = Depends(get_db)
):
    """
    FastAPI Security Dependency that verifies the Admin PIN header against
    the database-backed salted hash.
    """
    if not x_admin_pin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Missing Admin PIN header."
        )

    is_valid = await verify_admin_pin(x_admin_pin, db)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access Denied: Invalid Admin PIN."
        )
    return True
