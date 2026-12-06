import uuid
import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, ForeignKey, text, func, Uuid, UniqueConstraint, Index, TypeDecorator
from sqlalchemy.orm import relationship

class UTCDateTime(TypeDecorator):
    """
    Ensures that datetimes are always timezone-aware (UTC) when read from
    SQLite (which does not natively store timezone offsets).
    """
    impl = DateTime(timezone=True)
    cache_ok = True

    def process_result_value(self, value, dialect):
        if value is not None and value.tzinfo is None:
            return value.replace(tzinfo=datetime.timezone.utc)
        return value

from app.database import Base

class Institution(Base):
    __tablename__ = "institutions"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    short_name = Column(String, nullable=True)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    colleges = relationship("College", back_populates="institution", cascade="all, delete-orphan")

class College(Base):
    __tablename__ = "colleges"

    id = Column(String, primary_key=True)
    institution_id = Column(String, ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False)
    name = Column(String, nullable=False)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    institution = relationship("Institution", back_populates="colleges")
    hostels = relationship("Hostel", back_populates="college")

class Hostel(Base):
    __tablename__ = "hostels"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    code = Column(String, nullable=False)
    description = Column(String, nullable=True)
    college_id = Column(String, ForeignKey("colleges.id", ondelete="SET NULL"), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    college = relationship("College", back_populates="hostels")
    machines = relationship("Machine", back_populates="hostel")

class Machine(Base):
    __tablename__ = "machines"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False, unique=True)
    status = Column(String, nullable=False, default="available")
    hostel_id = Column(String, ForeignKey("hostels.id", ondelete="SET NULL"), nullable=True)

    hostel = relationship("Hostel", back_populates="machines")
    bookings = relationship("Booking", back_populates="machine", cascade="all, delete-orphan")
    queue_entries = relationship("Queue", back_populates="machine", cascade="all, delete-orphan")
    smart_plug = relationship("SmartPlug", back_populates="machine", uselist=False)

class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    machine_id = Column(Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Uuid(as_uuid=True), nullable=False)
    started_at = Column(UTCDateTime, nullable=False, server_default=func.now())
    estimated_end_at = Column(UTCDateTime, nullable=False)
    cleared_at = Column(UTCDateTime, nullable=True)

    machine = relationship("Machine", back_populates="bookings")

class Queue(Base):
    __tablename__ = "queue"
    __table_args__ = (
        # A resident can hold only one live queue entry per machine, even under simultaneous joins
        Index(
            "uq_queue_active_user", "machine_id", "user_id", unique=True,
            sqlite_where=text("status IN ('waiting', 'notified')"),
            postgresql_where=text("status IN ('waiting', 'notified')"),
        ),
    )

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    machine_id = Column(Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Uuid(as_uuid=True), nullable=False)
    joined_at = Column(UTCDateTime, nullable=False, server_default=func.now())
    position = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="waiting")

    machine = relationship("Machine", back_populates="queue_entries")

class SmartPlug(Base):
    __tablename__ = "smart_plugs"
    __table_args__ = (
        UniqueConstraint("machine_id", name="uq_smart_plugs_machine_id"),
        UniqueConstraint("mac_address", "outlet_index", name="uq_smart_plugs_mac_outlet"),
    )

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    machine_id = Column(Uuid(as_uuid=True), ForeignKey("machines.id", ondelete="SET NULL"), nullable=True)
    name = Column(String, nullable=True)
    mac_address = Column(String, nullable=True, index=True)
    outlet_index = Column(Integer, nullable=False, default=1)
    provider = Column(String, nullable=False, default="tuya_local")
    device_id = Column(String, nullable=False, index=True)
    local_key = Column(String, nullable=False)
    ip_address = Column(String, nullable=False)
    protocol_version = Column(String, nullable=False, default="3.3")
    power_threshold_running = Column(Float, nullable=False, default=10.0)
    power_threshold_idle = Column(Float, nullable=False, default=5.0)
    debounce_seconds = Column(Integer, nullable=False, default=120)
    is_online = Column(Boolean, nullable=False, default=False)
    last_seen_at = Column(UTCDateTime, nullable=True)
    consecutive_failures = Column(Integer, nullable=False, default=0)
    last_error = Column(String, nullable=True)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    machine = relationship("Machine", back_populates="smart_plug")
    telemetry_readings = relationship("TelemetryReading", back_populates="smart_plug", cascade="all, delete-orphan")

class TelemetryReading(Base):
    __tablename__ = "telemetry_readings"
    __table_args__ = (
        Index("ix_telemetry_plug_recorded_at", "plug_id", "recorded_at"),
    )

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plug_id = Column(Uuid(as_uuid=True), ForeignKey("smart_plugs.id", ondelete="CASCADE"), nullable=False)
    voltage_v = Column(Float, nullable=True)
    current_ma = Column(Float, nullable=True)
    power_w = Column(Float, nullable=True)
    energy_kwh = Column(Float, nullable=True)
    switch_on = Column(Boolean, nullable=True)
    source = Column(String, nullable=True, default="local")  # "local" (socket/WS) or "cloud" (Tuya OpenAPI)
    recorded_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    smart_plug = relationship("SmartPlug", back_populates="telemetry_readings")

class HourlyTelemetryAggregate(Base):
    __tablename__ = "hourly_telemetry_aggregates"
    __table_args__ = (
        Index("ix_hourly_aggregate_plug_hour", "plug_id", "hour_start"),
    )

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plug_id = Column(Uuid(as_uuid=True), ForeignKey("smart_plugs.id", ondelete="CASCADE"), nullable=False)
    hour_start = Column(UTCDateTime, nullable=False)
    peak_power_w = Column(Float, nullable=False, default=0.0)
    avg_power_w = Column(Float, nullable=False, default=0.0)
    total_energy_kwh = Column(Float, nullable=False, default=0.0)
    samples_count = Column(Integer, nullable=False, default=0)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

    smart_plug = relationship("SmartPlug")

class User(Base):
    __tablename__ = "users"

    id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    room_number = Column(String, nullable=True)
    email = Column(String, nullable=True, unique=True)
    phone = Column(String, nullable=True)
    hashed_password = Column(String, nullable=True)
    role = Column(String, nullable=False, default="student")  # "student" | "admin"
    is_admin = Column(Boolean, nullable=False, default=False)
    status = Column(String, nullable=False, default="approved")  # "pending" | "approved" | "rejected"
    approved_at = Column(UTCDateTime, nullable=True)
    university = Column(String, nullable=True)
    college = Column(String, nullable=True)
    hostel = Column(String, nullable=True)
    created_at = Column(UTCDateTime, nullable=False, server_default=func.now())

class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
    updated_at = Column(UTCDateTime, nullable=False, server_default=func.now(), onupdate=func.now())


