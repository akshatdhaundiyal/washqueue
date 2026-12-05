from datetime import datetime, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List, Optional

from app.database import get_db
from app.middleware.auth import require_admin_pin, optional_admin
from app.security import is_rate_limited, record_failure
from app.config import settings
from app.qr_service import generate_registration_token, verify_registration_token, get_lan_ip
from app.models import Hostel, SystemSetting, Institution, College
from app.security import verify_admin_pin as check_admin_pin
from app.schemas import (
    PinVerifyRequest, ResetPasswordRequest, UserResponse, AdminMachineDetailResponse,
    AdminBookingResponse, AdminQueueResponse, SmartPlugResponse, TelemetryReadingResponse,
    SystemSettingsResponse, SystemSettingsUpdateRequest,
    OnboardingQrResponse, VerifyQrRequest,
    HostelResponse, HostelCreate, HostelUpdate,
    InstitutionResponse, InstitutionCreate, CollegeResponse, CollegeCreate
)
from app.repositories import (
    MachineRepository, BookingRepository, QueueRepository,
    UserRepository, SmartPlugRepository, TelemetryRepository
)
from app.routers.bridge import EdgeBridgeManager

router = APIRouter(prefix="/api/admin", tags=["admin"])

@router.post("/verify-pin")
async def verify_admin_pin(req: PinVerifyRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Verifies the Admin PIN against the database-backed salted hash."""
    key = f"pin:{request.client.host if request.client else 'unknown'}"
    if is_rate_limited(key):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many failed attempts. Try again later.")
    is_valid = await check_admin_pin(req.pin, db)
    if is_valid:
        return {"status": "success", "valid": True, "message": "Admin PIN authenticated successfully."}
    record_failure(key)
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid Admin PIN."
    )

@router.get("/machines", response_model=List[AdminMachineDetailResponse], dependencies=[Depends(require_admin_pin)])
async def get_admin_machines(hostel_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    """
    Detailed machine list for Admins only.
    Resolves and exposes exact student identities (name & email) holding active bookings or in queue.
    """
    machines = await MachineRepository.get_all(db, hostel_id=hostel_id)
    response = []

    target_hostel = hostel_id
    if not target_hostel:
        target_hostel = settings.default_hostel_id
    if not target_hostel:
        first_h = (await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).limit(1))).scalars().first()
        target_hostel = first_h.id if first_h else "default"

    cached_snap = EdgeBridgeManager.get_cached_snapshot(target_hostel) if target_hostel else None
    is_edge_online = EdgeBridgeManager.is_connected(target_hostel) if target_hostel else False
    last_synced = cached_snap.get("updated_at") if cached_snap else None

    for machine in machines:
        active_booking = await BookingRepository.get_active_booking(db, machine.id)
        queue = await QueueRepository.get_active_queue(db, machine.id)
        plug = await SmartPlugRepository.get_by_machine_id(db, machine.id)

        # 1. Resolve Active Booking user details
        booking_data = None
        if active_booking:
            user = await UserRepository.get_by_id(db, active_booking.user_id)
            user_name = user.name if user else f"Student ({str(active_booking.user_id)[:6]})"
            user_email = user.email if user else None

            booking_data = AdminBookingResponse(
                id=active_booking.id,
                machine_id=active_booking.machine_id,
                user_id=active_booking.user_id,
                started_at=active_booking.started_at,
                estimated_end_at=active_booking.estimated_end_at,
                cleared_at=active_booking.cleared_at,
                user_name=user_name,
                user_email=user_email,
                room_number=user.room_number if user else None
            )

        # 2. Resolve Queue user details
        queue_data = []
        for q in queue:
            user = await UserRepository.get_by_id(db, q.user_id)
            user_name = user.name if user else f"Student ({str(q.user_id)[:6]})"
            user_email = user.email if user else None

            queue_data.append(
                AdminQueueResponse(
                    id=q.id,
                    machine_id=q.machine_id,
                    user_id=q.user_id,
                    joined_at=q.joined_at,
                    position=q.position,
                    status=q.status,
                    user_name=user_name,
                    user_email=user_email,
                    room_number=user.room_number if user else None
                )
            )

        # 3. Resolve Smart Plug and Latest Telemetry
        plug_data = SmartPlugResponse.model_validate(plug) if plug else None
        latest_telemetry_data = None
        if plug:
            latest_reading = await TelemetryRepository.get_latest_for_plug(db, plug.id)
            if latest_reading:
                latest_telemetry_data = TelemetryReadingResponse.model_validate(latest_reading)

        response.append(
            AdminMachineDetailResponse(
                id=machine.id,
                name=machine.name,
                status=machine.status,
                hostel_id=machine.hostel_id or target_hostel,
                active_booking=booking_data,
                queue=queue_data,
                smart_plug=plug_data,
                latest_telemetry=latest_telemetry_data,
                edge_connected=is_edge_online,
                last_synced_at=last_synced
            )
        )

    return response

@router.post("/machines/{machine_id}/force-clear", dependencies=[Depends(require_admin_pin)])
async def force_clear_machine(machine_id: UUID, db: AsyncSession = Depends(get_db)):
    """Admin override: clears the active booking regardless of who holds it."""
    from app.routers.machines import clear_machine
    await clear_machine(machine_id, db=db, authorization=None, is_admin=True)
    return {"status": "success", "message": "Machine cleared by admin."}

@router.get("/users", response_model=List[UserResponse], dependencies=[Depends(require_admin_pin)])
async def get_all_users(db: AsyncSession = Depends(get_db)):
    """List all registered users (Admin only)."""
    users = await UserRepository.get_all(db)
    return [UserResponse.model_validate(u) for u in users]

@router.post("/users/{user_id}/reset-password", dependencies=[Depends(require_admin_pin)])
async def reset_resident_password(user_id: UUID, req: ResetPasswordRequest, db: AsyncSession = Depends(get_db)):
    """Admin sets a new password for a resident who forgot theirs."""
    from app.routers.auth import make_password_hash
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    user = await UserRepository.get_by_id(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Resident not found.")
    if user.is_admin or user.role == "admin":
        raise HTTPException(status_code=403, detail="Administrator accounts cannot be reset here.")
    user.hashed_password = make_password_hash(req.new_password)
    await db.commit()
    return {"status": "success", "message": f"Password reset for {user.name} (Room {user.room_number})."}

@router.get("/usage-stats", dependencies=[Depends(require_admin_pin)])
async def get_usage_stats(db: AsyncSession = Depends(get_db)):
    """Get system-wide laundry usage and telemetry statistics (Admin only)."""
    machines = await MachineRepository.get_all(db)
    plugs = await SmartPlugRepository.get_all(db)
    
    total_machines = len(machines)
    online_plugs = sum(1 for p in plugs if p.is_online)
    in_use_count = sum(1 for m in machines if m.status == "in_use")
    idle_full_count = sum(1 for m in machines if m.status == "idle_full")
    available_count = sum(1 for m in machines if m.status == "available")

    return {
        "total_machines": total_machines,
        "online_plugs": online_plugs,
        "status_breakdown": {
            "available": available_count,
            "in_use": in_use_count,
            "idle_full": idle_full_count
        }
    }

# ==========================================
# Database Portal Endpoints (Local & Cloud)
# ==========================================

class DatabaseQueryRequest(BaseModel):
    target: str = "local"
    query: str

@router.get("/database/status", dependencies=[Depends(require_admin_pin)])
async def get_database_status(target: str = "local"):
    """
    Returns connection health and table listing with row counts
    for the specified target ('local' or 'cloud').
    """
    from app.database_portal_service import DatabasePortalService

    return await DatabasePortalService.get_status(target)

@router.get("/database/table-data", dependencies=[Depends(require_admin_pin)])
async def get_database_table_data(
    target: str = "local",
    table_name: str = "machines",
    limit: int = 50,
    offset: int = 0
):
    """
    Returns schema columns and paginated row records for a given table.
    """
    from app.database_portal_service import DatabasePortalService

    try:
        return await DatabasePortalService.get_table_data(
            target=target,
            table_name=table_name,
            limit=limit,
            offset=offset
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/database/query", dependencies=[Depends(require_admin_pin)])
async def execute_database_query(req: DatabaseQueryRequest):
    """
    Executes a read-only SQL query against either Local (SQLite) or Cloud (PostgreSQL).
    """
    from app.database_portal_service import DatabasePortalService

    try:
        return await DatabasePortalService.execute_query(
            target=req.target,
            query_str=req.query
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# ==========================================
# System Settings, Timezone & Hostel Endpoints
# ==========================================

@router.get("/settings", response_model=SystemSettingsResponse)
async def get_admin_system_settings(db: AsyncSession = Depends(get_db), is_admin: bool = Depends(optional_admin)):
    """Retrieve system timezone, QR onboarding policy, edge status, and clock settings.
    The edge bridge token and connected-edge details are only included for a valid admin PIN."""
    h_res = await db.execute(select(Hostel).where(Hostel.is_active.is_(True)))
    hostels_count = len(h_res.scalars().all())
    connected = EdgeBridgeManager.get_connected_edges_summary()

    # Load all settings from DB
    s_res = await db.execute(select(SystemSetting))
    db_settings = {s.key: s.value for s in s_res.scalars().all()}

    tz = db_settings.get("timezone", settings.timezone)
    qr_onboarding = db_settings.get("require_qr_onboarding") == "true" if "require_qr_onboarding" in db_settings else settings.require_qr_onboarding
    default_hostel = db_settings.get("default_hostel_id", settings.default_hostel_id)
    inst_name = db_settings.get("institution_name")
    inst_logo = db_settings.get("institution_logo")
    hostel_logo = db_settings.get("hostel_logo")

    return SystemSettingsResponse(
        timezone=tz,
        default_timezone="Asia/Kolkata",
        server_time_utc=datetime.now(timezone.utc),
        require_qr_onboarding=qr_onboarding,
        edge_bridge_token=settings.edge_bridge_token if is_admin else None,
        default_hostel_id=default_hostel,
        active_hostels_count=hostels_count,
        connected_edges=connected if is_admin else [],
        institution_name=inst_name,
        institution_logo=inst_logo,
        hostel_logo=hostel_logo
    )

@router.post("/settings", dependencies=[Depends(require_admin_pin)])
async def update_admin_system_settings(req: SystemSettingsUpdateRequest, db: AsyncSession = Depends(get_db)):
    """Update system settings: timezone, QR onboarding toggle, default hostel, branding."""
    async def set_setting(k: str, v: Optional[str]):
        if v is None:
            return
        row = await db.execute(select(SystemSetting).where(SystemSetting.key == k))
        item = row.scalar_one_or_none()
        if item:
            item.value = v
        else:
            db.add(SystemSetting(key=k, value=v))

    if req.timezone:
        try:
            import zoneinfo
            zoneinfo.ZoneInfo(req.timezone)
            settings.timezone = req.timezone
            await set_setting("timezone", req.timezone)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid IANA timezone identifier: '{req.timezone}'"
            )

    if req.require_qr_onboarding is not None:
        settings.require_qr_onboarding = req.require_qr_onboarding
        val_str = "true" if req.require_qr_onboarding else "false"
        await set_setting("require_qr_onboarding", val_str)

    if req.default_hostel_id:
        settings.default_hostel_id = req.default_hostel_id
        await set_setting("default_hostel_id", req.default_hostel_id)

    if req.institution_name is not None:
        await set_setting("institution_name", req.institution_name)

    if req.institution_logo is not None:
        await set_setting("institution_logo", req.institution_logo)

    if req.hostel_logo is not None:
        await set_setting("hostel_logo", req.hostel_logo)

    await db.commit()
    return {
        "status": "success",
        "timezone": settings.timezone,
        "require_qr_onboarding": settings.require_qr_onboarding,
        "default_hostel_id": settings.default_hostel_id,
        "institution_name": req.institution_name,
        "message": "System settings updated successfully in database."
    }

# ==========================================
# Hostel Administration Endpoints
# ==========================================

@router.get("/hostels", response_model=List[HostelResponse], dependencies=[Depends(require_admin_pin)])
async def get_all_hostels_admin(db: AsyncSession = Depends(get_db)):
    """List all registered hostels (Admin only)."""
    res = await db.execute(select(Hostel).order_by(Hostel.name))
    return [HostelResponse.model_validate(h) for h in res.scalars().all()]

@router.post("/hostels", response_model=HostelResponse, dependencies=[Depends(require_admin_pin)])
async def create_hostel(req: HostelCreate, db: AsyncSession = Depends(get_db)):
    """Creates a new hostel (e.g. Block C, Girls Hostel)."""
    hostel_id = req.id.strip().lower().replace(" ", "-") if req.id else req.name.strip().lower().replace(" ", "-")
    # Check duplicate
    existing = await db.execute(select(Hostel).where(Hostel.id == hostel_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Hostel with ID '{hostel_id}' already exists.")

    new_hostel = Hostel(
        id=hostel_id,
        name=req.name.strip(),
        code=req.code.strip().upper(),
        description=req.description.strip() if req.description else None,
        is_active=req.is_active if req.is_active is not None else True
    )
    db.add(new_hostel)
    await db.commit()
    await db.refresh(new_hostel)
    return HostelResponse.model_validate(new_hostel)

@router.put("/hostels/{id}", response_model=HostelResponse, dependencies=[Depends(require_admin_pin)])
async def update_hostel(id: str, req: HostelUpdate, db: AsyncSession = Depends(get_db)):
    """Updates an existing hostel's properties."""
    h_q = await db.execute(select(Hostel).where(Hostel.id == id))
    hostel = h_q.scalar_one_or_none()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found.")

    if req.name is not None:
        hostel.name = req.name.strip()
    if req.code is not None:
        hostel.code = req.code.strip().upper()
    if req.description is not None:
        hostel.description = req.description.strip()
    if req.is_active is not None:
        hostel.is_active = req.is_active

    await db.commit()
    await db.refresh(hostel)
    return HostelResponse.model_validate(hostel)

@router.delete("/hostels/{id}", dependencies=[Depends(require_admin_pin)])
async def delete_hostel(id: str, db: AsyncSession = Depends(get_db)):
    """Deletes a hostel and unlinks its machines."""
    h_q = await db.execute(select(Hostel).where(Hostel.id == id))
    hostel = h_q.scalar_one_or_none()
    if not hostel:
        raise HTTPException(status_code=404, detail="Hostel not found.")

    await db.delete(hostel)
    await db.commit()
    return {"status": "success", "message": f"Hostel '{hostel.name}' deleted successfully."}

# ==========================================
# 1-Minute Rotating Onboarding QR Endpoints
# ==========================================

@router.get("/onboarding-qr", response_model=OnboardingQrResponse, dependencies=[Depends(require_admin_pin)])
async def get_onboarding_qr(hostel_id: Optional[str] = None, base_url: str = None, db: AsyncSession = Depends(get_db)):
    """
    Generates a 60-second rotating cryptographic registration token.
    Used for front-desk kiosk screens and admin QR stations.
    """
    target_hid = hostel_id
    if not target_hid:
        target_hid = settings.default_hostel_id
    if not target_hid:
        first_h = (await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).limit(1))).scalars().first()
        target_hid = first_h.id if first_h else "default"

    lan_ip = get_lan_ip()
    token_data = generate_registration_token(hostel_id=target_hid, ttl_seconds=60)
    
    # Base URL defaults to detected LAN IP on current host port
    resolved_base = base_url.rstrip("/") if base_url else f"http://{lan_ip}:3000"
    reg_url = f"{resolved_base}/login?mode=register&token={token_data['token']}&hostel={target_hid}"

    return OnboardingQrResponse(
        token=token_data["token"],
        hostel_id=target_hid,
        ttl_seconds=60,
        expires_at=token_data["expires_at"],
        lan_ip=lan_ip,
        default_url=reg_url
    )

