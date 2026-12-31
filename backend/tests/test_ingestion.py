import os
import json
from dataclasses import replace
from pathlib import Path
from typing import Literal

import pytest
from web3 import Web3
from web3.types import RPCEndpoint

from fin_backend.database import migrate, writer
from fin_backend.deployment import Manifest, digest, connect
from fin_backend.gateway import Header, BlockReader, ChainLog, RpcError, Web3Gateway
from fin_backend.ingestion import Event, EventRepository, IngestionError, Ingestor
from fin_backend.repositories import Namespace, Repository
from fin_backend.schema_v1 import block_headers, raw_events, UINT256_MAX
from fin_backend.settings import Settings


class Fake:
    def __init__(self, manifest: Manifest):
        self.manifest = manifest
        hashes = [
            manifest.genesisHash,
            *(r.blockHash for r in manifest.receipts),
            digest(b"16"),
            digest(b"17"),
        ]
        self.headers = [
            Header(n, value, hashes[n - 1], n) for n, value in enumerate(hashes)
        ]
        self.limit = 2000
        self.error = ""
        self.ranges: list[tuple[int, int]] = []
        topic = digest(b"Transfer(address,address,uint256)")
        self.log = ChainLog(
            manifest.contracts.token.address,
            1,
            hashes[1],
            digest(b"tx"),
            0,
            0,
            (topic, "0x" + "00" * 32, "0x" + "00" * 12 + manifest.deployer[2:]),
            "0x" + "ff" * 32,
            False,
        )
        self.events = [self.log]

    def header(self, block: int | Literal["latest"]) -> Header:
        return self.headers[-1 if block == "latest" else block]

    def logs(self, start: int, end: int) -> list[ChainLog]:
        self.ranges.append((start, end))
        if self.error:
            raise RpcError(self.error)
        if end - start + 1 > self.limit:
            raise RpcError("log range limit")
        return [log for log in self.events if start <= log.block_number <= end]

    def pin(self, number: int, expected_hash: str | None = None) -> BlockReader:
        raise AssertionError("ingestion must not read financial state")


@pytest.fixture
def setup(tmp_path: Path) -> tuple[Settings, Fake]:
    settings = Settings(database_path=tmp_path / "events.sqlite3")
    manifest = Manifest.model_validate_json(settings.manifest.read_bytes())
    migrate(settings)
    with writer(settings) as engine, engine.begin() as conn:
        Repository(conn, Namespace.of(manifest)).register(manifest)
    return settings, Fake(manifest)


def test_order_duplicates_empty_ranges_restart_and_depth(
    setup: tuple[Settings, Fake],
) -> None:
    settings, gateway = setup
    gateway.limit = 3
    gateway.events = [replace(gateway.log, log_index=2), gateway.log, gateway.log]
    seen: list[Event] = []
    worker = Ingestor(settings, gateway, lambda repo, event: seen.append(event))
    with writer(settings) as engine:
        assert worker.sync(engine) == 2
        assert gateway.ranges[:3] == [(1, 11), (1, 5), (1, 2)]
        assert [event.log.log_index for event in seen] == [0, 2]
        assert seen[0].standard and seen[0].arguments["value"] == UINT256_MAX
        with engine.connect() as conn:
            repo = EventRepository(conn, worker.namespace)
            assert repo.checkpoint() == (11, gateway.headers[11].hash)
            assert len(repo.read(block_headers)) == 11
            assert not repo.append(seen[0])
    with writer(settings) as engine:
        assert Ingestor(settings, gateway).sync(engine) == 0
        assert (
            Ingestor(settings.model_copy(update={"confirmations": 0}), gateway).sync(
                engine
            )
            == 0
        )
        with engine.connect() as conn:
            repo = EventRepository(conn, worker.namespace)
            assert repo.checkpoint() == (17, gateway.headers[17].hash)
            assert len(repo.read(raw_events)) == 2
        gateway.headers[17] = replace(gateway.headers[17], hash=digest(b"fork"))
        with pytest.raises(IngestionError, match="checkpoint"):
            Ingestor(settings, gateway).sync(engine)


@pytest.mark.parametrize(
    "error", ["timeout", "rate limited", "connection failed", "log range limit"]
)
def test_rpc_exhaustion_then_retry(setup: tuple[Settings, Fake], error: str) -> None:
    settings, gateway = setup
    gateway.error = error
    worker = Ingestor(settings, gateway)
    with writer(settings) as engine:
        with pytest.raises(RpcError, match=error):
            worker.sync(engine)
        if error == "log range limit":
            assert gateway.ranges[-1] == (1, 1)
        gateway.error = ""
        assert worker.sync(engine) == 1


