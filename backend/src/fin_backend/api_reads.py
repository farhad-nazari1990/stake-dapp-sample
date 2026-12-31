"""Read-only snapshot, pinned balance and portfolio queries."""

from collections import OrderedDict
from collections.abc import Callable
from datetime import UTC, datetime
from threading import Lock

from sqlalchemy import RowMapping, select, tuple_
from web3.exceptions import BlockNotFound

from fin_backend import api_models as m
from fin_backend.deployment import Manifest, ZERO, encoded
from fin_backend.gateway import Gateway, RpcError
from fin_backend.projection import preview
from fin_backend.repositories import Repository
from fin_backend.schema_v1 import (
    activities,
    deployments,
    pools,
    positions,
    referral_credits,
    referrals,
    reward_claims,
)
from fin_backend.settings import Settings
from fin_backend.worker import health

ROLES: tuple[m.PoolId, ...] = ("flexible", "locked")
TRANSIENT = {"timeout", "connection failed", "rate limited", "upstream unavailable"}
SAFE_STALE = TRANSIENT | {"confirmed head lag"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str) -> None:
        self.status, self.code, self.message = status, code, message


def unavailable() -> ApiError:
    return ApiError(
        503, "unavailable", "A verified snapshot or pinned value is unavailable"
    )


def utc(seconds: int | None) -> datetime | None:
    return datetime.fromtimestamp(seconds, UTC) if seconds is not None else None


def timestamp(seconds: int) -> datetime:
    return datetime.fromtimestamp(seconds, UTC)


