"""FastAPI read surface for the FIN portfolio and protocol."""

from __future__ import annotations

import base64
import csv
import io
import hmac
import json
import logging
import re
import secrets
from collections.abc import AsyncIterator, Callable, Iterator
from contextlib import asynccontextmanager
from threading import Lock
from time import monotonic
from typing import Annotated, Any, Literal, cast

from fastapi import Depends, FastAPI, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from fin_backend import api_models as m
from fin_backend import analytics as a
from fin_backend.api_reads import (
    BalancesReader,
    ROLES,
    Snapshot,
    ApiError,
    portfolio,
    position_view,
    timestamp,
    unavailable,
)
from fin_backend.database import DatabaseError, SnapshotReader
from fin_backend.deployment import DeploymentError, Manifest
from fin_backend.gateway import Gateway, Web3Gateway, RpcError
from fin_backend.repositories import Namespace, Repository
from fin_backend.schema_v1 import protocol_snapshots
from fin_backend.settings import Settings

LOG = logging.getLogger(__name__)
ERRORS: dict[int | str, dict[str, Any]] = {
    code: {"model": m.ErrorEnvelope} for code in (400, 404, 422, 429, 503)
}
Wallet = Annotated[str, Path(pattern=r"^0x[0-9a-fA-F]{40}$")]
Limit = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[str | None, Query(max_length=2048)]
ActivityKind = Literal[
    "Staked",
    "Withdrawn",
    "RewardClaimed",
    "ReferralRewardAccrued",
    "ReferralRewardClaimed",
    "FaucetClaimed",
]


class Cursors:
    def __init__(self, secret: bytes) -> None:
        self.secret = secret

    def encode(self, context: list[object], anchor: tuple[object, ...]) -> str:
        payload = json.dumps([context, anchor], separators=(",", ":")).encode()
        return (
            base64.urlsafe_b64encode(
                hmac.digest(self.secret, payload, "sha256") + payload
            )
            .decode()
            .rstrip("=")
        )

    def decode(self, value: str, context: list[object]) -> tuple[object, ...]:
        try:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
                raise ValueError
            data = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
            tag, payload = data[:32], data[32:]
            if not hmac.compare_digest(
                tag, hmac.digest(self.secret, payload, "sha256")
            ):
                raise ValueError
            actual, anchor = json.loads(payload)
            if (
                actual != context
                or not isinstance(anchor, list)
                or self.encode(context, tuple(anchor)) != value
            ):
                raise ValueError
            return tuple(anchor)
        except (ValueError, TypeError) as exc:
            raise ApiError(
                400,
                "invalid_cursor",
                "Cursor does not match the current snapshot or filters",
            ) from exc


