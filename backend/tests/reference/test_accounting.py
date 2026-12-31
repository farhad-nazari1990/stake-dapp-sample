import json

import pytest
from pydantic import ValidationError

from .model import CAP, DENOMINATOR, FIN, MINIMUM, YEAR, Pool, accrue, points, referral
from .schema import ROOT, SCHEMA, Accounting, Segment

DATA = Accounting.model_validate_json(
    (ROOT / "shared/fixtures/accounting-v1.json").read_bytes()
)


def test_schema_and_source() -> None:
    assert json.loads(SCHEMA.read_bytes()) == Accounting.model_json_schema()
    assert DATA.model_dump(exclude={"demo", "sequences"}) == json.loads(
        (ROOT / "backend-plan/vectors.json").read_bytes()
    )


@pytest.mark.parametrize(
    "bad",
    [
        0,
        True,
        None,
        1.5,
        "",
        "00",
        "-1",
        "+1",
        "1.0",
        "1e2",
        " 1",
        "1\n",
        "١",
        "9" * 79,
    ],
)
def test_bad_units(bad: object) -> None:
    with pytest.raises(ValidationError):
        Segment.model_validate(dict(principalRaw=bad, seconds=0, newRaw="0", carry="0"))


def test_vectors() -> None:
    for case in DATA.cases:
        total = credit = carry = residual = 0
        for step in case.segments:
            earned, carry = accrue(
                int(step.principalRaw), case.aprBps, step.seconds, carry
            )
            assert (str(earned), str(carry)) == (step.newRaw, step.carry)
            added, residual = referral(earned, residual)
            credit += added
            total += earned
        assert (str(total), str(credit)) == (case.totalRaw, case.referralRaw)
        assert residual == total % 10 * 1000


