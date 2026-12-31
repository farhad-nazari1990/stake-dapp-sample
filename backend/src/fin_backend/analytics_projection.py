"""Daily canonical closes and wallet-wide points, updated in the worker transaction."""

from collections.abc import Iterable, Mapping
from typing import Any

from sqlalchemy import RowMapping, func, select
from sqlalchemy.dialects.sqlite import insert

from fin_backend.repositories import Repository
from fin_backend.schema_analytics import daily_snapshots
from fin_backend.schema_v1 import referrals, points_ledger, pools, positions

DAY = 86_400
POINT_UNIT = 100 * 10**18 * DAY
VERSION = 1


def point_scope(wallet: str) -> tuple[Any, Any]:
    return points_ledger.c.wallet == wallet, points_ledger.c.version == VERSION


def eligible_seconds(
    rows: Iterable[Mapping[str, Any] | RowMapping],
    ends: dict[str, int],
    start: int,
    at: int,
) -> int:
    return sum(
        row["principal"]
        * max(0, min(at, ends[row["pool"]]) - max(start, row["opened_at"]))
        for row in rows
    )


def principal_seconds(repo: Repository, wallet: str, row: RowMapping, at: int) -> int:
    ends = {pool["pool"]: pool["reward_end"] for pool in repo.read(pools)}
    active = repo.read(
        positions, positions.c.owner == wallet, positions.c.closed.is_(False)
    )
    return int(row["principal_seconds"]) + eligible_seconds(
        active, ends, row["last_updated"], at
    )


def first_stake_points(
    repo: Repository, wallet: str, referrer: str | None, at: int
) -> None:
    repo.insert(
        points_ledger,
        wallet=wallet,
        version=VERSION,
        fixed_points=100,
        principal_seconds=0,
        current_principal=0,
        last_updated=at,
    )
    if referrer is not None:
        match = point_scope(referrer)
        (row,) = repo.read(points_ledger, *match)
        repo.connection.execute(
            points_ledger.update()
            .where(repo._scope(points_ledger), *match)
            .values(fixed_points=row["fixed_points"] + 50)
        )


def principal_change(repo: Repository, wallet: str, delta: int, at: int) -> None:
    match = point_scope(wallet)
    (row,) = repo.read(points_ledger, *match)
    repo.connection.execute(
        points_ledger.update()
        .where(repo._scope(points_ledger), *match)
        .values(
            principal_seconds=principal_seconds(repo, wallet, row, at),
            current_principal=row["current_principal"] + delta,
            last_updated=at,
        )
    )


def daily_close(
    repo: Repository,
    series: str,
    at: int,
    block: int,
    *,
    principal: int,
    deposits: int,
    withdrawals: int,
    active: int,
    cumulative: int,
) -> None:
    day = at // DAY
    previous = repo.read(
        daily_snapshots,
        daily_snapshots.c.series == series,
        daily_snapshots.c.day == day,
    )
    values = dict(
        block_number=block,
        principal=principal,
        active_users=active,
        cumulative_users=cumulative,
        gross_deposits=deposits + (previous[0]["gross_deposits"] if previous else 0),
        gross_withdrawals=withdrawals
        + (previous[0]["gross_withdrawals"] if previous else 0),
    )
    stmt = insert(daily_snapshots).values(
        chain_id=repo.namespace.chain_id,
        deployment_id=repo.namespace.deployment_id,
        series=series,
        day=day,
        **values,
    )
    repo.connection.execute(
        stmt.on_conflict_do_update(
            index_elements=list(daily_snapshots.primary_key.columns), set_=values
        )
    )


def pool_user_count(repo: Repository, role: str) -> int:
    stmt = select(func.count(func.distinct(positions.c.owner))).where(
        repo._scope(positions), positions.c.pool == role
    )
    return int(repo.connection.execute(stmt).scalar_one())


def protocol_user_count(repo: Repository) -> int:
    stmt = select(func.count(referrals.c.wallet)).where(repo._scope(referrals))
    return int(repo.connection.execute(stmt).scalar_one())
