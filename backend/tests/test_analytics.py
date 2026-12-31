import csv
import io
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from alembic import command
import pytest
from fastapi.testclient import TestClient
from web3 import Web3
from web3.logs import DISCARD
from web3.types import RPCEndpoint

from fin_backend.analytics import index_point
from fin_backend.analytics_projection import DAY, POINT_UNIT, eligible_seconds
from fin_backend.api import create_app, csv_cell
from fin_backend.database import migrate, migration_config, writer
from fin_backend.deployment import connect, ZERO
from fin_backend.gateway import Web3Gateway
from fin_backend.ingestion import Ingestor
from fin_backend.projection import Projector, snapshot
from fin_backend.settings import Settings
from fin_backend.worker import cycle


def test_point_split_and_expiry() -> None:
    unit = 10**18
    ends = {"flexible": DAY, "locked": 2 * DAY}
    split = [dict(pool="flexible", principal=n * unit, opened_at=0) for n in (30, 30)]
    split.append(dict(pool="locked", principal=30 * unit, opened_at=0))
    combined = [dict(pool="flexible", principal=60 * unit, opened_at=0), split[-1]]
    one = eligible_seconds(combined, ends, 0, 3 * DAY)
    assert one == eligible_seconds(split, ends, 0, 3 * DAY)
    assert one == eligible_seconds(split, ends, 0, DAY) + eligible_seconds(
        split, ends, DAY, 3 * DAY
    )
    assert one // POINT_UNIT == 1
    assert index_point(7, 7, 7 + 365 * DAY, 500).value == "100.00000000"
    expired = index_point(7 + 400 * DAY, 7, 7 + 365 * DAY, 500)
    assert expired.value == "105.00000000" and expired.effectiveAprBps == 0
    for cell in ("=cmd", "+1", " -1", "@ref", "\tplain", "\rplain", "\nplain"):
        assert csv_cell(cell) == "'" + cell
    assert csv_cell("1000000000000000000001") == "1000000000000000000001"