class Snapshot:
    def __init__(
        self, settings: Settings, manifest: Manifest, repo: Repository
    ) -> None:
        self.manifest, self.repo = manifest, repo
        registered = repo.read(deployments)
        if (
            not registered
            or registered[0]["manifest_json"] != encoded(manifest.model_dump()).decode()
        ):
            raise unavailable()
        state = health(settings, manifest, snapshot=repo.connection)
        self.usable = state["verifiedSnapshot"] and (
            state["degradedReason"] is None or state["degradedReason"] in SAFE_STALE
        )
        # Expose a stable reason, not arbitrary diagnostics from the worker.
        if state["degradedReason"] and state["degradedReason"] not in SAFE_STALE | {
            "rebuilding",
            "not verified",
            "awaiting confirmed setup",
        }:
            state["degradedReason"] = "verification failed"
        self.as_of: int | None = state["dataAsOf"]
        state["dataAsOf"] = utc(self.as_of)
        state["lastSuccessfulPoll"] = utc(state["lastSuccessfulPoll"])
        self.sync = m.Sync.model_validate(state)
        self.meta = m.Meta(
            chainId=manifest.chainId,
            deploymentVersion=manifest.deploymentVersion,
            indexedBlock=self.sync.indexedBlock,
            blockHash=self.sync.indexedHash,
            dataAsOf=self.sync.dataAsOf,
            isStale=self.sync.stale,
        )

    def require(self) -> None:
        if not self.usable or self.meta.dataAsOf is None:
            raise unavailable()

    @property
    def at(self) -> int:
        assert self.as_of is not None
        return self.as_of

    @property
    def pool_rows(self) -> dict[str, RowMapping]:
        return {row["pool"]: row for row in self.repo.read(pools)}

    def pool(self, role: m.PoolId) -> m.PoolView:
        row = self.pool_rows[role]
        return m.PoolView(
            poolId=role,
            address=getattr(self.manifest.contracts, role).address,
            aprBps=row["apr_bps"],
            currentAprBps=apr(row, self.at),
            referralBps=row["referral_bps"],
            minStakeRaw=str(row["min_stake"]),
            capacityRaw=str(row["capacity"]),
            stakedRaw=str(row["total_principal"]),
            capacityRemainingRaw=str(row["capacity"] - row["total_principal"]),
            lockDuration=row["lock_duration"],
            rewardStart=timestamp(row["reward_start"]),
            rewardEnd=timestamp(row["reward_end"]),
            maxActivePositions=row["max_active_positions"],
            activePositionCount=row["active_count"],
            depositsPaused=row["deposits_paused"],
            budget=m.Budget(
                stakingFundedRaw=str(row["staking_funded"]),
                stakingPaidRaw=str(row["staking_paid"]),
                referralFundedRaw=str(row["referral_funded"]),
                referralPaidRaw=str(row["referral_paid"]),
                referralOutstandingRaw=str(row["referral_outstanding"]),
            ),
        )

    def positions(self, wallet: str, role: m.PoolId | None = None) -> list[RowMapping]:
        filters = [positions.c.owner == wallet]
        if role is not None:
            filters.append(positions.c.pool == role)
        return self.repo.read(positions, *filters)

    def rewards(self, wallet: str, rows: list[RowMapping]) -> list[m.Rewards]:
        paid = self.repo.read(reward_claims, reward_claims.c.wallet == wallet)
        credits = {
            r["pool"]: r
            for r in self.repo.read(
                referral_credits, referral_credits.c.wallet == wallet
            )
        }
        configs = self.pool_rows
        return [
            m.Rewards(
                poolId=role,
                stakingPaidRaw=str(
                    sum(
                        r["amount"]
                        for r in paid
                        if r["pool"] == role and r["kind"] == "staking"
                    )
                ),
                stakingUnclaimedRaw=str(
                    sum(
                        preview(r, configs[role], self.at)[0]
                        for r in rows
                        if r["pool"] == role
                    )
                ),
                referralPaidRaw=str(credits[role]["paid"] if role in credits else 0),
                referralUnclaimedRaw=str(
                    credits[role]["outstanding"] if role in credits else 0
                ),
            )
            for role in ROLES
        ]

    def referrals(self, wallet: str) -> m.Referrals:
        bound = self.repo.read(referrals, referrals.c.wallet == wallet)
        direct = select(referrals.c.wallet).where(
            self.repo._scope(referrals), referrals.c.referrer == wallet
        )
        members = self.repo.connection.execute(direct).scalars().all()
        referred = self.repo.read(positions, positions.c.owner.in_(direct))
        deposits = self.repo.read(
            activities, activities.c.wallet.in_(direct), activities.c.kind == "Staked"
        )
        credits = {
            r["pool"]: r
            for r in self.repo.read(
                referral_credits, referral_credits.c.wallet == wallet
            )
        }
        referrer = bound[0]["referrer"] if bound else None
        return m.Referrals(
            referrer=None if referrer == ZERO else referrer,
            directUsers=len(members),
            activeReferrals=len({r["owner"] for r in referred if not r["closed"]}),
            pools=[
                m.ReferralPool(
                    poolId=role,
                    grossReferredDepositsRaw=str(
                        sum(r["amount"] for r in deposits if r["pool"] == role)
                    ),
                    referredTvlRaw=str(
                        sum(r["principal"] for r in referred if r["pool"] == role)
                    ),
                    earnedRaw=str(credits[role]["earned"] if role in credits else 0),
                    paidRaw=str(credits[role]["paid"] if role in credits else 0),
                    outstandingRaw=str(
                        credits[role]["outstanding"] if role in credits else 0
                    ),
                )
                for role in ROLES
            ],
        )

    def activity(
        self,
        wallet: str,
        pool: m.PoolId | None,
        kind: str | None,
        after: tuple[int, int, int] | None,
        limit: int,
    ) -> list[RowMapping]:
        cols = activities.c.block_number, activities.c.tx_index, activities.c.log_index
        query = select(activities).where(
            self.repo._scope(activities), activities.c.wallet == wallet
        )
        if pool is not None:
            query = query.where(activities.c.pool == pool)
        if kind is not None:
            query = query.where(activities.c.kind == kind)
        if after is not None:
            query = query.where(tuple_(*cols) < after)
        return list(
            self.repo.connection.execute(
                query.order_by(*(col.desc() for col in cols)).limit(limit)
            ).mappings()
        )


def apr(pool: RowMapping, at: int) -> int:
    return (
        int(pool["apr_bps"]) if pool["reward_start"] <= at < pool["reward_end"] else 0
    )


