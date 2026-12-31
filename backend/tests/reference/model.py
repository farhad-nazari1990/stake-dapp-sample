from dataclasses import dataclass, field, replace

FIN = 10**18
YEAR = 31_536_000
DENOMINATOR = YEAR * 10_000
CAP = 5_000_000 * FIN
MINIMUM = 10 * FIN


def accrue(principal: int, bps: int, seconds: int, carry: int) -> tuple[int, int]:
    if not (
        0 <= principal <= CAP and 0 <= seconds <= YEAR and 0 <= carry < DENOMINATOR
    ):
        raise ValueError("invalid accrual")
    return divmod(principal * bps * seconds + carry, DENOMINATOR)


def referral(reward: int, carry: int) -> tuple[int, int]:
    return divmod(reward * 1000 + carry, 10_000)


@dataclass(frozen=True)
class Position:
    owner: str
    principal: int
    opened: int
    unlock: int
    last: int
    earned: int = 0
    carry: int = 0

    def status(self, now: int) -> str:
        if not self.principal:
            return "CLOSED" if self.earned else "SETTLED"
        return "LOCKED" if now < self.unlock else "ACTIVE"


@dataclass
class Pool:
    bps: int
    bindings: dict[str, str | None] = field(default_factory=dict)
    positions: dict[int, Position] = field(default_factory=dict)
    credits: dict[str, int] = field(default_factory=dict)
    carries: dict[str, int] = field(default_factory=dict)
    paid: int = 0
    referral_paid: int = 0
    paused: bool = False
    principal_seconds: dict[str, int] = field(default_factory=dict)

    @property
    def staked(self) -> int:
        return sum(p.principal for p in self.positions.values())

    def stake(self, owner: str, amount: int, now: int, ref: str | None = None) -> int:
        unlock = now + {500: 0, 800: 300}[self.bps]
        if self.paused or not 0 <= now < YEAR or unlock > YEAR:
            raise ValueError("deposits unavailable")
        if not MINIMUM <= amount <= CAP - self.staked:
            raise ValueError("deposit size")
        if (
            sum(p.owner == owner and p.principal > 0 for p in self.positions.values())
            >= 10
        ):
            raise ValueError("position limit")
        if ref is not None and (
            ref == owner
            or ref not in self.bindings
            or self.bindings.get(owner, ref) != ref
        ):
            raise ValueError("invalid referral")
        self.bindings.setdefault(owner, ref)
        key = len(self.positions) + 1
        self.positions[key] = Position(owner, amount, now, unlock, now)
        return key

    def preview(self, key: int, now: int) -> Position:
        p = self.positions[key]
        if not p.principal:
            return p
        end = min(now, YEAR)
        reward, carry = accrue(p.principal, self.bps, end - p.last, p.carry)
        return replace(p, earned=p.earned + reward, carry=carry, last=end)

    def settle(
        self, key: int, owner: str, now: int, withdrawal: int | None = None
    ) -> int:
        p = self.preview(key, now)
        if p.owner != owner:
            raise ValueError("not owner")
        if withdrawal is not None:
            left = p.principal - withdrawal
            if now < p.unlock or withdrawal <= 0 or (left != 0 and left < MINIMUM):
                raise ValueError("invalid withdrawal")
            elapsed = min(now, YEAR) - p.opened
            self.principal_seconds[owner] = (
                self.principal_seconds.get(owner, 0) + withdrawal * elapsed
            )
            self.positions[key] = replace(
                p, principal=left, carry=p.carry if left else 0
            )
            return 0
        if not p.earned:
            raise ValueError("nothing earned")
        self.positions[key] = replace(p, earned=0)
        self.paid += p.earned
        ref = self.bindings[owner]
        if ref is not None:
            credit, self.carries[ref] = referral(p.earned, self.carries.get(ref, 0))
            if credit:
                self.credits[ref] = self.credits.get(ref, 0) + credit
        return p.earned

    def pull(self, owner: str) -> int:
        if not self.credits.get(owner):
            raise ValueError("no credit")
        amount = self.credits.pop(owner)
        self.referral_paid += amount
        return amount


def points(owner: str, now: int, pools: tuple[Pool, Pool]) -> int:
    """Value withdrawn slices at exit and remaining slices at the reference time."""
    bindings = pools[0].bindings
    seconds = sum(pool.principal_seconds.get(owner, 0) for pool in pools)
    for pool in pools:
        for position in pool.positions.values():
            if position.owner == owner:
                seconds += position.principal * (min(now, YEAR) - position.opened)
    return (
        100 * (owner in bindings)
        + 50 * list(bindings.values()).count(owner)
        + seconds // (100 * FIN * 86_400)
    )
