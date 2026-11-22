import asyncio
import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

try:
    from app.database import engine, Base, get_db
    from app.routers.auth import router as auth_router
    from app.routers.machines import router as machines_router
    from app.routers.admin import router as admin_router
    from app.routers.smart_plugs import router as smart_plugs_router
    from app.routers.websocket import router as websocket_router
    from app.routers.bridge import router as bridge_router
    from app.scheduler import check_and_update_overdue_bookings
    from app.telemetry_service import start_telemetry_polling_loop, start_telemetry_pruning_worker
    from app.cloud_sync_service import start_cloud_sync_worker
    from app.config import settings
    from app.security import set_admin_pin, verify_admin_pin
    from app.middleware.auth import require_admin_pin
    from app.schemas import SetupStatusResponse, FirstRunSetupRequest
    from app.models import Machine, User, SmartPlug, Hostel, SystemSetting, Institution, College
except ImportError:
    from .database import engine, Base, get_db
    from .routers.auth import router as auth_router
    from .routers.machines import router as machines_router
    from .routers.admin import router as admin_router
    from .routers.smart_plugs import router as smart_plugs_router
    from .routers.websocket import router as websocket_router
    from .routers.bridge import router as bridge_router
    from .scheduler import check_and_update_overdue_bookings
    from .telemetry_service import start_telemetry_polling_loop, start_telemetry_pruning_worker
    from .cloud_sync_service import start_cloud_sync_worker
    from .config import settings
    from .security import set_admin_pin, verify_admin_pin
    from .middleware.auth import require_admin_pin
    from .schemas import SetupStatusResponse, FirstRunSetupRequest
    from .models import Machine, User, SmartPlug, Hostel, SystemSetting, Institution, College

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Automatically create database tables if they do not exist
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        def migrate_schema_columns(sync_conn):
            try:
                cursor = sync_conn.connection.cursor()
                cursor.execute("PRAGMA table_info(users)")
                columns = [row[1] for row in cursor.fetchall()]
                if columns:
                    for col in ["university", "college", "hostel", "phone", "password_salt"]:
                        if col not in columns:
                            cursor.execute(f"ALTER TABLE users ADD COLUMN {col} VARCHAR")
                    if "status" not in columns:
                        cursor.execute("ALTER TABLE users ADD COLUMN status VARCHAR DEFAULT 'approved'")
                        cursor.execute("UPDATE users SET status = 'approved' WHERE status IS NULL")
                    if "approved_at" not in columns:
                        cursor.execute("ALTER TABLE users ADD COLUMN approved_at TIMESTAMP")

                cursor.execute("PRAGMA table_info(machines)")
                m_columns = [row[1] for row in cursor.fetchall()]
                if m_columns and "hostel_id" not in m_columns:
                    cursor.execute("ALTER TABLE machines ADD COLUMN hostel_id VARCHAR")

                cursor.execute("PRAGMA table_info(hostels)")
                h_columns = [row[1] for row in cursor.fetchall()]
                if h_columns and "college_id" not in h_columns:
                    cursor.execute("ALTER TABLE hostels ADD COLUMN college_id VARCHAR")
            except Exception:
                pass

        await conn.run_sync(migrate_schema_columns)

    from sqlalchemy import select
    try:
        from app.database import async_session
    except ImportError:
        from .database import async_session

    async with async_session() as db:
        # Load system settings from DB if configured
        s_res = await db.execute(select(SystemSetting))
        db_settings = {s.key: s.value for s in s_res.scalars().all()}
        
        if "require_qr_onboarding" in db_settings:
            settings.require_qr_onboarding = db_settings["require_qr_onboarding"].lower() in ["true", "1", "yes"]
        if "timezone" in db_settings:
            settings.timezone = db_settings["timezone"]
        if "default_hostel_id" in db_settings:
            settings.default_hostel_id = db_settings["default_hostel_id"]
        if "edge_bridge_token" in db_settings:
            settings.edge_bridge_token = db_settings["edge_bridge_token"]

    # Launch background workers
    telemetry_task = asyncio.create_task(
        start_telemetry_polling_loop(interval_seconds=min(settings.telemetry_poll_interval, 5))
    )
    pruning_task = asyncio.create_task(
        start_telemetry_pruning_worker(retention_hours=48, interval_seconds=3600)
    )
    cloud_sync_task = asyncio.create_task(
        start_cloud_sync_worker(interval_seconds=15)
    )
    yield
    # Cancel background tasks and dispose connection pool on shutdown
    telemetry_task.cancel()
    pruning_task.cancel()
    cloud_sync_task.cancel()
    await engine.dispose()

app = FastAPI(
    title="WashQueue Hostel Laundry Management API",
    description="Hybrid Edge-Cloud backend with local smart plug telemetry, WebSocket broadcasts, & cloud sync.",
    version="2.0.0",
    lifespan=lifespan
)

# CORS configurations
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(machines_router)
app.include_router(admin_router)
app.include_router(smart_plugs_router)
app.include_router(websocket_router)
app.include_router(bridge_router)

