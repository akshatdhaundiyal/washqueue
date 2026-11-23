import os
import secrets
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_DEFAULT_DB_PATH = (_BACKEND_DIR / "washqueue.db").as_posix()

load_dotenv(_BACKEND_DIR / ".env")
load_dotenv()

class Settings(BaseSettings):
    database_url: str = Field(
        default=f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}",
        alias="DATABASE_URL"
    )
    admin_pin: str | None = Field(
        default=None,
        alias="ADMIN_PIN"
    )
    telemetry_poll_interval: int = Field(
        default=10,
        alias="TELEMETRY_POLL_INTERVAL"
    )

    cloud_database_url: str | None = Field(
        default=None,
        alias="CLOUD_DATABASE_URL"
    )
    tuya_cloud_time_offset_seconds: float = Field(
        default=0.0,
        alias="TUYA_CLOUD_TIME_OFFSET_SECONDS"
    )
    timezone: str = Field(
        default="UTC",
        alias="TIMEZONE"
    )
    require_qr_onboarding: bool = Field(
        default=False,
        alias="REQUIRE_QR_ONBOARDING"
    )
    edge_bridge_token: str | None = Field(
        default=None,
        alias="EDGE_BRIDGE_TOKEN"
    )
    default_hostel_id: str | None = Field(
        default=None,
        alias="DEFAULT_HOSTEL_ID"
    )
    default_booking_duration_minutes: int = Field(
        default=45,
        alias="DEFAULT_BOOKING_DURATION_MINUTES"
    )
    # Signs resident session tokens and QR registration tokens. Set it in production,
    # otherwise a random per-process key is used and everyone is logged out on restart.
    secret_key: str = Field(
        default_factory=lambda: secrets.token_hex(32),
        alias="SECRET_KEY"
    )
    # Required (X-Setup-Token header) for first-run setup. If unset, setup is loopback-only.
    setup_token: str | None = Field(
        default=None,
        alias="SETUP_TOKEN"
    )
    # When true, plug relays stay OFF until a booking energises them: claim/clear send relay
    # commands to the hostel's edge agent, and claiming needs that agent to be connected.
    relay_interlock: bool = Field(
        default=False,
        alias="RELAY_INTERLOCK"
    )
    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000",
        alias="CORS_ORIGINS"
    )


    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    @property
    def async_database_url(self) -> str:
        url = self.database_url
        if url in ("sqlite+aiosqlite:///./washqueue.db", "sqlite+aiosqlite:///washqueue.db"):
            url = f"sqlite+aiosqlite:///{_DEFAULT_DB_PATH}"
        # Supabase and other providers use postgres:// or postgresql://.
        # SQLAlchemy asyncpg driver requires postgresql+asyncpg://
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://") and not url.startswith("postgresql+asyncpg://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def async_cloud_database_url(self) -> str | None:
        import os
        url = os.getenv("CLOUD_DATABASE_URL") or os.getenv("SUPABASE_DATABASE_URL") or self.cloud_database_url
        if not url:
            return None
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgresql://") and not url.startswith("postgresql+asyncpg://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

settings = Settings()