def test_invalid_logs_and_headers_never_advance(setup: tuple[Settings, Fake]) -> None:
    settings, gateway = setup
    worker = Ingestor(settings, gateway)
    log = gateway.log
    with writer(settings) as engine:
        for invalid in [
            replace(log, topics=(digest(b"bad"),)),
            replace(log, address=gateway.manifest.contracts.locked.address),
            replace(log, removed=True),
            replace(log, block_hash=digest(b"fork")),
            replace(log, data="0x"),
            replace(log, tx_hash=digest(b"collision")),
        ]:
            gateway.events = (
                [log, invalid] if invalid.tx_hash != log.tx_hash else [invalid]
            )
            with pytest.raises(IngestionError):
                worker.sync(engine)
        gateway.headers[3] = replace(gateway.headers[3], parent_hash=digest(b"wrong"))
        with pytest.raises(IngestionError, match="disconnected"):
            worker.sync(engine)
        with engine.connect() as conn:
            repo = EventRepository(conn, worker.namespace)
            assert repo.checkpoint() is None and not repo.read(block_headers)


def test_crash_and_precommit_fork_roll_back(setup: tuple[Settings, Fake]) -> None:
    settings, gateway = setup
    settings = settings.model_copy(update={"confirmations": 0})
    original = gateway.headers[-1]

    def fail(repo: Repository, event: Event) -> None:
        assert len(repo.read(raw_events)) == 1
        raise RuntimeError("crash")

    def fork(repo: Repository, event: Event) -> None:
        gateway.headers[-1] = replace(original, hash=digest(b"changed"))

    with writer(settings) as engine:
        with pytest.raises(RuntimeError, match="crash"):
            Ingestor(settings, gateway, fail).sync(engine)
        with pytest.raises(IngestionError, match="tip changed"):
            Ingestor(settings, gateway, fork).sync(engine)
        with engine.connect() as conn:
            repo = EventRepository(conn, Namespace.of(gateway.manifest))
            assert (
                not repo.read(raw_events)
                and not repo.read(block_headers)
                and repo.checkpoint() is None
            )
    gateway.headers[-1] = original
    with writer(settings) as engine:
        assert Ingestor(settings, gateway).sync(engine) == 1
        gateway.manifest = gateway.manifest.model_copy(
            update={"deploymentId": digest(b"other")}
        )
        with pytest.raises(IngestionError, match="unregistered"):
            Ingestor(settings, gateway).sync(engine)


@pytest.mark.skipif(
    not os.getenv("FIN_INTEGRATION_ROOT"), reason="requires isolated local Anvil"
)
def test_anvil_backfill_incremental_and_reorg() -> None:
    settings = Settings.from_env()
    url = settings.rpc_url.get_secret_value()
    assert url.startswith("http://127.0.0.1:")
    web3 = connect(url)
    assert web3.eth.chain_id == 31337 and web3.client_version.startswith("anvil/")
    gateway = Web3Gateway(settings)
    manifest = gateway.manifest
    scope = Namespace.of(manifest)
    with writer(settings) as engine, engine.connect() as conn:
        repo = EventRepository(conn, scope)
        assert repo.checkpoint() == (manifest.setupBlock, manifest.setupBlockHash)
        assert (
            len(repo.read(raw_events)) == len(gateway.logs(1, manifest.setupBlock)) > 0
        )
    snapshot = web3.manager.request_blocking(RPCEndpoint("evm_snapshot"), [])
    owner = Web3.to_checksum_address(manifest.deployer)
    faucet = manifest.contracts.faucet
    contract = web3.eth.contract(
        address=Web3.to_checksum_address(faucet.address),
        abi=json.loads((settings.root / faucet.abiPath).read_bytes()),
    )
    tx = contract.functions.claim().transact({"from": owner})
    assert web3.eth.wait_for_transaction_receipt(tx)["status"] == 1

    def interrupt(repo: Repository, event: Event) -> None:
        if event.name == "FaucetClaimed":
            raise RuntimeError("interrupted live batch")

    with writer(settings) as engine:
        with pytest.raises(RuntimeError, match="interrupted live batch"):
            Ingestor(settings, gateway, interrupt).sync(engine)
        with engine.connect() as conn:
            repo = EventRepository(conn, scope)
            assert repo.checkpoint() == (manifest.setupBlock, manifest.setupBlockHash)
            assert not repo.read(raw_events, raw_events.c.tx_hash == Web3.to_hex(tx))
    seen: list[Event] = []
    with writer(settings) as engine:
        worker = Ingestor(settings, gateway, lambda repo, event: seen.append(event))
        assert worker.sync(engine) == 2
        assert [event.name for event in seen] == ["Transfer", "FaucetClaimed"]
        assert seen[1].arguments["amount"] == 1000 * 10**18
        assert worker.sync(engine) == 0 and len(seen) == 2
        assert web3.manager.request_blocking(RPCEndpoint("evm_revert"), [snapshot])
        web3.manager.request_blocking(RPCEndpoint("evm_mine"), [])
        with pytest.raises(IngestionError, match="checkpoint"):
            worker.sync(engine)