@app.post("/api/scheduler/tick", dependencies=[Depends(require_admin_pin)])
async def run_scheduler_tick(db: AsyncSession = Depends(get_db)):
    """
    Lightweight background scheduler task endpoint.
    Checks for bookings where estimated_end_at <= current_time and
    moves the machine status automatically to 'idle_full'.
    """
    updated_machines = await check_and_update_overdue_bookings(db)
    return {
        "status": "success",
        "checked_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "updated_count": len(updated_machines),
        "updated_machines": updated_machines
    }

@app.get("/api/system/setup-status", response_model=SetupStatusResponse)
async def get_setup_status(db: AsyncSession = Depends(get_db)):
    """Checks whether initial first-run setup is required."""
    from sqlalchemy import select
    try:
        from app.database import init_db_schema
        await init_db_schema()
    except Exception:
        pass

    pin_row = await db.execute(select(SystemSetting).where(SystemSetting.key == "admin_pin_hash"))
    has_pin = pin_row.scalar_one_or_none() is not None or bool(settings.admin_pin)

    hostel_row = await db.execute(select(Hostel))
    has_hostels = hostel_row.scalars().first() is not None

    inst_row = await db.execute(select(Institution))
    has_inst = inst_row.scalars().first() is not None

    setup_required = not (has_pin and has_hostels)
    return SetupStatusResponse(
        setup_required=setup_required,
        has_admin_pin=has_pin,
        has_hostels=has_hostels,
        has_institution=has_inst
    )

@app.post("/api/system/setup")
async def execute_first_run_setup(req: FirstRunSetupRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Executes first-run initialization on a clean database:
    Configures initial Admin PIN hash, primary institution, and first residence hostel.
    """
    from sqlalchemy import select
    import hmac
    token = request.headers.get("X-Setup-Token", "")
    if settings.setup_token:
        if not hmac.compare_digest(token.encode(), settings.setup_token.encode()):
            raise HTTPException(status_code=403, detail="A valid X-Setup-Token is required for first-run setup.")
    elif not request.client or request.client.host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(status_code=403, detail="First-run setup is only allowed from the server itself unless SETUP_TOKEN is configured.")
    if len(req.admin_pin.strip()) < 6:
        raise HTTPException(status_code=400, detail="Admin PIN must be at least 6 characters.")

    pin_row = await db.execute(select(SystemSetting).where(SystemSetting.key == "admin_pin_hash"))
    hostel_row = await db.execute(select(Hostel))
    
    if pin_row.scalar_one_or_none() is not None and hostel_row.scalars().first() is not None:
        raise HTTPException(status_code=400, detail="System is already configured and initialized.")

    # 1. Set Admin PIN
    await set_admin_pin(req.admin_pin, db)

    # 2. Create Institution
    inst_id = req.institution_short.strip().lower() if req.institution_short else req.institution_name.strip().lower().replace(" ", "-")
    inst = Institution(
        id=inst_id,
        name=req.institution_name.strip(),
        short_name=req.institution_short.strip() if req.institution_short else None
    )
    db.add(inst)
    await db.flush()

    # 3. Create Default College/Unit
    col_id = f"{inst_id}-main"
    col = College(
        id=col_id,
        institution_id=inst.id,
        name="Main Campus Academic Division"
    )
    db.add(col)
    await db.flush()

    # 4. Create First Hostel
    hostel_id = req.hostel_code.strip().lower().replace(" ", "-")
    hostel = Hostel(
        id=hostel_id,
        name=req.hostel_name.strip(),
        code=req.hostel_code.strip().upper(),
        college_id=col.id,
        is_active=True
    )
    db.add(hostel)

    # 5. Save System Settings
    tz = req.timezone or "Asia/Kolkata"
    for k, v in [
        ("timezone", tz),
        ("institution_name", req.institution_name.strip()),
        ("default_hostel_id", hostel.id),
        ("require_qr_onboarding", "false")
    ]:
        row = await db.execute(select(SystemSetting).where(SystemSetting.key == k))
        item = row.scalar_one_or_none()
        if item:
            item.value = v
        else:
            db.add(SystemSetting(key=k, value=v))

    settings.timezone = tz
    settings.default_hostel_id = hostel.id
    settings.require_qr_onboarding = False

    await db.commit()
    return {
        "status": "success",
        "message": "First-run setup completed successfully.",
        "institution_id": inst.id,
        "hostel_id": hostel.id,
        "timezone": tz
    }

@app.get("/api/system/settings")
async def get_public_system_settings(db: AsyncSession = Depends(get_db)):
    """Public system settings endpoint returning configured timezone and QR policy."""
    from sqlalchemy import select
    s_res = await db.execute(select(SystemSetting))
    db_settings = {s.key: s.value for s in s_res.scalars().all()}

    tz = db_settings.get("timezone", settings.timezone)
    def_hostel = db_settings.get("default_hostel_id", settings.default_hostel_id)
    qr_policy = db_settings.get("require_qr_onboarding") == "true" if "require_qr_onboarding" in db_settings else settings.require_qr_onboarding
    app_name = db_settings.get("institution_name", "WashQueue")

    return {
        "timezone": tz,
        "app_name": app_name,
        "require_qr_onboarding": qr_policy,
        "default_hostel_id": def_hostel,
        "server_time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

@app.get("/")
async def root():
    return {
        "app": "Hostel Laundry Management API",
        "status": "healthy",
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }

