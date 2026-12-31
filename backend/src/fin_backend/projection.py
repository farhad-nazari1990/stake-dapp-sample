"""Event-derived financial state. All mutations use the ingestion transaction."""

from typing import Any
from sqlalchemy import Table, ColumnElement, RowMapping, select
from fin_backend.analytics_projection import (
    daily_close,
    first_stake_points,
    pool_user_count,
    principal_change,
    protocol_user_count,
)
from fin_backend.deployment import Manifest, ZERO
from fin_backend.gateway import BlockReader, Position, BudgetState
from fin_backend.ingestion import Event, IngestionError
from fin_backend.repositories import Repository
from fin_backend.schema_analytics import daily_snapshots
from fin_backend.schema_v1 import (
    activities,
    pools,
    positions,
    referrals,
    referral_credits,
    reward_claims,
    pool_snapshots,
    protocol_snapshots,
    points_ledger,
)

DERIVED = (
    activities,
    reward_claims,
    referral_credits,
    referrals,
    positions,
    pools,
    pool_snapshots,
    protocol_snapshots,
    daily_snapshots,
    points_ledger,
)


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise IngestionError(reason)


def preview(row: RowMapping, pool: RowMapping, timestamp: int) -> tuple[int, int, int]:
    last = row["last_accrual_time"]
    if row["closed"]:
        return row["accrued_rewards"], 0, last
    through = min(timestamp, pool["reward_end"])
    check(through >= last, "accrual time moved backwards")
    reward, carry = divmod(
        row["principal"] * pool["apr_bps"] * (through - last) + row["reward_remainder"],
        315_360_000_000,
    )
    return row["accrued_rewards"] + reward, carry, through


def update(
    repo: Repository, table: Table, *where: ColumnElement[bool], **values: Any
) -> None:
    result = repo.connection.execute(
        table.update().where(repo._scope(table), *where).values(**values)
    )
    check(result.rowcount == 1, "missing projection row")