def create_app(
    settings: Settings | None = None,
    gateway_factory: Callable[[Settings], Gateway] = Web3Gateway,
) -> FastAPI:
    config = settings or Settings.from_env()
    snapshots = SnapshotReader(config)
    manifest: Manifest | None = None
    balances = BalancesReader(config, gateway_factory)
    cursors = Cursors(
        config.cursor_secret.get_secret_value().encode()
        if config.cursor_secret
        else secrets.token_bytes(32)
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        nonlocal manifest
        try:
            manifest = Manifest.model_validate_json(config.manifest.read_bytes())
        except (ValueError, OSError):
            LOG.warning("fin_manifest_unavailable")
        yield
        manifest = None

    api = FastAPI(
        title="FIN read API",
        version="1.0.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
    )
    counters: dict[str, int] = {}
    window = -1
    rate_lock = Lock()

    def limited(peer: str) -> bool:
        nonlocal window
        with rate_lock:
            current = int(monotonic()) // 60
            if current != window:
                counters.clear()
                window = current
            key = peer if peer in counters or len(counters) < 4096 else ""
            count = counters.get(key, 0)
            if count >= config.api_requests_per_minute:
                return True
            counters[key] = count + 1
            return False

    def error(request: Request, fault: ApiError) -> JSONResponse:
        envelope = m.ErrorEnvelope(
            error=m.ErrorDetail(
                code=fault.code,
                message=fault.message,
                retryable=fault.status in (429, 503),
                requestId=request.state.request_id,
            )
        )
        return JSONResponse(
            envelope.model_dump(mode="json"),
            status_code=fault.status,
            headers={"Retry-After": "60"} if fault.status == 429 else None,
        )

    @api.middleware("http")
    async def request_boundary(
        request: Request, call_next: Callable[..., Any]
    ) -> Response:
        request.state.request_id = secrets.token_hex(16)
        peer = request.client.host if request.client else ""
        response: Response
        try:
            if request.url.path.startswith("/api/") and limited(peer):
                response = error(
                    request, ApiError(429, "rate_limited", "Request limit exceeded")
                )
            else:
                response = cast(Response, await call_next(request))
        except Exception as exc:
            LOG.error(
                "request_failed id=%s type=%s",
                request.state.request_id,
                type(exc).__name__,
            )
            response = error(
                request, ApiError(500, "internal_error", "Internal server error")
            )
        response.headers["X-Request-ID"] = request.state.request_id
        response.headers["Cache-Control"] = "no-store"
        return response

    @api.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return error(request, exc)

    @api.exception_handler(RequestValidationError)
    async def validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return error(
            request, ApiError(422, "validation_error", "Request inputs are invalid")
        )

    @api.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return error(
            request,
            ApiError(
                exc.status_code,
                "not_found" if exc.status_code == 404 else "http_error",
                "Route not found" if exc.status_code == 404 else "Request not allowed",
            ),
        )

    def snapshot() -> Iterator[Snapshot]:
        if manifest is None:
            raise unavailable()
        try:
            with snapshots.read() as conn:
                snap = Snapshot(
                    config, manifest, Repository(conn, Namespace.of(manifest))
                )
                balances.apply_health(snap)
                yield snap
        except (
            SQLAlchemyError,
            DatabaseError,
            RpcError,
            DeploymentError,
            OSError,
        ) as exc:
            raise unavailable() from exc

    def indexed(snap: Snapshot = Depends(snapshot)) -> Snapshot:
        snap.require()
        return snap

    @api.get("/health/live", operation_id="healthLive")
    async def live() -> m.Health:
        return m.Health(status="live")

    @api.get("/health/ready", operation_id="healthReady", responses={503: ERRORS[503]})
    def ready(snap: Snapshot = Depends(snapshot)) -> m.Health:
        if not snap.sync.ready:
            raise unavailable()
        return m.Health(status="ready")

    @api.get("/api/v1/system/status", operation_id="systemStatus", responses=ERRORS)
    @api.get("/api/v1/system/sync", operation_id="systemSync", responses=ERRORS)
    def sync(snap: Snapshot = Depends(snapshot)) -> m.Envelope[m.Sync]:
        return m.Envelope(data=snap.sync, meta=snap.meta)

    @api.get(
        "/api/v1/protocol/overview", operation_id="protocolOverview", responses=ERRORS
    )
    def overview(snap: Snapshot = Depends(indexed)) -> m.Envelope[m.Overview]:
        block = snap.meta.indexedBlock
        assert block is not None
        row = (
            snap.repo.connection.execute(
                protocol_snapshots.select()
                .where(
                    snap.repo._scope(protocol_snapshots),
                    protocol_snapshots.c.block_number <= block,
                )
                .order_by(protocol_snapshots.c.block_number.desc())
                .limit(1)
            )
            .mappings()
            .first()
        )
        if row is None:
            raise unavailable()
        first = min(
            record["deploymentBlock"]
            for record in snap.manifest.contracts.model_dump().values()
        )
        data = m.Overview(
            principalTvlRaw=str(row["principal"]),
            activeStakers=row["active_users"],
            cumulativeStakers=row["cumulative_users"],
            stakingPaidRaw=str(row["staking_paid"]),
            referralPaidRaw=str(row["referral_paid"]),
            fromBlock=first,
            throughBlock=block,
        )
        return m.Envelope(data=data, meta=snap.meta)

    @api.get("/api/v1/pools", operation_id="listPools", responses=ERRORS)
    def pools(snap: Snapshot = Depends(indexed)) -> m.Envelope[list[m.PoolView]]:
        return m.Envelope(data=[snap.pool(role) for role in ROLES], meta=snap.meta)

    @api.get("/api/v1/pools/{poolId}", operation_id="getPool", responses=ERRORS)
    def pool(poolId: str, snap: Snapshot = Depends(indexed)) -> m.Envelope[m.PoolView]:
        if poolId not in ROLES:
            raise ApiError(404, "pool_not_found", "Pool not found")
        return m.Envelope(data=snap.pool(cast(m.PoolId, poolId)), meta=snap.meta)

    @api.get(
        "/api/v1/users/{address}/portfolio",
        operation_id="userPortfolio",
        responses=ERRORS,
    )
    def user_portfolio(
        address: Wallet, snap: Snapshot = Depends(indexed)
    ) -> m.Envelope[m.Portfolio]:
        value, stale = balances.read(snap, address.lower())
        meta = snap.meta.model_copy(
            update={"isStale": snap.meta.isStale or stale, "consistency": "pinned"}
        )
        return m.Envelope(data=portfolio(snap, address.lower(), value), meta=meta)

    @api.get(
        "/api/v1/users/{address}/positions",
        operation_id="userPositions",
        responses=ERRORS,
    )
    def user_positions(
        address: Wallet,
        limit: Limit = 20,
        cursor: Cursor = None,
        pool: m.PoolId | None = None,
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[m.Page[m.PositionView]]:
        context: list[object] = [
            "positions",
            snap.manifest.deploymentId,
            snap.meta.blockHash,
            address.lower(),
            pool,
            limit,
        ]
        anchor = cursors.decode(cursor, context) if cursor is not None else None
        rows = snap.positions(address.lower(), pool)
        keyed = [
            ((row["opened_at"], row["position_id"], row["pool"]), row) for row in rows
        ]
        keyed.sort(key=lambda item: item[0], reverse=True)
        if anchor is not None:
            index = next((n for n, (key, _) in enumerate(keyed) if key == anchor), None)
            if index is None:
                raise ApiError(400, "invalid_cursor", "Cursor position is unavailable")
            keyed = keyed[index + 1 :]
        configs = snap.pool_rows
        items = [
            position_view(row, configs[row["pool"]], snap.at)
            for _, row in keyed[:limit]
        ]
        next_cursor = (
            cursors.encode(context, keyed[limit - 1][0]) if len(keyed) > limit else None
        )
        return m.Envelope(
            data=m.Page(items=items, nextCursor=next_cursor), meta=snap.meta
        )

    @api.get(
        "/api/v1/users/{address}/rewards", operation_id="userRewards", responses=ERRORS
    )
    def user_rewards(
        address: Wallet, snap: Snapshot = Depends(indexed)
    ) -> m.Envelope[list[m.Rewards]]:
        wallet = address.lower()
        return m.Envelope(
            data=snap.rewards(wallet, snap.positions(wallet)), meta=snap.meta
        )

    @api.get(
        "/api/v1/users/{address}/activity",
        operation_id="userActivity",
        responses=ERRORS,
    )
    def user_activity(
        address: Wallet,
        limit: Limit = 20,
        cursor: Cursor = None,
        pool: m.PoolId | None = None,
        kind: ActivityKind | None = None,
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[m.Page[m.Activity]]:
        context: list[object] = [
            "activity",
            snap.manifest.deploymentId,
            snap.meta.blockHash,
            address.lower(),
            pool,
            kind,
            limit,
        ]
        anchor = (
            cast(tuple[int, int, int], cursors.decode(cursor, context))
            if cursor is not None
            else None
        )
        rows = snap.activity(address.lower(), pool, kind, anchor, limit + 1)
        items = [
            m.Activity(
                kind=row["kind"],
                poolId=row["pool"],
                positionId=str(row["position_id"])
                if row["position_id"] is not None
                else None,
                txHash=row["tx_hash"],
                logIndex=row["log_index"],
                block=row["block_number"],
                amountRaw=str(row["amount"]),
                timestamp=timestamp(row["timestamp"]),
            )
            for row in rows[:limit]
        ]
        next_cursor = None
        if len(rows) > limit:
            tail = rows[limit - 1]
            next_cursor = cursors.encode(
                context, (tail["block_number"], tail["tx_index"], tail["log_index"])
            )
        return m.Envelope(
            data=m.Page(items=items, nextCursor=next_cursor), meta=snap.meta
        )

    @api.get(
        "/api/v1/users/{address}/referrals",
        operation_id="userReferrals",
        responses=ERRORS,
    )
    def user_referrals(
        address: Wallet, snap: Snapshot = Depends(indexed)
    ) -> m.Envelope[m.Referrals]:
        return m.Envelope(data=snap.referrals(address.lower()), meta=snap.meta)

    def series_context(snap: Snapshot, name: str, period: a.Period) -> list[object]:
        return [name, snap.manifest.deploymentId, snap.meta.blockHash, period]

    def daily_response(
        snap: Snapshot, name: a.Series, period: a.Period, cursor: str | None
    ) -> m.Envelope[a.History]:
        context = series_context(snap, name, period)
        after = (
            cast(int, cursors.decode(cursor, context)[0])
            if cursor is not None
            else None
        )
        items, next_day = a.history(snap, name, period, after)
        return m.Envelope(
            meta=snap.meta,
            data=a.History(
                series=name,
                range=period,
                items=items,
                nextCursor=cursors.encode(context, (next_day,))
                if next_day is not None
                else None,
            ),
        )

    @api.get(
        "/api/v1/pools/{poolId}/history", operation_id="poolHistory", responses=ERRORS
    )
    def pool_history(
        poolId: str,
        period: Annotated[a.Period, Query(alias="range")] = "30D",
        cursor: Cursor = None,
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[a.History]:
        if poolId not in ROLES:
            raise ApiError(404, "pool_not_found", "Pool not found")
        return daily_response(snap, cast(m.PoolId, poolId), period, cursor)

    @api.get("/api/v1/analytics/tvl", operation_id="analyticsTvl", responses=ERRORS)
    def tvl(
        period: Annotated[a.Period, Query(alias="range")] = "30D",
        cursor: Cursor = None,
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[a.History]:
        return daily_response(snap, "protocol", period, cursor)

    @api.get(
        "/api/v1/analytics/performance",
        operation_id="analyticsPerformance",
        responses=ERRORS,
    )
    def performance(
        period: Annotated[a.Period, Query(alias="range")] = "30D",
        cursor: Cursor = None,
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[a.Performance]:
        context = series_context(snap, "performance", period)
        after = (
            cast(int, cursors.decode(cursor, context)[0])
            if cursor is not None
            else None
        )
        result = a.performance(snap, period, after)
        if result.nextCursor is not None:
            result.nextCursor = cursors.encode(context, (int(result.nextCursor),))
        return m.Envelope(data=result, meta=snap.meta)

    @api.get(
        "/api/v1/users/{address}/points", operation_id="userPoints", responses=ERRORS
    )
    def user_points(
        address: Wallet, snap: Snapshot = Depends(indexed)
    ) -> m.Envelope[a.Points]:
        return m.Envelope(data=a.wallet_points(snap, address.lower()), meta=snap.meta)

    @api.get("/api/v1/admin/overview", operation_id="adminOverview", responses=ERRORS)
    def admin_overview(
        snap: Snapshot = Depends(indexed),
    ) -> m.Envelope[a.AdminOverview]:
        totals = overview(snap).data
        return m.Envelope(
            data=a.AdminOverview(
                sync=snap.sync,
                pools=[snap.pool(role) for role in ROLES],
                activeStakers=totals.activeStakers,
                cumulativeStakers=totals.cumulativeStakers,
            ),
            meta=snap.meta,
        )

    @api.get(
        "/api/v1/users/{address}/activity.csv",
        operation_id="userActivityCsv",
        response_class=StreamingResponse,
        responses={
            **ERRORS,
            200: {"content": {"text/csv": {"schema": {"type": "string"}}}},
        },
    )
    def activity_csv(
        address: Wallet,
        limit: Limit = 20,
        cursor: Cursor = None,
        pool: m.PoolId | None = None,
        kind: ActivityKind | None = None,
        snap: Snapshot = Depends(indexed),
    ) -> StreamingResponse:
        page = user_activity(address, limit, cursor, pool, kind, snap).data
        headers = {"Content-Disposition": 'attachment; filename="fin-activity.csv"'}
        if page.nextCursor is not None:
            headers["X-Next-Cursor"] = page.nextCursor
        return StreamingResponse(
            csv_rows(page.items), media_type="text/csv", headers=headers
        )

    api.add_middleware(
        CORSMiddleware,
        allow_origins=[
            origin.strip()
            for origin in config.cors_origins.split(",")
            if origin.strip()
        ],
        allow_methods=["GET"],
        allow_headers=[],
        expose_headers=["X-Request-ID", "X-Next-Cursor"],
        allow_credentials=False,
    )
    return api


def openapi_bytes() -> bytes:
    schema = create_app(Settings()).openapi()
    return (json.dumps(schema, indent=2, sort_keys=True) + "\n").encode()


def csv_cell(value: object) -> str:
    cell = str(value) if value is not None else ""
    if cell.startswith(("\t", "\r", "\n")) or cell.lstrip().startswith(
        ("=", "+", "-", "@")
    ):
        return "'" + cell
    return cell


def csv_rows(items: list[m.Activity]) -> Iterator[str]:
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(m.Activity.model_fields)
    yield output.getvalue()
    for item in items:
        output.seek(0)
        output.truncate()
        writer.writerow(
            [csv_cell(value) for value in item.model_dump(mode="json").values()]
        )
        yield output.getvalue()


if __name__ == "__main__":
    target = Settings.from_env().root / "shared/schemas/openapi.json"
    target.write_bytes(openapi_bytes())
