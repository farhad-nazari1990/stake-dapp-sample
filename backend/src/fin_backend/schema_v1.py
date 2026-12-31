"""Immutable schema for migration 0001. Extend with new revisions, not edits."""

from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    Table,
    Text,
    UniqueConstraint,
)
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

UINT256_MAX = 2**256 - 1
SCOPE = ("chain_id", "deployment_id")
POOLS = "pool IN ('flexible', 'locked')"
metadata = MetaData()


class UInt256(TypeDecorator[int]):
    """Bind exact Python ints as canonical SQLite TEXT, never numeric affinity."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: int | None, dialect: Dialect) -> str | None:
        if value is None:
            return None
        if type(value) is not int or not 0 <= value <= UINT256_MAX:
            raise ValueError("expected a uint256 integer")
        return str(value)

    def process_result_value(self, value: str | None, dialect: Dialect) -> int | None:
        if value is None:
            return None
        number = int(value)
        if not 0 <= number <= UINT256_MAX or str(number) != value:
            raise ValueError("noncanonical uint256 in database")
        return number


def uint(
    name: str, *, primary_key: bool = False, nullable: bool = False
) -> Column[int]:
    # The same-length string comparison only checks the encoding's upper bound.
    rule = (
        f"typeof({name}) = 'text' AND length({name}) BETWEEN 1 AND 78 "
        f"AND {name} NOT GLOB '*[^0-9]*' "
        f"AND ({name} = '0' OR substr({name}, 1, 1) != '0') "
        f"AND (length({name}) < 78 OR {name} <= '{UINT256_MAX}')"
    )
    if nullable:
        rule = f"{name} IS NULL OR ({rule})"
    return Column(
        name,
        UInt256(),
        CheckConstraint(rule),
        nullable=nullable,
        primary_key=primary_key,
    )


def hex_text(name: str, size: int = 64, *, primary_key: bool = False) -> Column[str]:
    return Column(
        name,
        Text,
        CheckConstraint(
            f"length({name}) = {size + 2} AND substr({name}, 1, 2) = '0x' "
            f"AND substr({name}, 3) NOT GLOB '*[^0-9a-f]*'"
        ),
        nullable=False,
        primary_key=primary_key,
    )


def number(name: str, *, primary_key: bool = False) -> Column[int]:
    return Column(
        name,
        Integer,
        CheckConstraint(f"typeof({name}) = 'integer' AND {name} >= 0"),
        nullable=False,
        primary_key=primary_key,
    )


def text(name: str, *, primary_key: bool = False) -> Column[str]:
    return Column(name, Text, nullable=False, primary_key=primary_key)


def scope() -> tuple[Column[int], Column[str]]:
    return number("chain_id", primary_key=True), hex_text(
        "deployment_id", primary_key=True
    )


def scoped(name: str, *elements: Any) -> Table:
    return Table(
        name,
        metadata,
        *scope(),
        *elements,
        ForeignKeyConstraint(
            SCOPE,
            ["deployments.chain_id", "deployments.deployment_id"],
            ondelete="CASCADE",
        ),
    )


def block_fk() -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        (*SCOPE, "block_number", "block_hash"),
        [
            "block_headers.chain_id",
            "block_headers.deployment_id",
            "block_headers.number",
            "block_headers.hash",
        ],
        ondelete="CASCADE",
    )


deployments = Table(
    "deployments",
    metadata,
    *scope(),
    number("version"),
    CheckConstraint("chain_id IN (31337, 11155111)"),
    hex_text("genesis_hash"),
    number("setup_block"),
    text("manifest_json"),
)

contracts = scoped(
    "contracts",
    text("role", primary_key=True),
    hex_text("address", 40),
    number("deployment_block"),
    hex_text("deployment_block_hash"),
    text("abi_path"),
    hex_text("abi_hash"),
    hex_text("runtime_code_hash"),
    CheckConstraint("role IN ('token', 'faucet', 'registry', 'flexible', 'locked')"),
    UniqueConstraint(*SCOPE, "address"),
)

block_headers = scoped(
    "block_headers",
    number("number", primary_key=True),
    hex_text("hash"),
    hex_text("parent_hash"),
    number("timestamp"),
    UniqueConstraint(*SCOPE, "number", "hash"),
    UniqueConstraint(*SCOPE, "hash"),
)

raw_events = scoped(
    "raw_events",
    hex_text("block_hash", primary_key=True),
    hex_text("tx_hash", primary_key=True),
    number("log_index", primary_key=True),
    number("block_number"),
    number("tx_index"),
    hex_text("address", 40),
    text("topics_json"),
    text("data"),
    block_fk(),
    ForeignKeyConstraint(
        (*SCOPE, "address"),
        ["contracts.chain_id", "contracts.deployment_id", "contracts.address"],
    ),
)
Index(
    "ix_raw_events_order",
    *(raw_events.c[k] for k in (*SCOPE, "block_number", "tx_index", "log_index")),
)

checkpoints = scoped(
    "checkpoints", number("block_number"), hex_text("block_hash"), block_fk()
)

pools = scoped(
    "pools",
    text("pool", primary_key=True),
    CheckConstraint(POOLS),
    number("apr_bps"),
    number("referral_bps"),
    number("lock_duration"),
    number("reward_start"),
    number("reward_end"),
    number("max_active_positions"),
    Column("deposits_paused", Boolean(create_constraint=True), nullable=False),
    uint("min_stake"),
    uint("capacity"),
    uint("total_principal"),
    number("active_count"),
    uint("staking_funded"),
    uint("staking_paid"),
    uint("referral_funded"),
    uint("referral_paid"),
    uint("referral_outstanding"),
    ForeignKeyConstraint(
        (*SCOPE, "pool"),
        ["contracts.chain_id", "contracts.deployment_id", "contracts.role"],
    ),
)

positions = scoped(
    "positions",
    text("pool", primary_key=True),
    uint("position_id", primary_key=True),
    hex_text("owner", 40),
    uint("principal"),
    uint("accrued_rewards"),
    uint("reward_remainder"),
    number("opened_at"),
    number("unlock_at"),
    number("last_accrual_time"),
    Column("closed", Boolean(create_constraint=True), nullable=False),
    ForeignKeyConstraint(
        (*SCOPE, "pool"), ["pools.chain_id", "pools.deployment_id", "pools.pool"]
    ),
)
Index(
    "ix_positions_wallet",
    *(positions.c[k] for k in (*SCOPE, "owner", "pool", "closed")),
)

activities = scoped(
    "activities",
    hex_text("block_hash", primary_key=True),
    hex_text("tx_hash", primary_key=True),
    number("log_index", primary_key=True),
    number("block_number"),
    number("tx_index"),
    number("timestamp"),
    hex_text("wallet", 40),
    text("kind"),
    Column("pool", Text),
    uint("position_id", nullable=True),
    uint("amount"),
    CheckConstraint(POOLS),
    block_fk(),
)
Index(
    "ix_activities_wallet",
    *(
        activities.c[k]
        for k in (*SCOPE, "wallet", "block_number", "tx_index", "log_index")
    ),
)

reward_claims = scoped(
    "reward_claims",
    hex_text("block_hash", primary_key=True),
    hex_text("tx_hash", primary_key=True),
    number("log_index", primary_key=True),
    number("block_number"),
    hex_text("wallet", 40),
    text("pool"),
    CheckConstraint(POOLS),
    text("kind"),
    CheckConstraint("kind IN ('staking', 'referral')"),
    uint("position_id", nullable=True),
    uint("amount"),
    block_fk(),
)
Index(
    "ix_reward_claims_wallet", *(reward_claims.c[k] for k in (*SCOPE, "wallet", "pool"))
)

referrals = scoped(
    "referrals",
    hex_text("wallet", 40, primary_key=True),
    hex_text("referrer", 40),
    number("block_number"),
    hex_text("block_hash"),
    block_fk(),
)
Index("ix_referrals_referrer", *(referrals.c[k] for k in (*SCOPE, "referrer")))

referral_credits = scoped(
    "referral_credits",
    text("pool", primary_key=True),
    CheckConstraint(POOLS),
    hex_text("wallet", 40, primary_key=True),
    uint("earned"),
    uint("paid"),
    uint("outstanding"),
)

pool_snapshots = scoped(
    "pool_snapshots",
    text("pool", primary_key=True),
    CheckConstraint(POOLS),
    number("block_number", primary_key=True),
    hex_text("block_hash"),
    number("timestamp"),
    uint("principal"),
    uint("gross_deposits"),
    uint("gross_withdrawals"),
    number("active_users"),
    number("active_positions"),
    uint("staking_paid"),
    uint("referral_paid"),
    block_fk(),
)
Index(
    "ix_pool_snapshots_timestamp",
    *(pool_snapshots.c[k] for k in (*SCOPE, "pool", "timestamp", "block_number")),
)

protocol_snapshots = scoped(
    "protocol_snapshots",
    number("block_number", primary_key=True),
    hex_text("block_hash"),
    number("timestamp"),
    uint("principal"),
    number("active_users"),
    number("cumulative_users"),
    uint("staking_paid"),
    uint("referral_paid"),
    block_fk(),
)
Index(
    "ix_protocol_snapshots_timestamp",
    *(protocol_snapshots.c[k] for k in (*SCOPE, "timestamp", "block_number")),
)

points_ledger = scoped(
    "points_ledger",
    hex_text("wallet", 40, primary_key=True),
    number("version", primary_key=True),
    uint("fixed_points"),
    uint("principal_seconds"),
    uint("current_principal"),
    number("last_updated"),
)