class Projector:
    def __init__(self, manifest: Manifest):
        self.manifest = manifest

    def __call__(self, repo: Repository, event: Event) -> None:
        name, role, args, log = event.name, event.role, event.arguments, event.log
        if event.standard or name in {"PoolAuthorized", "RegistryFrozen"}:
            return
        block = dict(block_number=log.block_number, block_hash=log.block_hash)
        if name == "FirstStakeRegistered":
            referrer = str(args["referrer"])
            first_stake_points(
                repo,
                str(args["user"]),
                None if referrer == ZERO else referrer,
                event.timestamp,
            )
            repo.insert(
                referrals, wallet=args["user"], referrer=args["referrer"], **block
            )
            return
        pool_key = pools.c.pool == role
        if name == "BudgetsFunded":
            config = getattr(self.manifest.poolConfig, role)
            previous = repo.read(pools, pool_key)
            if not previous:
                repo.insert(
                    pools,
                    pool=role,
                    apr_bps=config.aprBps,
                    referral_bps=config.referralBps,
                    lock_duration=config.lockDuration,
                    reward_start=0,
                    reward_end=0,
                    min_stake=int(config.minStake),
                    capacity=int(config.capacity),
                    max_active_positions=config.maxActivePositions,
                    deposits_paused=False,
                    total_principal=0,
                    active_count=0,
                    staking_paid=0,
                    referral_paid=0,
                    referral_outstanding=0,
                    staking_funded=args["stakingAmount"],
                    referral_funded=args["referralAmount"],
                )
            else:
                update(
                    repo,
                    pools,
                    pool_key,
                    staking_funded=previous[0]["staking_funded"]
                    + args["stakingAmount"],
                    referral_funded=previous[0]["referral_funded"]
                    + args["referralAmount"],
                )
            return
        if name == "PoolActivated":
            update(
                repo,
                pools,
                pool_key,
                reward_start=args["rewardStart"],
                reward_end=args["rewardEnd"],
            )
            return
        if name == "DepositsPauseChanged":
            update(repo, pools, pool_key, deposits_paused=args["paused"])
            return

        wallet = str(args.get("user", args.get("referrer")))
        identifier = args.get("positionId")
        amount = int(args.get("amount", 0))
        key = dict(
            **block,
            tx_hash=log.tx_hash,
            log_index=log.log_index,
            wallet=wallet,
            position_id=identifier,
            pool=None if role == "faucet" else role,
        )
        if name != "PositionClosed":
            repo.insert(
                activities,
                **key,
                kind=name,
                amount=amount,
                tx_index=log.tx_index,
                timestamp=event.timestamp,
            )
        if name == "FaucetClaimed":
            return
        (pool,) = repo.read(pools, pool_key)
        if name == "Staked":
            check(
                bool(repo.read(referrals, referrals.c.wallet == wallet)),
                "missing first stake binding",
            )
            principal_change(repo, wallet, amount, event.timestamp)
            repo.insert(
                positions,
                pool=role,
                position_id=identifier,
                owner=wallet,
                principal=amount,
                opened_at=event.timestamp,
                last_accrual_time=event.timestamp,
                unlock_at=args["unlockAt"],
                accrued_rewards=0,
                reward_remainder=0,
                closed=False,
            )
            update(
                repo,
                pools,
                pool_key,
                total_principal=pool["total_principal"] + amount,
                active_count=pool["active_count"] + 1,
            )
            return
        if name in {"ReferralRewardAccrued", "ReferralRewardClaimed"}:
            conditions = (
                referral_credits.c.pool == role,
                referral_credits.c.wallet == wallet,
            )
            rows = repo.read(referral_credits, *conditions)
            if name == "ReferralRewardAccrued":
                (binding,) = repo.read(
                    referrals, referrals.c.wallet == args["referredUser"]
                )
                check(binding["referrer"] == wallet, "incorrect referral attribution")
                if rows:
                    update(
                        repo,
                        referral_credits,
                        *conditions,
                        earned=rows[0]["earned"] + amount,
                        outstanding=rows[0]["outstanding"] + amount,
                    )
                else:
                    repo.insert(
                        referral_credits,
                        pool=role,
                        wallet=wallet,
                        earned=amount,
                        paid=0,
                        outstanding=amount,
                    )
                update(
                    repo,
                    pools,
                    pool_key,
                    referral_outstanding=pool["referral_outstanding"] + amount,
                )
            else:
                check(
                    bool(rows) and rows[0]["outstanding"] == amount,
                    "incorrect referral pull",
                )
                update(
                    repo,
                    referral_credits,
                    *conditions,
                    paid=rows[0]["paid"] + amount,
                    outstanding=0,
                )
                update(
                    repo,
                    pools,
                    pool_key,
                    referral_paid=pool["referral_paid"] + amount,
                    referral_outstanding=pool["referral_outstanding"] - amount,
                )
                repo.insert(reward_claims, **key, kind="referral", amount=amount)
            return

        position_key = (positions.c.pool == role, positions.c.position_id == identifier)
        (row,) = repo.read(positions, *position_key)
        check(row["owner"] == wallet, "position owner mismatch")
        accrued, carry, through = preview(row, pool, event.timestamp)
        if name == "PositionClosed":
            check(
                row["closed"] and accrued == args["unclaimedRewards"],
                "incorrect closure",
            )
        elif name == "Withdrawn":
            principal_change(repo, wallet, -amount, event.timestamp)
            remaining = row["principal"] - amount
            check(remaining == args["remainingPrincipal"], "incorrect withdrawal")
            update(
                repo,
                positions,
                *position_key,
                principal=remaining,
                closed=remaining == 0,
                accrued_rewards=accrued,
                reward_remainder=carry if remaining else 0,
                last_accrual_time=through,
            )
            update(
                repo,
                pools,
                pool_key,
                total_principal=pool["total_principal"] - amount,
                active_count=pool["active_count"] - int(not remaining),
            )
        elif name == "RewardClaimed":
            check(amount == accrued, "incorrect reward claim")
            update(
                repo,
                positions,
                *position_key,
                accrued_rewards=0,
                reward_remainder=carry,
                last_accrual_time=through,
            )
            update(repo, pools, pool_key, staking_paid=pool["staking_paid"] + amount)
            repo.insert(reward_claims, **key, kind="staking", amount=amount)
        else:
            raise IngestionError("unsupported projection event")


def snapshot(repo: Repository, event: Event) -> None:
    """One end-of-block snapshot per protocol change, independent of batch boundaries."""
    block = dict(
        block_number=event.log.block_number,
        block_hash=event.log.block_hash,
        timestamp=event.timestamp,
    )
    totals = repo.read(pools)
    if not totals:
        return
    wallets: set[str] = set()
    deposits = withdrawals = 0
    for pool in totals:
        role = pool["pool"]
        active = set(
            repo.connection.execute(
                select(positions.c.owner)
                .where(
                    repo._scope(positions),
                    positions.c.pool == role,
                    positions.c.closed.is_(False),
                )
                .distinct()
            ).scalars()
        )
        wallets.update(active)
        flows = repo.read(
            activities,
            activities.c.pool == role,
            activities.c.block_number == event.log.block_number,
        )
        gross_deposits = sum(row["amount"] for row in flows if row["kind"] == "Staked")
        gross_withdrawals = sum(
            row["amount"] for row in flows if row["kind"] == "Withdrawn"
        )
        deposits += gross_deposits
        withdrawals += gross_withdrawals
        daily_close(
            repo,
            role,
            event.timestamp,
            event.log.block_number,
            principal=pool["total_principal"],
            deposits=gross_deposits,
            withdrawals=gross_withdrawals,
            active=len(active),
            cumulative=pool_user_count(repo, role),
        )
        repo.insert(
            pool_snapshots,
            **block,
            pool=role,
            principal=pool["total_principal"],
            gross_deposits=gross_deposits,
            gross_withdrawals=gross_withdrawals,
            active_users=len(active),
            active_positions=pool["active_count"],
            staking_paid=pool["staking_paid"],
            referral_paid=pool["referral_paid"],
        )
    cumulative = protocol_user_count(repo)
    principal = sum(p["total_principal"] for p in totals)
    daily_close(
        repo,
        "protocol",
        event.timestamp,
        event.log.block_number,
        principal=principal,
        deposits=deposits,
        withdrawals=withdrawals,
        active=len(wallets),
        cumulative=cumulative,
    )
    repo.insert(
        protocol_snapshots,
        **block,
        principal=principal,
        active_users=len(wallets),
        cumulative_users=cumulative,
        staking_paid=sum(p["staking_paid"] for p in totals),
        referral_paid=sum(p["referral_paid"] for p in totals),
    )