def position_view(row: RowMapping, pool: RowMapping, at: int) -> m.PositionView:
    earned = preview(row, pool, at)[0]
    locked = at < row["unlock_at"]
    return m.PositionView(
        poolId=row["pool"],
        positionId=str(row["position_id"]),
        principalRaw=str(row["principal"]),
        earnedRaw=str(earned),
        withdrawableRaw=str(0 if locked else row["principal"]),
        openedAt=timestamp(row["opened_at"]),
        unlockAt=timestamp(row["unlock_at"]),
        status=("CLOSED" if earned else "SETTLED")
        if row["closed"]
        else ("LOCKED" if locked else "ACTIVE"),
    )


class BalancesReader:
    """Small cache keyed by canonical hash; no head balance fallback."""

    def __init__(
        self, settings: Settings, factory: Callable[[Settings], Gateway]
    ) -> None:
        self.settings, self.factory = settings, factory
        self.gateway: Gateway | None = None
        self.cache: OrderedDict[tuple[str, str, str], int] = OrderedDict()
        self.lock = Lock()
        self.failure: tuple[str, str, bool] | None = None

    def apply_health(self, snapshot: Snapshot) -> None:
        fault = self.failure
        if fault is None or fault[:2] != (
            snapshot.manifest.deploymentId,
            snapshot.meta.blockHash,
        ):
            return
        if fault[2]:
            snapshot.usable = False
        snapshot.sync = snapshot.sync.model_copy(
            update={
                "ready": False,
                "stale": True,
                "reconciled": False,
                "degradedReason": "indexed block is no longer canonical"
                if fault[2]
                else "pinned RPC unavailable",
            }
        )
        snapshot.meta = snapshot.meta.model_copy(update={"isStale": True})

    def read(self, snapshot: Snapshot, wallet: str) -> tuple[int, bool]:
        meta = snapshot.meta
        assert meta.blockHash is not None and meta.indexedBlock is not None
        key = snapshot.manifest.deploymentId, meta.blockHash, wallet
        # Serialize RPC balance work and lazy gateway initialization.
        if not self.lock.acquire(blocking=False):
            raise unavailable()
        try:
            try:
                if self.gateway is None:
                    self.gateway = self.factory(self.settings)
                if self.gateway.manifest != snapshot.manifest:
                    raise unavailable()
                reader = self.gateway.pin(meta.indexedBlock, meta.blockHash)
                value = reader.balance(wallet)
            except RpcError as exc:
                orphaned = exc.kind == "pinned block hash mismatch"
                self.failure = (*key[:2], orphaned)
                if exc.kind in TRANSIENT and key in self.cache:
                    self.cache.move_to_end(key)
                    return self.cache[key], True
                raise unavailable() from exc
            except BlockNotFound as exc:
                self.failure = (*key[:2], True)
                raise unavailable() from exc
            self.failure = None
            self.cache[key] = value
            self.cache.move_to_end(key)
            if len(self.cache) > 1024:
                self.cache.popitem(last=False)
            return value, False
        finally:
            self.lock.release()


def portfolio(snapshot: Snapshot, wallet: str, available: int) -> m.Portfolio:
    rows = snapshot.positions(wallet)
    rewards = snapshot.rewards(wallet, rows)
    configs = snapshot.pool_rows
    principal = sum(row["principal"] for row in rows)
    weighted = sum(
        row["principal"] * apr(configs[row["pool"]], snapshot.at) for row in rows
    )
    return m.Portfolio(
        wallet=wallet,
        token=snapshot.manifest.contracts.token.address,
        positionCount=len(rows),
        activePositionCount=sum(not row["closed"] for row in rows),
        weightedAprBps=weighted // principal if principal else None,
        balances=m.Balances(
            availableRaw=str(available),
            stakedRaw=str(principal),
            claimableRewardsRaw=str(
                sum(int(reward.stakingUnclaimedRaw) for reward in rewards)
            ),
            claimableReferralRaw=str(
                sum(int(reward.referralUnclaimedRaw) for reward in rewards)
            ),
        ),
    )
