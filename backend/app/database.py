from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

from app.config import settings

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
    """Brings the database to the latest Alembic revision (creating tables on a fresh database)."""
    import asyncio
    from pathlib import Path
    from alembic import command
    from alembic.config import Config

    cfg = Config(str(Path(__file__).resolve().parent.parent / "alembic.ini"))
    # Alembic's async env runs its own event loop, so run it off this one
    await asyncio.to_thread(command.upgrade, cfg, "head")
