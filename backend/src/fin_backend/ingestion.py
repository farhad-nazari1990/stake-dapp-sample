"""Canonical log ingestion. No balance accounting or orphan repair."""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy.engine import Engine
from web3 import Web3

from fin_backend.deployment import Manifest, NAMES, abi_path, digest, encoded
from fin_backend.gateway import Gateway, Header, ChainLog, RpcError
from fin_backend.repositories import Namespace, Repository
from fin_backend.schema_v1 import block_headers, checkpoints, raw_events, deployments
from fin_backend.settings import Settings

STANDARD = {
    "Approval",
    "Transfer",
    "OwnershipTransferred",
    "OwnershipTransferStarted",
    "Paused",
    "Unpaused",
}
PROTOCOL = {
    "FirstStakeRegistered",
    "PoolAuthorized",
    "RegistryFrozen",
    "FaucetClaimed",
    "BudgetsFunded",
    "PoolActivated",
    "DepositsPauseChanged",
    "Staked",
    "Withdrawn",
    "PositionClosed",
    "RewardClaimed",
    "ReferralRewardAccrued",
    "ReferralRewardClaimed",
}
HASH = re.compile("0x[0-9a-f]{64}")


class IngestionError(RuntimeError):
    pass


@dataclass(frozen=True)
class Event:
    log: ChainLog
    role: str
    name: str
    arguments: dict[str, int | str | bool]
    timestamp: int

    @property
    def standard(self) -> bool:
        return self.name in STANDARD


Projector = Callable[[Repository, Event], None]


@dataclass(frozen=True)
class Signature:
    name: str
    indexed: dict[str, str]
    plain: dict[str, str]


class Decoder:
    def __init__(self, settings: Settings, manifest: Manifest) -> None:
        self.codec = Web3().codec
        self.sources: dict[str, tuple[str, int, dict[str, Signature]]] = {}
        for role, name in NAMES.items():
            record = getattr(manifest.contracts, role)
            path = abi_path(name)
            data = (settings.root / path).read_bytes()
            if record.abiPath != path.as_posix() or digest(data) != record.abiHash:
                raise IngestionError("ABI mismatch")
            if record.address in self.sources or int(record.address, 16) == 0:
                raise IngestionError("invalid source address")
            signatures = {}
            for item in json.loads(data):
                if item["type"] != "event":
                    continue
                event = item["name"]
                if event not in STANDARD | PROTOCOL or item["anonymous"]:
                    raise IngestionError("unclassified ABI event")
                inputs = item["inputs"]
                types = ",".join(arg["type"] for arg in inputs)
                topic = digest(f"{event}({types})".encode())
                signatures[topic] = Signature(
                    event,
                    {arg["name"]: arg["type"] for arg in inputs if arg["indexed"]},
                    {arg["name"]: arg["type"] for arg in inputs if not arg["indexed"]},
                )
            self.sources[record.address] = (role, record.deploymentBlock, signatures)

    def decode(self, log: ChainLog, header: Header) -> Event:
        if log.address not in self.sources or not log.topics:
            raise IngestionError("unknown log source or missing signature")
        role, first, signatures = self.sources[log.address]
        signature = signatures.get(log.topics[0])
        if signature is None or log.block_number < first:
            raise IngestionError("unexpected event for source")
        if (
            log.removed
            or log.block_hash != header.hash
            or log.block_number != header.number
            or not HASH.fullmatch(log.tx_hash)
            or min(log.tx_index, log.log_index) < 0
            or len(log.topics) != 1 + len(signature.indexed)
            or not all(HASH.fullmatch(topic) for topic in log.topics)
            or not re.fullmatch("0x[0-9a-f]*", log.data)
            or len(log.data) != 2 + 64 * len(signature.plain)
        ):
            raise IngestionError("malformed or noncanonical log")
        # All frozen FIN event fields are static, single-word types.
        fields = signature.indexed | signature.plain
        payload = b"".join(
            bytes.fromhex(topic[2:]) for topic in (*log.topics[1:], log.data)
        )
        types = list(fields.values())
        values = self.codec.decode(types, payload) if types else ()
        if types and self.codec.encode(types, values) != payload:
            raise IngestionError("noncanonical ABI encoding")
        return Event(
            log,
            role,
            signature.name,
            dict(zip(fields, values, strict=True)),
            header.timestamp,
        )


class EventRepository(Repository):
    def checkpoint(self) -> tuple[int, str] | None:
        rows = self.read(checkpoints)
        if not rows:
            return None
        return rows[0]["block_number"], rows[0]["block_hash"]

    def append(self, event: Event) -> bool:
        log = event.log
        values = dict(
            block_number=log.block_number,
            block_hash=log.block_hash,
            tx_hash=log.tx_hash,
            tx_index=log.tx_index,
            log_index=log.log_index,
            address=log.address,
            topics_json=json.dumps(log.topics, separators=(",", ":")),
            data=log.data,
        )
        existing = self.read(
            raw_events,
            raw_events.c.block_hash == log.block_hash,
            raw_events.c.tx_hash == log.tx_hash,
            raw_events.c.log_index == log.log_index,
        )
        if existing:
            if any(existing[0][key] != value for key, value in values.items()):
                raise IngestionError("conflicting stored event")
            return False
        self.insert(raw_events, **values)
        return True

    def advance(self, header: Header) -> None:
        self.connection.execute(checkpoints.delete().where(self._scope(checkpoints)))
        self.insert(checkpoints, block_number=header.number, block_hash=header.hash)


