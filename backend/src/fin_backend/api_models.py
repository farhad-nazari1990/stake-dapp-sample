"""Public Task 10 response contract."""

from datetime import datetime
from typing import Annotated, Generic, Literal, TypeVar

from pydantic import BaseModel, StringConstraints

Raw = Annotated[str, StringConstraints(pattern=r"^(0|[1-9][0-9]*)$")]
Address = Annotated[str, StringConstraints(pattern=r"^0x[0-9a-f]{40}$")]
Hash = Annotated[str, StringConstraints(pattern=r"^0x[0-9a-f]{64}$")]
PoolId = Literal["flexible", "locked"]
T = TypeVar("T")


class Meta(BaseModel):
    mode: Literal["indexed"] = "indexed"
    chainId: int
    deploymentVersion: int
    indexedBlock: int | None
    blockHash: Hash | None
    consistency: Literal["indexed", "pinned"] = "indexed"
    dataAsOf: datetime | None
    isStale: bool


class Envelope(BaseModel, Generic[T]):
    data: T
    meta: Meta


class Page(BaseModel, Generic[T]):
    items: list[T]
    nextCursor: str | None


class ErrorDetail(BaseModel):
    code: str
    message: str
    retryable: bool
    requestId: str


class ErrorEnvelope(BaseModel):
    error: ErrorDetail


class Health(BaseModel):
    status: Literal["live", "ready"]


class Sync(BaseModel):
    head: int | None
    indexedBlock: int | None
    indexedHash: Hash | None
    lag: int | None
    lastSuccessfulPoll: datetime | None
    dataAsOf: datetime | None
    degradedReason: str | None
    reconciled: bool
    ready: bool
    stale: bool


class Overview(BaseModel):
    principalTvlRaw: Raw
    activeStakers: int
    cumulativeStakers: int
    stakingPaidRaw: Raw
    referralPaidRaw: Raw
    # Coverage is the indexed range, not an assertion about historical yield.
    fromBlock: int
    throughBlock: int


class Budget(BaseModel):
    stakingFundedRaw: Raw
    stakingPaidRaw: Raw
    referralFundedRaw: Raw
    referralPaidRaw: Raw
    referralOutstandingRaw: Raw


class PoolView(BaseModel):
    poolId: PoolId
    address: Address
    aprBps: int
    currentAprBps: int
    referralBps: int
    minStakeRaw: Raw
    capacityRaw: Raw
    stakedRaw: Raw
    capacityRemainingRaw: Raw
    lockDuration: int
    rewardStart: datetime
    rewardEnd: datetime
    maxActivePositions: int
    activePositionCount: int
    depositsPaused: bool
    budget: Budget


class PositionView(BaseModel):
    poolId: PoolId
    positionId: Raw
    principalRaw: Raw
    earnedRaw: Raw
    withdrawableRaw: Raw
    openedAt: datetime
    unlockAt: datetime
    status: Literal["LOCKED", "ACTIVE", "CLOSED", "SETTLED"]


class Balances(BaseModel):
    availableRaw: Raw
    stakedRaw: Raw
    claimableRewardsRaw: Raw
    claimableReferralRaw: Raw


class Portfolio(BaseModel):
    wallet: Address
    token: Address
    balances: Balances
    positionCount: int
    activePositionCount: int
    weightedAprBps: int | None


class Rewards(BaseModel):
    poolId: PoolId
    stakingPaidRaw: Raw
    stakingUnclaimedRaw: Raw
    referralPaidRaw: Raw
    referralUnclaimedRaw: Raw


class Activity(BaseModel):
    kind: str
    poolId: PoolId | None
    positionId: Raw | None
    txHash: Hash
    logIndex: int
    block: int
    amountRaw: Raw
    timestamp: datetime


class ReferralPool(BaseModel):
    poolId: PoolId
    grossReferredDepositsRaw: Raw
    referredTvlRaw: Raw
    earnedRaw: Raw
    paidRaw: Raw
    outstandingRaw: Raw


class Referrals(BaseModel):
    referrer: Address | None
    directUsers: int
    activeReferrals: int
    pools: list[ReferralPool]
