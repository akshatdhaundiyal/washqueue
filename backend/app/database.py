from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

try:
    from app.config import settings
except ImportError:
    from config import settings

# Create database engine
engine = create_async_engine(settings.async_database_url, echo=False)

# Configure SQLite pragmas for concurrency, robustness, and persistence
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

@event.listens_for(engine.sync_engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA busy_timeout=5000")
        cursor.execute("PRAGMA synchronous=NORMAL")
        import os
        if os.path.exists("/.dockerenv"):
            cursor.execute("PRAGMA journal_mode=DELETE")
        else:
            try:
                cursor.execute("PRAGMA journal_mode=WAL")
            except Exception:
                cursor.execute("PRAGMA journal_mode=DELETE")
        cursor.close()

# Async session factory
async_session = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Declarative Base for models
Base = declarative_base()

# FastAPI Dependency for db session
async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

async def init_db_schema():
    """Initializes tables and migrates schema columns for SQLite."""
    try:
        import app.models
    except ImportError:
        pass

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        def migrate_columns(sync_conn):
            try:
                cursor = sync_conn.connection.cursor()
                cursor.execute("PRAGMA table_info(users)")
                columns = [row[1] for row in cursor.fetchall()]
                if columns:
                    for col in ["university", "college", "hostel", "phone"]:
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

        await conn.run_sync(migrate_columns)