def test_demo() -> None:
    demo = DATA.demo
    wallet, principal, history = map(int, demo.initial)
    assert (wallet, principal, history) == (100 * FIN, 25 * FIN, 5 * FIN // 4)
    amount = int(demo.depositRaw)
    assert amount == 41 * FIN // 4
    for change, expected in [
        (amount, demo.afterDeposit),
        (-amount, demo.afterReversal),
    ]:
        wallet -= change
        principal += change
        assert (str(wallet), str(principal), str(history)) == expected


def test_sequences() -> None:
    assert {s.pool for s in DATA.sequences} == {"flexible", "locked"}
    for sequence in DATA.sequences:
        pool = Pool(500 if sequence.pool == "flexible" else 800)
        key = 0
        last = 0
        for step in sequence.steps:
            assert step.at >= last
            last = step.at
            amount = int(step.amountRaw)
            paid = 0
            if step.op == "stake":
                key = pool.stake("alice", amount, last)
            elif step.op == "withdraw":
                pool.settle(key, "alice", last, amount)
            else:
                assert amount == 0
                paid = pool.settle(key, "alice", last)
            position = pool.positions[key]
            assert (str(position.earned), str(paid), position.status(last)) == (
                step.earnedRaw,
                step.paidRaw,
                step.status,
            )
        assert position.status(last) == "SETTLED"


@pytest.mark.parametrize(
    "bps,lock,stake_budget,ref_budget,maximum",
    [(500, 0, 300000, 40000, 250000), (800, 300, 500000, 60000, 400000)],
)
def test_budget_and_window(
    bps: int, lock: int, stake_budget: int, ref_budget: int, maximum: int
) -> None:
    pool = Pool(bps)
    for at in [-1, YEAR, YEAR - lock + 1]:
        with pytest.raises(ValueError):
            pool.stake("alice", MINIMUM, at)
    pool.stake("alice", MINIMUM, YEAR - max(lock, 1))
    pool = Pool(bps)
    key = pool.stake("alice", CAP, 0)
    with pytest.raises(ValueError):
        pool.stake("bob", MINIMUM, 0)
    assert CAP * bps * YEAR + DENOMINATOR - 1 < 2**256
    assert pool.preview(key, YEAR - 1).earned < maximum * FIN
    assert pool.preview(key, YEAR) == pool.preview(key, YEAR + 1)
    assert pool.positions[key].last == 0
    assert pool.settle(key, "alice", YEAR + 1) == maximum * FIN <= stake_budget * FIN
    assert referral(pool.paid, 0) == (maximum * FIN // 10, 0)
    assert maximum * FIN // 10 <= ref_budget * FIN
    with pytest.raises(ValueError):
        pool.settle(key, "alice", YEAR + 2)


def test_referral_aggregation_and_exits() -> None:
    pool = Pool(800)
    other = Pool(500, pool.bindings)
    other.stake("ref", MINIMUM, 0)
    for owner in ["a", "b"]:
        key = pool.stake(owner, 1000 * FIN, 0, "ref")
        before = pool.positions[key]
        for amount in [0, MINIMUM, 1000 * FIN]:
            with pytest.raises(ValueError):
                pool.settle(key, owner, 299, amount)
        assert pool.positions[key] == before
        assert pool.settle(key, owner, 1) == 2536783358701
        assert pool.positions[key].carry > 0
        pool.paused = True
        with pytest.raises(ValueError):
            pool.stake("c", MINIMUM, 300)
        pool.settle(key, owner, 300, 1000 * FIN)
        assert pool.positions[key].carry == 0
        pool.settle(key, owner, 301)
        pool.paused = False
    assert pool.pull("ref") == pool.paid // 10
    assert pool.carries["ref"] == pool.paid % 10 * 1000
    assert not pool.credits and not other.credits
    with pytest.raises(ValueError):
        pool.pull("ref")
    with pytest.raises(ValueError):
        other.stake("a", MINIMUM, 301, "b")
    other.stake("a", MINIMUM, 301)
    assert other.bindings["a"] == "ref"


def test_invalid_operations_and_limit() -> None:
    pool = Pool(500)
    for ref in ["alice", "unknown"]:
        with pytest.raises(ValueError):
            pool.stake("alice", MINIMUM, 0, ref)
    with pytest.raises(ValueError):
        pool.stake("alice", MINIMUM - 1, 0)
    assert not pool.bindings
    for key in range(1, 11):
        assert pool.stake("alice", MINIMUM, 0) == key
    with pytest.raises(ValueError):
        pool.stake("alice", MINIMUM, 0)
    for amount in [None, 0, 1, MINIMUM + 1]:
        with pytest.raises(ValueError):
            pool.settle(1, "alice", 0, amount)
    with pytest.raises(ValueError):
        pool.settle(1, "bob", 1, MINIMUM)
    pool.settle(1, "alice", 1, MINIMUM)
    assert pool.stake("alice", MINIMUM, 1) == 11


def test_wallet_rounding_and_shared_referral_carry() -> None:
    flexible = Pool(500)
    locked = Pool(800, flexible.bindings)
    pools = (flexible, locked)
    flexible.stake("ref", MINIMUM, 0)
    for owner in ("alice", "bob"):
        key = flexible.stake(owner, 50 * FIN, 0, "ref")
        locked.stake(owner, 50 * FIN, 0)
        flexible.settle(key, owner, 86_400)
        flexible.settle(key, owner, 86_400, 50 * FIN)
        assert points(owner, 86_400, pools) == 101
        assert points(owner, YEAR, pools) == points(owner, YEAR + 1, pools)
    assert points("ref", 86_400, pools) == 200
    assert flexible.pull("ref") == flexible.paid // 10
    assert not locked.carries


def test_hand_derived_carry_crosses_one_raw_unit() -> None:
    # Ten claims of 9 raw each yield 9 raw, not ten individually floored zeros.
    carry = total = 0
    for _ in range(10):
        credit, carry = referral(9, carry)
        total += credit
    assert (total, carry) == (9, 0)
