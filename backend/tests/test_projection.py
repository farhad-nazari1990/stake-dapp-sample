import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from web3 import Web3
from web3.types import RPCEndpoint

from fin_backend.database import writer, reader, migrate
from fin_backend.deployment import connect, Manifest, ZERO
from fin_backend.gateway import RpcError, Web3Gateway, Header
from fin_backend.ingestion import Ingestor, IngestionError, Event
from fin_backend.projection import DERIVED, Projector, snapshot, preview
from fin_backend.repositories import Repository, Namespace
from fin_backend.schema_v1 import (
    positions,
    pools,
    activities,
    reward_claims,
    referrals,
    referral_credits,
    raw_events,
    checkpoints,
    block_headers,
)
from fin_backend.settings import Settings
from fin_backend.worker import cycle, health, report, run
from fin_backend.ingestion import EventRepository


def test_stale_and_failed_startup(tmp_path: Path) -> None:
    settings = Settings(database_path=tmp_path / "fin.sqlite3")
    manifest = Manifest.model_validate_json(settings.manifest.read_bytes())
    migrate(settings)
    with writer(settings) as engine, engine.begin() as connection:
        repo = EventRepository(connection, Namespace.of(manifest))
        repo.register(manifest)
        repo.insert(
            block_headers,
            number=15,
            hash=manifest.setupBlockHash,
            parent_hash=manifest.genesisHash,
            timestamp=100,
        )
        repo.advance(gateway_header(manifest))
        report(repo, None, 15, manifest.setupBlockHash)
    status = health(settings, manifest)
    assert status["ready"]
    assert not health(settings, manifest, status["lastSuccessfulPoll"] + 180)["stale"]
    assert health(settings, manifest, status["lastSuccessfulPoll"] + 181)["stale"]

    def unavailable(settings: Settings) -> Web3Gateway:
        raise RpcError("timeout")

    with pytest.raises(RpcError):
        run(settings, once=True, factory=unavailable)
    status = health(settings, manifest)
    assert status["stale"] and status["degradedReason"] == "timeout"


def gateway_header(manifest: Manifest) -> Header:
    return Header(15, manifest.setupBlockHash, manifest.genesisHash, 100)