def ordered(logs: list[ChainLog]) -> list[ChainLog]:
    unique: dict[tuple[int, int], ChainLog] = {}
    transactions: dict[tuple[int, int], str] = {}
    locations: dict[str, tuple[int, int]] = {}
    for log in logs:
        slot = log.block_number, log.log_index
        tx = log.block_number, log.tx_index
        if (
            unique.setdefault(slot, log) != log
            or transactions.setdefault(tx, log.tx_hash) != log.tx_hash
            or locations.setdefault(log.tx_hash, tx) != tx
        ):
            raise IngestionError("conflicting log or transaction identity")
    result = sorted(
        unique.values(),
        key=lambda item: (item.block_number, item.tx_index, item.log_index),
    )
    for previous, current in zip(result, result[1:]):
        if (
            previous.block_number == current.block_number
            and previous.log_index >= current.log_index
        ):
            raise IngestionError("inconsistent log order")
    return result


class Ingestor:
    def __init__(
        self,
        settings: Settings,
        gateway: Gateway,
        projector: Projector | None = None,
        finish_block: Projector | None = None,
    ):
        self.gateway = gateway
        self.projector = projector
        self.finish_block = finish_block
        self.depth = settings.confirmations
        self.batch_size = settings.batch_size
        manifest = gateway.manifest
        if manifest.chainId != 31337 and self.depth < 6:
            raise IngestionError("reduced confirmations require Anvil")
        self.namespace = Namespace.of(manifest)
        self.decoder = Decoder(settings, manifest)
        self.first = min(source[1] for source in self.decoder.sources.values())
        self.anchors = {
            receipt.block: receipt.blockHash for receipt in manifest.receipts
        }
        self.anchors[0] = manifest.genesisHash

    def header(self, number: int) -> Header:
        header = self.gateway.header(number)
        if (
            header.number != number
            or not HASH.fullmatch(header.hash)
            or not HASH.fullmatch(header.parent_hash)
            or header.timestamp < 0
            or self.anchors.get(number, header.hash) != header.hash
        ):
            raise IngestionError("invalid header or deployment anchor")
        return header

    def sync(self, engine: Engine) -> int:
        with engine.connect() as connection:
            repo = EventRepository(connection, self.namespace)
            registered = repo.read(deployments)
            if (
                not registered
                or registered[0]["manifest_json"]
                != encoded(self.gateway.manifest.model_dump()).decode()
            ):
                raise IngestionError("unregistered or mismatched deployment")
            checkpoint = repo.checkpoint()
        head = self.gateway.header("latest")
        target = head.number - self.depth
        start = self.first if checkpoint is None else checkpoint[0] + 1
        parent = self.header(start - 1)
        if checkpoint and parent.hash != checkpoint[1]:
            raise IngestionError("checkpoint is no longer canonical")
        count = 0
        size = self.batch_size
        while start <= target:
            end = min(start + size - 1, target)
            headers: dict[int, Header] = {}
            for number in range(start, end + 1):
                header = self.header(number)
                previous = headers[number - 1] if headers else parent
                if (
                    header.parent_hash != previous.hash
                    or header.timestamp < previous.timestamp
                ):
                    raise IngestionError("disconnected header")
                headers[number] = header
            try:
                logs = self.gateway.logs(start, end)
            except RpcError as exc:
                if exc.kind != "log range limit" or start == end:
                    raise
                size = (end - start + 1) // 2
                continue
            events = []
            for log in ordered(logs):
                if log.block_number not in headers:
                    raise IngestionError("log outside requested range")
                events.append(self.decoder.decode(log, headers[log.block_number]))
            with engine.begin() as connection:
                repo = EventRepository(connection, self.namespace)
                if repo.checkpoint() != checkpoint:
                    raise IngestionError("checkpoint changed during fetch")
                for header in headers.values():
                    repo.insert(
                        block_headers,
                        number=header.number,
                        hash=header.hash,
                        parent_hash=header.parent_hash,
                        timestamp=header.timestamp,
                    )
                changed: Event | None = None
                for event in events:
                    if (
                        changed
                        and changed.log.block_number != event.log.block_number
                        and self.finish_block
                    ):
                        self.finish_block(repo, changed)
                        changed = None
                    if repo.append(event):
                        count += 1
                        if self.projector is not None:
                            self.projector(repo, event)
                            if not event.standard:
                                changed = event
                if changed and self.finish_block:
                    self.finish_block(repo, changed)
                # The tip hash commits to every parent in the linked range.
                if self.header(end) != headers[end]:
                    raise IngestionError("canonical tip changed before commit")
                repo.advance(headers[end])
            parent = headers[end]
            checkpoint = end, parent.hash
            start = end + 1
        return count