@router.post("/onboarding-qr/verify")
async def verify_onboarding_qr(req: VerifyQrRequest):
    """
    Validates a registration token.
    Publicly accessible so student's browser can verify token when opening QR link.
    """
    result = verify_registration_token(req.token, max_age_seconds=360)
    if not result["valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result.get("error", "Invalid or expired registration QR token.")
        )
    return {
        "status": "valid",
        "hostel_id": result.get("hostel_id"),
        "remaining_seconds": result.get("remaining_seconds", 300),
        "message": "Token verified. Registration unlocked."
    }

# ==========================================
# Campus Directory Administration Endpoints
# ==========================================

@router.get("/institutions", response_model=List[InstitutionResponse], dependencies=[Depends(require_admin_pin)])
async def get_all_institutions(db: AsyncSession = Depends(get_db)):
    res = await db.execute(select(Institution).order_by(Institution.name))
    return [InstitutionResponse.model_validate(i) for i in res.scalars().all()]

@router.post("/institutions", response_model=InstitutionResponse, dependencies=[Depends(require_admin_pin)])
async def create_institution(req: InstitutionCreate, db: AsyncSession = Depends(get_db)):
    inst_id = req.id.strip().lower().replace(" ", "-") if req.id else req.name.strip().lower().replace(" ", "-")
    existing = await db.execute(select(Institution).where(Institution.id == inst_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Institution '{inst_id}' already exists.")

    inst = Institution(
        id=inst_id,
        name=req.name.strip(),
        short_name=req.short_name.strip() if req.short_name else None
    )
    db.add(inst)
    await db.commit()
    await db.refresh(inst)
    return InstitutionResponse.model_validate(inst)

@router.get("/colleges", response_model=List[CollegeResponse], dependencies=[Depends(require_admin_pin)])
async def get_all_colleges(institution_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    stmt = select(College).order_by(College.name)
    if institution_id:
        stmt = stmt.where(College.institution_id == institution_id)
    res = await db.execute(stmt)
    return [CollegeResponse.model_validate(c) for c in res.scalars().all()]

@router.post("/colleges", response_model=CollegeResponse, dependencies=[Depends(require_admin_pin)])
async def create_college(req: CollegeCreate, db: AsyncSession = Depends(get_db)):
    col_id = req.id.strip().lower().replace(" ", "-") if req.id else req.name.strip().lower().replace(" ", "-")
    existing = await db.execute(select(College).where(College.id == col_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"College '{col_id}' already exists.")

    col = College(
        id=col_id,
        institution_id=req.institution_id.strip(),
        name=req.name.strip()
    )
    db.add(col)
    await db.commit()
    await db.refresh(col)
    return CollegeResponse.model_validate(col)

@router.get("/pending-registrations", response_model=List[UserResponse], dependencies=[Depends(require_admin_pin)])
async def get_pending_registrations(db: AsyncSession = Depends(get_db)):
    """
    Returns list of all new student registration requests awaiting operator approval.
    """
    pending = await UserRepository.get_pending_registrations(db)
    return [UserResponse.model_validate(u) for u in pending]

@router.post("/registrations/{user_id}/approve", response_model=UserResponse, dependencies=[Depends(require_admin_pin)])
async def approve_resident_registration(user_id: UUID, db: AsyncSession = Depends(get_db)):
    """
    Approves a resident's registration request, enabling immediate login.
    """
    user = await UserRepository.approve_registration(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student registration request not found."
        )
    return UserResponse.model_validate(user)

@router.post("/registrations/{user_id}/reject", dependencies=[Depends(require_admin_pin)])
async def reject_resident_registration(user_id: UUID, db: AsyncSession = Depends(get_db)):
    """
    Rejects a resident's registration request.
    """
    user = await UserRepository.reject_registration(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student registration request not found."
        )
    return {
        "status": "success",
        "message": f"Registration request for {user.name} (Room {user.room_number}) has been rejected."
    }




