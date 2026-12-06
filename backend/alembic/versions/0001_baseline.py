"""Baseline schema.

Creates any missing tables from the current models and, for databases that predate
Alembic, backfills the columns that were added by hand-rolled SQLite migrations.

Revision ID: 0001
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    from app.database import Base
    import app.models  # noqa: F401

    # The live-queue-entry index is added by 0002 (after de-duplicating legacy rows)
    queue_idx = next(i for i in Base.metadata.tables["queue"].indexes if i.name == "uq_queue_active_user")
    Base.metadata.tables["queue"].indexes.discard(queue_idx)
    try:
        Base.metadata.create_all(bind, checkfirst=True)
    finally:
        Base.metadata.tables["queue"].indexes.add(queue_idx)

    if bind.dialect.name != "sqlite":
        return
    insp = sa.inspect(bind)

    def cols(table):
        return {c["name"] for c in insp.get_columns(table)}

    for col in ("university", "college", "hostel", "phone", "password_salt"):
        if col not in cols("users"):
            op.execute(f"ALTER TABLE users ADD COLUMN {col} VARCHAR")
    if "status" not in cols("users"):
        op.execute("ALTER TABLE users ADD COLUMN status VARCHAR DEFAULT 'approved'")
        op.execute("UPDATE users SET status = 'approved' WHERE status IS NULL")
    if "approved_at" not in cols("users"):
        op.execute("ALTER TABLE users ADD COLUMN approved_at TIMESTAMP")
    if "hostel_id" not in cols("machines"):
        op.execute("ALTER TABLE machines ADD COLUMN hostel_id VARCHAR")
    if "college_id" not in cols("hostels"):
        op.execute("ALTER TABLE hostels ADD COLUMN college_id VARCHAR")


def downgrade() -> None:
    raise NotImplementedError("The baseline cannot be downgraded.")
