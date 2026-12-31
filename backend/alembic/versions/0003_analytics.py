"""Add daily closes and invalidate raw history until analytics replay."""

from alembic import op
from fin_backend.schema_analytics import daily_snapshots

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    daily_snapshots.create(op.get_bind())
    op.create_index(
        "ix_positions_pool_owner",
        "positions",
        ["chain_id", "deployment_id", "pool", "owner", "closed"],
    )
    # Invalidate the verification marker, preserving all raw canonical events.
    op.execute("UPDATE worker_health SET verified_hash = NULL, reason = 'rebuilding'")


def downgrade() -> None:
    op.drop_index("ix_positions_pool_owner", table_name="positions")
    daily_snapshots.drop(op.get_bind())
