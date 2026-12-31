"""Generate the shared JSON Schema with python -m reference.schema from tests/."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[3]
SCHEMA = ROOT / "shared/schemas/accounting-v1.schema.json"
Raw = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]*)$", max_length=78)]
Snapshot = tuple[Raw, Raw, Raw]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Segment(Record):
    principalRaw: Raw
    seconds: int = Field(ge=0, le=31_536_000)
    newRaw: Raw
    carry: Raw


class Case(Record):
    aprBps: Literal[500, 800]
    segments: list[Segment] = Field(min_length=1)
    totalRaw: Raw
    referralRaw: Raw


class Demo(Record):
    """Synthetic same-time balances: available, staked, historical rewards."""

    initial: Snapshot
    depositRaw: Raw
    afterDeposit: Snapshot
    afterReversal: Snapshot


class Step(Record):
    op: Literal["stake", "withdraw", "claim"]
    at: int = Field(ge=0)
    amountRaw: Raw
    earnedRaw: Raw
    paidRaw: Raw
    status: Literal["ACTIVE", "LOCKED", "CLOSED", "SETTLED"]


class Sequence(Record):
    pool: Literal["flexible", "locked"]
    steps: list[Step] = Field(min_length=1)


class Accounting(Record):
    version: Literal[1]
    semantics: str
    cases: list[Case] = Field(min_length=1)
    demo: Demo
    sequences: list[Sequence] = Field(min_length=2)


if __name__ == "__main__":
    SCHEMA.parent.mkdir(parents=True, exist_ok=True)
    SCHEMA.write_text(json.dumps(Accounting.model_json_schema(), indent=2) + "\n")