@pytest.mark.skipif(
    not os.getenv("FIN_INTEGRATION_ROOT"), reason="isolated Anvil required"
)
def test_projection_lifecycle_and_recovery() -> None:
    settings = Settings.from_env()
    url = settings.rpc_url.get_secret_value()
    assert url.startswith("http://127.0.0.1:")
    web3 = connect(url)
    assert web3.eth.chain_id == 31337 and web3.client_version.startswith("anvil/")
    gateway = Web3Gateway(settings)
    manifest = gateway.manifest
    ns = Namespace.of(manifest)
    owner = Web3.to_checksum_address(manifest.deployer)
    user = Web3.to_checksum_address("0x" + "ab" * 20)
    unit = 10**18

    def rpc(method: str, *args: object) -> Any:
        return web3.manager.request_blocking(RPCEndpoint(method), list(args))

    rpc("anvil_setBalance", user, hex(100 * unit))
    rpc("anvil_impersonateAccount", user)

    def contract(role: str) -> Any:
        record = getattr(manifest.contracts, role)
        return web3.eth.contract(
            address=Web3.to_checksum_address(record.address),
            abi=json.loads((settings.root / record.abiPath).read_bytes()),
        )

    token, flex, locked = map(contract, ("token", "flexible", "locked"))

    def send(fn: Any, sender: str = owner) -> None:
        tx = fn.transact({"from": Web3.to_checksum_address(sender)})
        assert web3.eth.wait_for_transaction_receipt(tx)["status"] == 1

    def sync(*, rebuild: bool = False) -> int:
        with writer(settings) as engine:
            return cycle(
                settings,
                engine,
                Ingestor(settings, gateway, Projector(manifest), snapshot),
                rebuild=rebuild,
                exhaustive=True,
            )

    def dump() -> dict[str, list[str]]:
        with reader(settings) as connection:
            repo = Repository(connection, ns)
            return {
                table.name: sorted(
                    json.dumps(dict(row), sort_keys=True) for row in repo.read(table)
                )
                for table in (*DERIVED, raw_events, block_headers, checkpoints)
            }

    other = manifest.model_copy(update={"deploymentId": "0x" + "11" * 32})
    with writer(settings) as engine, engine.begin() as conn:
        other_repo = Repository(conn, Namespace.of(other))
        other_repo.register(other)
        other_repo.insert(
            referral_credits,
            pool="locked",
            wallet=owner.lower(),
            earned=7,
            paid=0,
            outstanding=7,
        )

    assert sync() == 0
    send(token.functions.transfer(user, 1000 * unit + 1))
    send(token.functions.approve(flex.address, 100 * unit))
    send(flex.functions.stake(100 * unit, ZERO))
    send(token.functions.approve(flex.address, 100 * unit + 1), user)
    send(flex.functions.stake(100 * unit + 1, owner), user)
    send(token.functions.approve(locked.address, 50 * unit), user)
    send(locked.functions.stake(50 * unit, ZERO), user)
    rpc("evm_increaseTime", 601)
    send(flex.functions.withdraw(2, 40 * unit), user)
    rpc("evm_increaseTime", 123)
    send(flex.functions.withdraw(2, 60 * unit + 1), user)
    send(locked.functions.claim(1), user)
    before = dump()

    def interrupt(repo: Repository, event: Event) -> None:
        Projector(manifest)(repo, event)
        if event.name == "Staked":
            raise RuntimeError("crash")

    wide = settings.model_copy(update={"batch_size": 100})
    with pytest.raises(RuntimeError, match="crash"), writer(settings) as engine:
        cycle(wide, engine, Ingestor(wide, gateway, interrupt, snapshot))
    assert dump() == before
    assert sync() > 0
    assert health(settings, manifest)["ready"]
    pinned = gateway.pin(web3.eth.block_number)
    assert pinned.balance(user) == 950 * unit + 1 + pinned.budget("locked").staking_paid
    with reader(settings) as conn:
        repo = Repository(conn, ns)
        (position,) = repo.read(
            positions, positions.c.pool == "flexible", positions.c.position_id == 2
        )
        (pool,) = repo.read(pools, pools.c.pool == "flexible")
        assert position["closed"] and position["accrued_rewards"] > 0
        assert preview(position, pool, pinned.header.timestamp)[0] == pinned.earned(
            "flexible", 2
        )
        assert len(repo.read(referrals)) == 2
        assert (
            repo.read(referrals, referrals.c.wallet == user.lower())[0]["referrer"]
            == owner.lower()
        )
        assert len(repo.read(activities, activities.c.kind == "Withdrawn")) == 2
        assert len(repo.read(reward_claims)) == 1
    send(flex.functions.claim(2), user)
    send(flex.functions.claimReferralRewards())
    send(locked.functions.claimReferralRewards())
    assert sync() > 0
    canonical = dump()
    assert sync() == 0 and dump() == canonical
    assert sync(rebuild=True) == 0 and dump() == canonical
    with patch("fin_backend.gateway._PinnedBlock.total_staked", return_value=1):
        with pytest.raises(IngestionError, match="principal mismatch"):
            sync()
    assert health(settings, manifest)["stale"]
    assert sync() == 0
    for depth in (2, 66):
        point = rpc("evm_snapshot")
        send(flex.functions.withdraw(1, 10 * unit))
        rpc("anvil_mine", hex(depth - 1))
        assert sync() > 0
        assert rpc("evm_revert", point)
        send(flex.functions.withdraw(1, 20 * unit))
        rpc("anvil_mine", hex(depth - 1))
        assert sync() > 0
        with reader(settings) as conn:
            repo = Repository(conn, ns)
            assert repo.read(pools, pools.c.pool == "flexible")[0][
                "total_principal"
            ] == gateway.pin(web3.eth.block_number).total_staked("flexible")
            assert (
                Repository(conn, Namespace.of(other)).read(referral_credits)[0][
                    "earned"
                ]
                == 7
            )
        replacement = dump()
        assert sync(rebuild=True) == 0 and dump() == replacement
