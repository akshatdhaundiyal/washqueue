"""One live queue entry per resident per machine.

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

LIVE = "status IN ('waiting', 'notified')"


def upgrade() -> None:
    # Expire older duplicate live entries so the unique index can be created
    op.execute(
        f"UPDATE queue SET status = 'expired' WHERE {LIVE} AND EXISTS ("
        "SELECT 1 FROM queue q2 WHERE q2.machine_id = queue.machine_id AND q2.user_id = queue.user_id "
        f"AND q2.status IN ('waiting', 'notified') AND (q2.joined_at > queue.joined_at "
        "OR (q2.joined_at = queue.joined_at AND q2.id > queue.id)))"
    )
    op.create_index(
        "uq_queue_active_user", "queue", ["machine_id", "user_id"], unique=True,
        sqlite_where=sa.text(LIVE),
        postgresql_where=sa.text(LIVE),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("uq_queue_active_user", table_name="queue")
