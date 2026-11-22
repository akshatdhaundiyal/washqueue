import datetime
import hashlib
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete

try:
    from app.database import get_db
    from app.models import User, Queue, Hostel, SystemSetting, Institution, College
    from app.schemas import (
        StudentRegisterRequest, StudentLoginRequest, UserResponse, HostelResponse,
        CampusDirectoryResponse, CampusInstitutionItem, CampusCollegeItem, CampusHostelItem
    )
    from app.config import settings
    from app.security import hash_credential, verify_credential, create_user_token, is_rate_limited, record_failure
    from app.middleware.auth import current_user_id
except ImportError:
    from ..database import get_db
    from ..models import User, Queue, Hostel, SystemSetting, Institution, College
    from ..schemas import (
        StudentRegisterRequest, StudentLoginRequest, UserResponse, HostelResponse,
        CampusDirectoryResponse, CampusInstitutionItem, CampusCollegeItem, CampusHostelItem
    )
    from ..config import settings
    from ..security import hash_credential, verify_credential, create_user_token, is_rate_limited, record_failure
    from ..middleware.auth import current_user_id

router = APIRouter(prefix="/api/auth", tags=["auth"])

def make_password_hash(password: str) -> str:
    """Generates a PBKDF2-HMAC-SHA256 salted password hash."""
    h, salt = hash_credential(password)
    return f"pbkdf2:{salt}:{h}"

def check_user_password(password: str, stored_hash: str) -> bool:
    """Verifies password against stored PBKDF2 hash with legacy SHA256 fallback."""
    if not stored_hash:
        return False
    if stored_hash.startswith("pbkdf2:"):
        parts = stored_hash.split(":")
        if len(parts) == 3:
            return verify_credential(password, parts[1], parts[2])
    # Legacy fallback for existing seeded entries
    legacy = hashlib.sha256((password + "washqueue_salt_2026").encode("utf-8")).hexdigest()
    import hmac
    return hmac.compare_digest(legacy, stored_hash)

def with_token(user: User) -> UserResponse:
    resp = UserResponse.model_validate(user)
    resp.token = create_user_token(user.id)
    return resp

@router.get("/campus-directory", response_model=CampusDirectoryResponse)
async def get_campus_directory(db: AsyncSession = Depends(get_db)):
    """
    Returns the complete dynamic campus hierarchy from the database:
    Institutions -> Colleges -> Hostels.
    """
    inst_res = await db.execute(select(Institution).order_by(Institution.name))
    institutions = inst_res.scalars().all()

    items = []
    for inst in institutions:
        col_res = await db.execute(select(College).where(College.institution_id == inst.id).order_by(College.name))
        colleges = col_res.scalars().all()

        col_items = []
        for col in colleges:
            h_res = await db.execute(select(Hostel).where(Hostel.college_id == col.id, Hostel.is_active.is_(True)).order_by(Hostel.name))
            hostels = h_res.scalars().all()
            col_items.append(CampusCollegeItem(
                id=col.id,
                name=col.name,
                hostels=[CampusHostelItem(id=h.id, name=h.name, code=h.code) for h in hostels]
            ))

        items.append(CampusInstitutionItem(
            id=inst.id,
            name=inst.name,
            short_name=inst.short_name,
            colleges=col_items
        ))

    # If institutions table is empty, build a fallback hierarchy from available hostels
    if not items:
        h_res = await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).order_by(Hostel.name))
        active_hostels = h_res.scalars().all()
        if active_hostels:
            items.append(CampusInstitutionItem(
                id="default",
                name="Campus Residence",
                colleges=[CampusCollegeItem(
                    id="default-col",
                    name="Residential Enclave",
                    hostels=[CampusHostelItem(id=h.id, name=h.name, code=h.code) for h in active_hostels]
                )]
            ))

    return CampusDirectoryResponse(institutions=items)

@router.get("/hostels", response_model=list[HostelResponse])
async def get_active_hostels(db: AsyncSession = Depends(get_db)):
    """Public list of active hostels for sign-up and sign-in dropdowns."""
    res = await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).order_by(Hostel.name))
    hostels = res.scalars().all()
    return [HostelResponse.model_validate(h) for h in hostels]