def reconcile(
    repo: Repository,
    pinned: BlockReader,
    manifest: Manifest,
    *,
    exhaustive: bool = False,
) -> None:
    bindings = {row["wallet"]: row["referrer"] for row in repo.read(referrals)}
    for role in ("flexible", "locked"):
        (pool,) = repo.read(pools, pools.c.pool == role)
        config = pinned.pool_config(role)
        check(
            (
                config.reward_start,
                config.reward_end,
                config.deposits_paused,
                config.apr_bps,
            )
            == (
                pool["reward_start"],
                pool["reward_end"],
                pool["deposits_paused"],
                pool["apr_bps"],
            ),
            f"{role} configuration mismatch",
        )
        budget = BudgetState(*(pool[field] for field in BudgetState._fields))
        check(budget == pinned.budget(role), f"{role} budget mismatch")
        total = pool["total_principal"]
        check(total == pinned.total_staked(role), f"{role} principal mismatch")
        check(
            pinned.balance(getattr(manifest.contracts, role).address)
            >= total
            + budget.staking_funded
            - budget.staking_paid
            + budget.referral_funded
            - budget.referral_paid,
            f"{role} insufficient balance",
        )
        rows = repo.read(positions, positions.c.pool == role)
        check(
            sum(row["principal"] for row in rows) == total,
            f"{role} position sum mismatch",
        )
        check(
            sum(not row["closed"] for row in rows) == pool["active_count"],
            f"{role} active count mismatch",
        )
        credits = repo.read(referral_credits, referral_credits.c.pool == role)
        check(
            sum(row["outstanding"] for row in credits) == budget.referral_outstanding
            and sum(row["paid"] for row in credits) == budget.referral_paid,
            f"{role} credit totals mismatch",
        )
        # Aggregate before division: the contract carries fractions per pool/referrer.
        referred: dict[str, int] = {}
        paid: dict[str, int] = {}
        staking_paid = 0
        for claim in repo.read(reward_claims, reward_claims.c.pool == role):
            wallet = claim["wallet"]
            if claim["kind"] == "staking":
                staking_paid += claim["amount"]
                referrer = bindings[wallet]
                if referrer != ZERO:
                    referred[referrer] = referred.get(referrer, 0) + claim["amount"]
            else:
                paid[wallet] = paid.get(wallet, 0) + claim["amount"]
        expected = {
            wallet: amount * config.referral_bps // 10000
            for wallet, amount in referred.items()
            if amount * config.referral_bps >= 10000
        }
        check(
            staking_paid == budget.staking_paid
            and expected == {row["wallet"]: row["earned"] for row in credits}
            and sum(paid.values()) == budget.referral_paid,
            f"{role} payout history mismatch",
        )
        for credit in credits:
            check(
                credit["earned"] == credit["paid"] + credit["outstanding"]
                and paid.get(credit["wallet"], 0) == credit["paid"],
                f"{role} referral accounting mismatch",
            )
        check(
            sum(preview(row, pool, pinned.header.timestamp)[0] for row in rows)
            + staking_paid
            <= budget.staking_funded,
            f"{role} staking liability mismatch",
        )
        for credit in credits if exhaustive else credits[:16]:
            check(
                credit["outstanding"] == pinned.referral_credit(role, credit["wallet"]),
                f"{role} credit mismatch",
            )
        for row in rows if exhaustive else rows[:16]:
            identifier = row["position_id"]
            stored = Position(*(row[field] for field in Position._fields))
            check(
                stored == pinned.position(role, identifier),
                f"{role} position {identifier} mismatch",
            )
            expected_exit = (
                stored.principal if pinned.header.timestamp >= stored.unlock_at else 0
            )
            check(
                expected_exit == pinned.withdrawable(role, identifier),
                f"{role} exit {identifier} mismatch",
            )
            check(
                preview(row, pool, pinned.header.timestamp)[0]
                == pinned.earned(role, identifier),
                f"{role} earned {identifier} mismatch",
            )