@pytest.mark.skipif(
    not os.getenv("FIN_INTEGRATION_ROOT"), reason="requires isolated Anvil"
)
def test_live_analytics_reorg_and_upgrade() -> None:
    settings = Settings.from_env()
    url = settings.rpc_url.get_secret_value()
    assert url.startswith("http://127.0.0.1:")
    web3 = connect(url)
    assert web3.eth.chain_id == 31337 and web3.client_version.startswith("anvil/")
    gateway = Web3Gateway(settings)
    manifest = gateway.manifest
    owner = Web3.to_checksum_address(manifest.deployer)
    unit = 10**18

    def contract(role: str) -> Any:
        record = getattr(manifest.contracts, role)
        return web3.eth.contract(
            address=Web3.to_checksum_address(record.address),
            abi=json.loads((settings.root / record.abiPath).read_bytes()),
        )

    flex, locked, token = map(contract, ("flexible", "locked", "token"))

    def rpc(method: str, *args: object) -> Any:
        return web3.manager.request_blocking(RPCEndpoint(method), list(args))

    def send(fn: Any, sender: str = owner) -> Any:
        receipt = web3.eth.wait_for_transaction_receipt(fn.transact({"from": sender}))
        assert receipt["status"] == 1
        return receipt

    def sync(*, rebuild: bool = False) -> None:
        with writer(settings) as engine:
            cycle(
                settings,
                engine,
                Ingestor(settings, gateway, Projector(manifest), snapshot),
                rebuild=rebuild,
                exhaustive=True,
            )

    # The pipeline fixture's previous user has a locked position. Use a fresh wallet.
    wallet = Web3.to_checksum_address("0x" + "ac" * 20)
    rpc("anvil_setBalance", wallet, hex(unit))
    rpc("anvil_impersonateAccount", wallet)
    send(token.functions.transfer(wallet, 1000 * unit))
    send(token.functions.approve(flex.address, 600 * unit), wallet)
    first = send(flex.functions.stake(600 * unit, owner), wallet)
    identifier = flex.events.Staked().process_receipt(first, errors=DISCARD)[0]["args"][
        "positionId"
    ]
    send(token.functions.approve(locked.address, 400 * unit), wallet)
    second = send(locked.functions.stake(400 * unit, ZERO), wallet)
    opened_f = web3.eth.get_block(first["blockNumber"])["timestamp"]
    opened_l = web3.eth.get_block(second["blockNumber"])["timestamp"]
    sync()
    root = "/api/v1"
    user = f"{root}/users/{wallet}"
    urls = {
        "poolHistory": f"{root}/pools/flexible/history?range=ALL",
        "analyticsTvl": f"{root}/analytics/tvl?range=ALL",
        "analyticsPerformance": f"{root}/analytics/performance?range=ALL",
        "userPoints": f"{user}/points",
        "adminOverview": f"{root}/admin/overview",
    }
    with TestClient(create_app(settings, lambda _: gateway)) as client:

        def get(path: str) -> Any:
            response = client.get(path)
            assert response.status_code == 200, response.text
            return response.json()["data"]

        assert get(f"{user}/portfolio")["weightedAprBps"] == 620
        assert get(f"{root}/users/{ZERO}/portfolio")["weightedAprBps"] is None
        assert get(f"{root}/users/{ZERO}/points")["totalPoints"] == "0"
        assert client.get(f"{root}/analytics/tvl?range=wrong").status_code == 422
        assert client.get(f"{root}/pools/invalid/history").status_code == 404
        activity = get(f"{user}/activity?kind=Staked&limit=1")
        response = client.get(f"{user}/activity.csv?kind=Staked&limit=1")
        assert (
            response.status_code == 200
            and response.headers["x-next-cursor"] == activity["nextCursor"]
        )
        (row,) = list(csv.DictReader(io.StringIO(response.text)))
        assert row["amountRaw"] == activity["items"][0]["amountRaw"]
        assert row["poolId"] == activity["items"][0]["poolId"]
        assert (
            list(
                csv.DictReader(
                    io.StringIO(client.get(f"{root}/users/{ZERO}/activity.csv").text)
                )
            )
            == []
        )

        next_day = (opened_l // DAY + 2) * DAY + 50
        rpc("evm_setNextBlockTimestamp", next_day)
        rpc("evm_mine")
        sync()
        points = get(urls["userPoints"])
        expected = (600 * (next_day - opened_f) + 400 * (next_day - opened_l)) * unit
        assert (
            points["fixedPoints"] == "100"
            and int(points["principalSecondsRaw"]) == expected
        )
        assert int(points["totalPoints"]) == 100 + expected // POINT_UNIT
        sponsor = get(f"{root}/users/{owner}/points")
        assert (
            int(sponsor["fixedPoints"])
            == 100 + 50 * get(f"{root}/users/{owner}/referrals")["directUsers"]
        )
        tvl = get(urls["analyticsTvl"])["items"]
        pinned = gateway.pin(web3.eth.block_number)
        assert tvl[-1]["principalRaw"] == str(
            pinned.total_staked("flexible") + pinned.total_staked("locked")
        )
        assert tvl[-1]["partial"] and tvl[-1]["carriedForward"]
        assert not tvl[-2]["partial"] and tvl[-2]["netFlowRaw"] == "0"
        setup_day = (
            datetime.fromtimestamp(web3.eth.get_block(1)["timestamp"], UTC)
            .date()
            .isoformat()
        )
        assert tvl[0]["day"] == setup_day
        assert (
            tvl[-1]["activeUsers"] == get(urls["adminOverview"])["activeStakers"] == 3
        )
        assert tvl[-1]["cumulativeUsers"] == 3
        base_samples = get(urls["analyticsPerformance"])
        assert all(
            pool["items"][0]["value"] == "100.00000000"
            for pool in base_samples["pools"]
        )

        fork = rpc("evm_snapshot")
        send(flex.functions.withdraw(identifier, 100 * unit), wallet)
        sync()
        assert get(urls["analyticsTvl"])["items"][-1]["netFlowRaw"] == str(-100 * unit)
        assert rpc("evm_revert", fork)
        send(flex.functions.withdraw(identifier, 200 * unit), wallet)
        sync()
        assert get(urls["analyticsTvl"])["items"][-1]["netFlowRaw"] == str(-200 * unit)
        canonical = {name: get(path) for name, path in urls.items()}
        sync(rebuild=True)
        for name in urls.keys() - {"adminOverview"}:
            assert get(urls[name]) == canonical[name], name

        # Emulate an indexed schema-0002 DB upgrading without losing raw history.
        with writer(settings) as engine, engine.begin() as connection:
            config = migration_config(settings)
            config.attributes["connection"] = connection
            command.downgrade(config, "0002")
        migrate(settings)
        assert client.get(urls["analyticsTvl"]).status_code == 503
        sync()
        # Operational timestamps may change on successful verification.
        for name in urls.keys() - {"adminOverview"}:
            assert canonical[name] == get(urls[name])
        samples = os.getenv("FIN_ANALYTICS_SAMPLES")
        if samples:
            artifact = {name: client.get(path).json() for name, path in urls.items()}
            artifact["activityCsv"] = client.get(f"{user}/activity.csv?limit=2").text
            Path(samples).write_text(
                json.dumps(artifact, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )

        expiry = max(
            manifest.poolConfig.flexible.rewardEnd, manifest.poolConfig.locked.rewardEnd
        )
        rpc("evm_setNextBlockTimestamp", expiry + DAY)
        rpc("evm_mine")
        sync()
        assert get(f"{user}/portfolio")["weightedAprBps"] == 0
        curves = get(urls["analyticsPerformance"])["pools"]
        assert all(curve["items"][-1]["effectiveAprBps"] == 0 for curve in curves)
        for curve in curves:
            config = getattr(manifest.poolConfig, curve["poolId"])
            base = max(
                manifest.poolConfig.flexible.rewardStart,
                manifest.poolConfig.locked.rewardStart,
            )
            elapsed = config.rewardEnd - base
            digits = 10**10 + (config.aprBps * elapsed * 10**6) // (365 * DAY)
            point = curve["items"][-1]
            assert point["value"] == f"{digits // 10**8}.{digits % 10**8:08d}"
            assert point["timestamp"] == datetime.fromtimestamp(
                config.rewardEnd, UTC
            ).isoformat().replace("+00:00", "Z")
        full = get(urls["analyticsTvl"])
        assert len(full["items"]) == 366 and full["nextCursor"]
        tail = get(urls["analyticsTvl"] + "&cursor=" + full["nextCursor"])
        assert tail["items"][0]["day"] > full["items"][-1]["day"]
        assert len(get(f"{root}/analytics/tvl?range=7D")["items"]) == 7
