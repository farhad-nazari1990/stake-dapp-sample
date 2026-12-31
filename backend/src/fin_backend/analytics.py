"""Read-side analytics on the same verified snapshot as the portfolio API."""

from datetime import date, datetime, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints
from sqlalchemy import select

from fin_backend import api_models as m
from fin_backend.analytics_projection import (
    DAY,
    POINT_UNIT,
    point_scope,
    principal_seconds,
)
from fin_backend.api_reads import ROLES, Snapshot, timestamp
from fin_backend.schema_analytics import daily_snapshots

Period = Literal["7D", "30D", "90D", "ALL"]
Series = Literal["protocol", "flexible", "locked"]
SignedRaw = Annotated[str, StringConstraints(pattern=r"^(0|-?[1-9][0-9]*)$")]
IndexValue = Annotated[str, StringConstraints(pattern=r"^[0-9]+\.[0-9]{8}$")]
WINDOW = {"7D": 7, "30D": 30, "90D": 90}
PAGE_DAYS = 366
EPOCH = date(1970, 1, 1)


class Daily(BaseModel):
    day: date
    principalRaw: m.Raw
    grossDepositsRaw: m.Raw
    grossWithdrawalsRaw: m.Raw
    netFlowRaw: SignedRaw
    activeUsers: int
    cumulativeUsers: int
    partial: bool
    carriedForward: bool


class History(BaseModel):
    series: Series
    range: Period
    items: list[Daily]
    nextCursor: str | None


class IndexPoint(BaseModel):
    timestamp: datetime
    value: IndexValue
    effectiveAprBps: int


class PerformancePool(BaseModel):
    poolId: m.PoolId
    items: list[IndexPoint]


class Performance(BaseModel):
    model: Literal["simple-interest"] = "simple-interest"
    base: Literal[100] = 100
    baseTimestamp: datetime
    range: Period
    pools: list[PerformancePool]
    nextCursor: str | None


class Points(BaseModel):
    wallet: m.Address
    version: Literal[1] = 1
    fixedPoints: m.Raw
    principalSecondsRaw: m.Raw
    timePoints: m.Raw
    totalPoints: m.Raw


class AdminOverview(BaseModel):
    sync: m.Sync
    pools: list[m.PoolView]
    activeStakers: int
    cumulativeStakers: int


def first_day(last: int, first: int, period: Period) -> int:
    return first if period == "ALL" else max(first, last - WINDOW[period] + 1)


def history(
    snap: Snapshot, series: Series, period: Period, after: int | None
) -> tuple[list[Daily], int | None]:
    table = daily_snapshots
    query = select(table).where(snap.repo._scope(table), table.c.series == series)
    connection = snap.repo.connection
    first = connection.execute(query.order_by(table.c.day).limit(1)).mappings().first()
    if first is None:
        return [], None
    last = snap.at // DAY
    start = max(first_day(last, first["day"], period), after or 0)
    end = min(last, start + PAGE_DAYS - 1)
    carried = (
        connection.execute(
            query.where(table.c.day < start).order_by(table.c.day.desc()).limit(1)
        )
        .mappings()
        .first()
    )
    rows = {
        row["day"]: row
        for row in connection.execute(
            query.where(table.c.day.between(start, end))
        ).mappings()
    }
    items = []
    for day in range(start, end + 1):
        row = rows.get(day)
        if row is not None:
            carried = row
        if carried is None:
            continue
        deposits = row["gross_deposits"] if row is not None else 0
        withdrawals = row["gross_withdrawals"] if row is not None else 0
        items.append(
            Daily(
                day=EPOCH + timedelta(days=day),
                principalRaw=str(carried["principal"]),
                grossDepositsRaw=str(deposits),
                grossWithdrawalsRaw=str(withdrawals),
                netFlowRaw=str(deposits - withdrawals),
                activeUsers=carried["active_users"],
                cumulativeUsers=carried["cumulative_users"],
                partial=day in (first["day"], last),
                carriedForward=row is None,
            )
        )
    return items, end + 1 if end < last else None


def index_point(at: int, base: int, end: int, apr_bps: int) -> IndexPoint:
    # 100 × (1 + APR × elapsed / year), fixed to eight decimal places.
    scale = 10**8
    elapsed = max(0, min(at, end) - base)
    scaled = 100 * scale + apr_bps * elapsed * scale // (100 * 365 * DAY)
    return IndexPoint(
        timestamp=timestamp(at),
        value=f"{scaled // scale}.{scaled % scale:08d}",
        effectiveAprBps=apr_bps if base <= at < end else 0,
    )


def performance(snap: Snapshot, period: Period, after: int | None) -> Performance:
    pools = snap.pool_rows
    base = max(row["reward_start"] for row in pools.values())
    until = min(snap.at, max(row["reward_end"] for row in pools.values()))
    last = until // DAY
    start = max(first_day(last, base // DAY, period), after or 0)
    end = min(last, start + PAGE_DAYS - 1)
    result = []
    for role in ROLES:
        row = pools[role]
        expiry = row["reward_end"]
        # Include the exact base and exact expiry if in the selected page.
        times = {min((day + 1) * DAY - 1, until) for day in range(start, end + 1)}
        times.update(
            point
            for point in (base, expiry)
            if base <= point <= until and start <= point // DAY <= end
        )
        result.append(
            PerformancePool(
                poolId=role,
                items=[
                    index_point(at, base, expiry, row["apr_bps"])
                    for at in sorted(times)
                    if base <= at <= expiry
                ],
            )
        )
    return Performance(
        baseTimestamp=timestamp(base),
        range=period,
        pools=result,
        nextCursor=str(end + 1) if end < last else None,
    )


def wallet_points(snap: Snapshot, wallet: str) -> Points:
    from fin_backend.schema_v1 import points_ledger

    rows = snap.repo.read(points_ledger, *point_scope(wallet))
    seconds = principal_seconds(snap.repo, wallet, rows[0], snap.at) if rows else 0
    fixed = rows[0]["fixed_points"] if rows else 0
    time_points = seconds // POINT_UNIT
    return Points(
        wallet=wallet,
        fixedPoints=str(fixed),
        principalSecondsRaw=str(seconds),
        timePoints=str(time_points),
        totalPoints=str(fixed + time_points),
    )