@router.get("/branding")
async def get_public_branding(db: AsyncSession = Depends(get_db)):
    """Public branding endpoint providing database-configured organization name and logos."""
    s_res = await db.execute(select(SystemSetting))
    db_settings = {s.key: s.value for s in s_res.scalars().all()}
    return {
        "institution_name": db_settings.get("institution_name", "WashQueue"),
        "institution_logo": db_settings.get("institution_logo", ""),
        "hostel_logo": db_settings.get("hostel_logo", ""),
        "timezone": db_settings.get("timezone", settings.timezone)
    }

@router.get("/registration-policy")
async def get_registration_policy(db: AsyncSession = Depends(get_db)):
    """Returns whether physical QR onboarding is currently enforced."""
    s_res = await db.execute(select(SystemSetting).where(SystemSetting.key == "require_qr_onboarding"))
    row = s_res.scalar_one_or_none()
    is_required = (row.value == "true") if row else settings.require_qr_onboarding

    # Dynamic default hostel
    def_hostel = settings.default_hostel_id
    if not def_hostel:
        h_res = await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).limit(1))
        first_h = h_res.scalars().first()
        def_hostel = first_h.id if first_h else None

    return {
        "require_qr_onboarding": is_required,
        "default_hostel_id": def_hostel
    }

@router.post("/register", response_model=UserResponse)
async def register_student(req: StudentRegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Registers a new student resident with Name, Hostel, Room Number, and Password.
    When require_qr_onboarding is OFF (default), QR token is not required.
    Accounts are auto-approved immediately for instant access.
    """
    clean_name = req.name.strip()
    clean_room = req.room_number.strip().upper()

    if not clean_name or not clean_room or not req.password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Name, Room Number, and Password are all required."
        )

    # 1. Resolve Assigned Hostel Name
    assigned_hostel = None
    if req.hostel_id:
        h_q = await db.execute(select(Hostel).where(Hostel.id == req.hostel_id))
        h_obj = h_q.scalar_one_or_none()
        if h_obj:
            assigned_hostel = h_obj.name
    if not assigned_hostel and req.hostel:
        assigned_hostel = req.hostel.strip()

    # 2. Check QR Token Requirement
    if settings.require_qr_onboarding:
        if not req.registration_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Physical desk QR code verification is required by hostel administration."
            )
        try:
            from app.qr_service import verify_registration_token
        except ImportError:
            from ..qr_service import verify_registration_token

        token_check = verify_registration_token(req.registration_token, max_age_seconds=360)
        if not token_check["valid"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=token_check.get("error", "Invalid or expired registration QR code. Please scan the live hostel display again.")
            )
        if not assigned_hostel:
            token_h = token_check.get("hostel_id")
            if token_h:
                h_obj = (await db.execute(select(Hostel).where(Hostel.id == token_h))).scalar_one_or_none()
                assigned_hostel = h_obj.name if h_obj else token_h

    if not assigned_hostel:
        first_h = (await db.execute(select(Hostel).where(Hostel.is_active.is_(True)).order_by(Hostel.name).limit(1))).scalars().first()
        if not first_h:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No active residences or hostels configured. Please contact the administrator."
            )
        assigned_hostel = first_h.name

    hashed = make_password_hash(req.password)

    # An existing account must never be taken over by re-registering; sign in instead.
    existing_user_query = await db.execute(
        select(User).where(
            User.room_number == clean_room,
            func.lower(User.name) == clean_name.lower(),
            User.hostel == assigned_hostel
        )
    )
    if existing_user_query.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This resident is already registered. Please sign in, or ask the hostel desk to reset your account."
        )

    # Resolve institution & college defaults dynamically from DB if omitted
    inst_name = req.university.strip() if req.university else None
    if not inst_name:
        s_inst = (await db.execute(select(SystemSetting).where(SystemSetting.key == "institution_name"))).scalar_one_or_none()
        if s_inst and s_inst.value:
            inst_name = s_inst.value
        else:
            first_inst = (await db.execute(select(Institution).limit(1))).scalars().first()
            inst_name = first_inst.name if first_inst else "Campus Residence"

    college_name = req.college.strip() if req.college else None
    if not college_name:
        first_col = (await db.execute(select(College).limit(1))).scalars().first()
        college_name = first_col.name if first_col else "Academic Division"

    # Create new student user (auto-approved immediately)
    email_clean = req.email.strip() if req.email else f"{clean_name.lower().replace(' ', '')}.{clean_room.lower().replace(' ', '')}@residence.local"
    
    new_user = User(
        name=clean_name,
        room_number=clean_room,
        email=email_clean,
        phone=req.phone.strip() if req.phone else None,
        hashed_password=hashed,
        role="student",
        is_admin=False,
        status="approved",
        approved_at=datetime.datetime.now(datetime.timezone.utc),
        university=inst_name,
        college=college_name,
        hostel=assigned_hostel
    )
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return with_token(new_user)

@router.post("/login", response_model=UserResponse)
async def login_student(req: StudentLoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """
    Authenticates a resident student by Hostel, Room Number, Password, and optional Name.
    Prevents cross-hostel room number collision.
    """
    clean_room = req.room_number.strip().upper()
    rl_key = f"login:{request.client.host if request.client else 'unknown'}:{clean_room}"
    if is_rate_limited(rl_key):
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Too many failed attempts. Try again later.")

    # Resolve target hostel filter
    target_hostel_names = []
    if req.hostel_id:
        h_q = await db.execute(select(Hostel).where(Hostel.id == req.hostel_id))
        h_obj = h_q.scalar_one_or_none()
        if h_obj:
            target_hostel_names.append(h_obj.name)
        target_hostel_names.append(req.hostel_id)
    if req.hostel:
        target_hostel_names.append(req.hostel.strip())

    # 1. If student specified their name explicitly (double-sharing rooms)
    if req.name and req.name.strip():
        clean_name = req.name.strip().lower()
        stmt = select(User).where(
            User.room_number == clean_room,
            func.lower(User.name) == clean_name
        )
        if target_hostel_names:
            stmt = stmt.where(User.hostel.in_(target_hostel_names))

        user_query = await db.execute(stmt)
        user = user_query.scalar_one_or_none()
        if not user or not check_user_password(req.password, user.hashed_password):
            record_failure(rl_key)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid credentials for {req.name.strip()} in Room {clean_room}."
            )

        if user.status == "rejected":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Your account for Room {clean_room} has been suspended. Please visit the hostel desk."
            )

        return with_token(user)

    # 2. Otherwise query residents registered to this room (+ hostel filter)
    stmt = select(User).where(User.room_number == clean_room)
    if target_hostel_names:
        stmt = stmt.where(User.hostel.in_(target_hostel_names))

    users_query = await db.execute(stmt)
    room_residents = users_query.scalars().all()

    if not room_residents:
        hostel_label = f" in {target_hostel_names[0]}" if target_hostel_names else ""
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"No residents registered for Room {clean_room}{hostel_label}. Please register first."
        )

    matching_users = [u for u in room_residents if check_user_password(req.password, u.hashed_password)]

    if not matching_users:
        record_failure(rl_key)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Incorrect password for Room {clean_room}."
        )

    if len(matching_users) > 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Multiple residents found in Room {clean_room}. Please enter your Name to specify your account."
        )

    matched_user = matching_users[0]
    if matched_user.status == "rejected":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Your account for Room {clean_room} has been suspended. Please visit the hostel desk."
        )

    return with_token(matched_user)

@router.delete("/profile/{id}")
async def delete_student_profile(id: uuid.UUID, db: AsyncSession = Depends(get_db), uid: str = Depends(current_user_id)):
    """
    Deletes the resident student profile and clears any active waitlist/queue entries.
    """
    if uid != str(id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only delete your own profile.")
    user_query = await db.execute(select(User).where(User.id == id))
    user = user_query.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found."
        )

    if user.is_admin or user.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator profiles cannot be self-deleted via student portal."
        )

    # Clean up user's active queue waitlist entries
    await db.execute(delete(Queue).where(Queue.user_id == id))

    await db.delete(user)
    await db.commit()
    return {
        "status": "success",
        "message": f"Profile for {user.name} (Room {user.room_number}) has been permanently deleted."
    }
