"""Schema introduced by migration 0003, not part of the initial migration."""

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, MetaData, Table

from fin_backend.schema_v1 import SCOPE, deployments, number, scope, text, uint

metadata = MetaData()
deployments.to_metadata(metadata)
daily_snapshots = Table(
    "daily_snapshots",
    metadata,
    *scope(),
    text("series", primary_key=True),
    number("day", primary_key=True),
    number("block_number"),
    uint("principal"),
    uint("gross_deposits"),
    uint("gross_withdrawals"),
    number("active_users"),
    number("cumulative_users"),
    CheckConstraint("series IN ('protocol', 'flexible', 'locked')"),
    ForeignKeyConstraint(
        SCOPE, ["deployments.chain_id", "deployments.deployment_id"], ondelete="CASCADE"
    ),
)
