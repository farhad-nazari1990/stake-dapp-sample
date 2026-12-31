import json
import os
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from web3 import Web3
from web3.types import RPCEndpoint

from fin_backend.api import create_app, openapi_bytes
from fin_backend.database import writer
from fin_backend.deployment import ZERO, connect
from fin_backend.gateway import RpcError, Web3Gateway
from fin_backend.ingestion import Ingestor
from fin_backend.projection import Projector, snapshot
from fin_backend.settings import Settings
from fin_backend.worker import cycle


def test_schema_drift() -> None:
    assert (
        openapi_bytes()
        == (Settings().root / "shared/schemas/openapi.json").read_bytes()
    )


def test_no_snapshot_health_cors_and_limits(tmp_path: Path) -> None:
    settings = Settings(
        database_path=tmp_path / "missing.sqlite3",
        cors_origins="http://localhost:3000",
        api_requests_per_minute=1,
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/health/live").json() == {"status": "live"}
        assert client.get("/health/ready").status_code == 503
        headers = {"Origin": "http://localhost:3000"}
        response = client.get("/api/v1/pools", headers=headers)
        assert response.status_code == 503
        assert response.headers["access-control-allow-origin"] == headers["Origin"]
        assert response.json()["error"]["requestId"] == response.headers["x-request-id"]
        response = client.get(
            "/api/v1/pools", headers={"Origin": "https://invalid.example"}
        )
        assert response.status_code == 429 and response.headers["retry-after"] == "60"
        assert "access-control-allow-origin" not in response.headers
        assert not settings.database.exists()


@pytest.mark.skipif(
    not os.getenv("FIN_INTEGRATION_ROOT"), reason="requires isolated Anvil"
)
def test_api_pinned_portfolio_pages_and_stale() -> None:
    settings = Settings.from_env()
    url = settings.rpc_url.get_secret_value()
    assert url.startswith("http://127.0.0.1:")
    web3 = connect(url)
    assert web3.eth.chain_id == 31337 and web3.client_version.startswith("anvil/")
    gateway = Web3Gateway(settings)
    manifest = gateway.manifest
    owner = Web3.to_checksum_address(manifest.deployer)
    empty = "0x" + "de" * 20
    unit = 10**18
    record = manifest.contracts.flexible
    token_record = manifest.contracts.token

    def contract(address: str, abi_path: str) -> Any:
        return web3.eth.contract(
            address=Web3.to_checksum_address(address),
            abi=json.loads((settings.root / abi_path).read_bytes()),
        )

    flex = contract(record.address, record.abiPath)
    token = contract(token_record.address, token_record.abiPath)

    def send(fn: Any) -> None:
        tx = fn.transact({"from": owner})
        assert web3.eth.wait_for_transaction_receipt(tx)["status"] == 1

    def rpc(method: str, *args: object) -> Any:
        return web3.manager.request_blocking(RPCEndpoint(method), list(args))

    def sync() -> None:
        with writer(settings) as engine:
            cycle(
                settings,
                engine,
                Ingestor(settings, gateway, Projector(manifest), snapshot),
                exhaustive=True,
            )

    send(token.functions.transfer(Web3.to_checksum_address(empty), unit + 1))
    send(token.functions.approve(flex.address, 20 * unit + 1))
    stake = flex.functions.stake(20 * unit + 1, ZERO).transact({"from": owner})
    receipt = web3.eth.wait_for_transaction_receipt(stake)
    assert receipt["status"] == 1
    identifier = flex.events.Staked().process_receipt(receipt)[0]["args"]["positionId"]
    rpc("evm_increaseTime", 600)
    send(flex.functions.withdraw(identifier, 20 * unit + 1))
    sync()
    app = create_app(settings, lambda _: gateway)
    prefix = "/api/v1"
    user = f"{prefix}/users/{owner}"
    with TestClient(app) as client:
        for path in (
            "protocol/overview",
            "pools",
            "pools/flexible",
            "system/status",
            "system/sync",
            f"users/{owner}/rewards",
            f"users/{owner}/referrals",
        ):
            response = client.get(f"{prefix}/{path}")
            assert response.status_code == 200, response.text
            assert set(response.json()) == {"data", "meta"}
            assert response.json()["meta"]["dataAsOf"].endswith("Z")
        assert client.get("/health/ready").status_code == 200
        assert client.get(f"{prefix}/pools/incorrect").status_code == 404
        assert client.get(f"{prefix}/users/bad/positions").status_code == 422
        assert client.get(user + "/positions?limit=101").status_code == 422
        assert client.get(user + "/positions?cursor=garbage").status_code == 400
        assert client.get(f"{prefix}/users/{empty}/activity").json()["data"] == {
            "items": [],
            "nextCursor": None,
        }
        assert (
            client.get(f"{prefix}/users/{empty}/positions").json()["data"]["items"]
            == []
        )
        unused = client.get(f"{prefix}/users/{empty}/portfolio").json()["data"]
        assert (
            unused["balances"]["availableRaw"] == str(unit + 1)
            and unused["weightedAprBps"] is None
        )
        projected = client.get(user + "/portfolio").json()
        pinned = gateway.pin(
            projected["meta"]["indexedBlock"], projected["meta"]["blockHash"]
        )
        assert projected["data"]["balances"]["availableRaw"] == str(
            pinned.balance(owner)
        )
        assert client.get(f"{prefix}/protocol/overview").json()["data"][
            "principalTvlRaw"
        ] == str(pinned.total_staked("flexible") + pinned.total_staked("locked"))
        sponsor = client.get(user + "/referrals").json()["data"]
        assert sponsor["directUsers"] == 1
        for entry in sponsor["pools"]:
            assert entry["outstandingRaw"] == str(
                pinned.referral_credit(entry["poolId"], owner)
            )
        first = client.get(user + "/positions", params={"limit": 1}).json()["data"]
        closed = first["items"][0]
        assert closed["positionId"] == str(identifier) and closed["status"] == "CLOSED"
        assert closed["earnedRaw"] == str(pinned.earned("flexible", identifier)) != "0"
        cursor = first["nextCursor"]
        assert cursor
        second = client.get(
            user + "/positions", params={"limit": 1, "cursor": cursor}
        ).json()["data"]
        assert second["items"][0]["positionId"] != closed["positionId"]
        assert (
            client.get(
                user + "/positions",
                params={"limit": 1, "cursor": cursor, "pool": "locked"},
            ).status_code
            == 400
        )
        page = client.get(user + "/activity?limit=1").json()["data"]
        next_page = client.get(
            user + "/activity", params={"limit": 1, "cursor": page["nextCursor"]}
        ).json()["data"]
        assert page["items"][0] != next_page["items"][0]
        assert (
            client.get(user + "/activity?kind=Staked").json()["data"]["items"][0][
                "kind"
            ]
            == "Staked"
        )
        with patch.object(Web3Gateway, "pin", side_effect=RpcError("timeout")):
            cached = client.get(user + "/portfolio")
            assert cached.status_code == 200 and cached.json()["meta"]["isStale"]
            assert client.get(f"{prefix}/users/{ZERO}/portfolio").status_code == 503
            assert client.get("/health/ready").status_code == 503
            assert client.get(f"{prefix}/pools").json()["meta"]["isStale"]
        assert client.get(user + "/portfolio").status_code == 200
        assert client.get("/health/ready").status_code == 200

        with patch("fin_backend.worker.time.time", return_value=10**11):
            assert client.get("/health/ready").status_code == 503
            assert client.get(f"{prefix}/pools").json()["meta"]["isStale"]

        point = rpc("evm_snapshot")
        send(flex.functions.claim(identifier))
        sync()
        replaced = client.get(user + "/activity?limit=1").json()["data"]["nextCursor"]
        assert replaced
        assert rpc("evm_revert", point)
        rpc("evm_mine")
        sync()
        assert (
            client.get(
                user + "/activity", params={"limit": 1, "cursor": replaced}
            ).status_code
            == 400
        )
        assert (
            client.get(user + "/positions?limit=1").json()["data"]["items"][0]["status"]
            == "CLOSED"
        )
