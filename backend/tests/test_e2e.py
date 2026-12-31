"""Opt-in process-level acceptance. Only the isolated launcher enables this test."""

import csv
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from typing import Any
from collections.abc import Iterator
from contextlib import contextmanager

import httpx
import pytest
from reference.model import accrue, referral
from web3 import Web3
from web3.types import RPCEndpoint

from fin_backend.database import reader
from fin_backend.deployment import ZERO, connect
from fin_backend.gateway import Web3Gateway
from fin_backend.ingestion import EventRepository
from fin_backend.projection import DERIVED, reconcile
from fin_backend.repositories import Namespace
from fin_backend.schema_v1 import raw_events, checkpoints, block_headers
from fin_backend.settings import Settings

ROOT = Path(__file__).resolve().parents[2]
UNIT = 10**18


@contextmanager
def api_server() -> Iterator[httpx.Client]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        fd = sock.fileno()
        with (
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "fin_backend.api:create_app",
                    "--factory",
                    "--fd",
                    str(fd),
                    "--no-access-log",
                ],
                pass_fds=(fd,),
            ) as process,
            httpx.Client(
                base_url=f"http://127.0.0.1:{sock.getsockname()[1]}", trust_env=False
            ) as client,
        ):
            try:
                for _ in range(150):
                    assert process.poll() is None
                    try:
                        client.get("/health/live").raise_for_status()

                    except httpx.ConnectError:
                        time.sleep(0.1)
                        continue
                    yield client
                    return
                pytest.fail("API startup timed out")
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()


@pytest.mark.skipif(not os.getenv("FIN_E2E_COMMIT"), reason="use scripts/fin/e2e.py")
def test_cross_stack() -> None:
    settings = Settings.from_env()
    url = settings.rpc_url.get_secret_value()
    assert (
        url
        == os.environ["FIN_DEPLOYMENT_RPC"]
        == f"http://127.0.0.1:{os.environ['FIN_ANVIL_PORT']}"
    )
    chain = connect(url)
    assert chain.eth.chain_id == 31337 and chain.client_version.startswith("anvil/")
    assert chain.eth.block_number == 0 and not settings.database.exists()
    cli = [sys.executable, "-m", "fin_backend"]

    def worker(action: str) -> None:
        subprocess.run([*cli, action], check=True, timeout=60)

    subprocess.run(
        [
            sys.executable,
            "-m",
            "fin_backend.deployment",
            "deploy",
            "--root",
            str(settings.root),
            "--source-commit",
            os.environ["FIN_E2E_COMMIT"],
            "--journal",
            str(settings.root / "receipts.json"),
        ],
        check=True,
        timeout=90,
    )
    for path in (settings.root / "shared/abi").glob("*.json"):
        assert path.read_bytes() == (ROOT / "shared/abi" / path.name).read_bytes()
    for action in ("migrate", "register", "verify"):
        worker(action)
    gateway = Web3Gateway(settings)
    manifest = gateway.manifest

    def functions(role: str) -> Any:
        item = getattr(manifest.contracts, role)
        return chain.eth.contract(
            address=Web3.to_checksum_address(item.address),
            abi=json.loads((settings.root / item.abiPath).read_bytes()),
        ).functions

    faucet, flex, lock = map(functions, ("faucet", "flexible", "locked"))

    def rpc(name: str, *args: object) -> Any:
        return chain.manager.request_blocking(RPCEndpoint(name), list(args))

    alice, bob = [Web3.to_checksum_address("0x" + x * 20) for x in ("aa", "bb")]
    for account in (alice, bob):
        rpc("anvil_setBalance", account, hex(10 * UNIT))
        rpc("anvil_impersonateAccount", account)
    start = chain.eth.get_block("latest")["timestamp"] + 60

    def send(sender: str, fn: Any, t: int, *, reject: bool = False) -> None:
        rpc("evm_setNextBlockTimestamp", start + t)
        tx = fn.transact({"from": sender, "gas": 1500000})
        receipt = chain.eth.wait_for_transaction_receipt(tx, timeout=10)
        block = chain.eth.get_block(receipt["blockHash"])
        with (settings.root / "timeline.jsonl").open("a") as log:
            print(
                json.dumps(
                    dict(
                        operation=fn.fn_name,
                        tx=Web3.to_hex(tx),
                        height=receipt["blockNumber"],
                        hash=Web3.to_hex(receipt["blockHash"]),
                        timestamp=block["timestamp"],
                        status=receipt["status"],
                    )
                ),
                file=log,
            )
        assert block["timestamp"] == start + t and receipt["status"] == int(not reject)
        print(
            "receipt",
            receipt["blockNumber"],
            fn.fn_name,
            block["timestamp"],
            receipt["status"],
        )
        if reject:
            assert not receipt["logs"]

    with api_server() as client:
        assert client.get("/openapi.json").json() == json.loads(
            (ROOT / "shared/schemas/openapi.json").read_bytes()
        )
        assert client.get("/health/ready").status_code == 503
        worker("sync")
        send(alice, faucet.claim(), 0)
        send(bob, faucet.claim(), 1)
        send(alice, faucet.claim(), 2, reject=True)
        for i, (wallet, pool) in enumerate(
            ((alice, "flexible"), (bob, "flexible"), (bob, "locked"))
        ):
            address = Web3.to_checksum_address(
                getattr(manifest.contracts, pool).address
            )
            send(wallet, functions("token").approve(address, 1000 * UNIT), 3 + i)
        send(alice, flex.stake(10 * UNIT - 1, ZERO), 6, reject=True)
        send(alice, flex.stake(10 * UNIT, ZERO), 7)
        send(bob, flex.stake(100 * UNIT + 1, alice), 8)
        send(bob, lock.stake(200 * UNIT, ZERO), 9)
        send(bob, flex.withdraw(2, 91 * UNIT), 10, reject=True)
        send(bob, lock.claim(1), 100)
        send(bob, lock.withdraw(1, 200 * UNIT), 308, reject=True)
        worker("sync")
        user = f"users/{bob}"
        ref = f"users/{alice}"

        def get(path: str) -> Any:
            result = client.get("/api/v1/" + path).raise_for_status().json()
            tip = chain.eth.get_block("latest")
            assert result["meta"]["blockHash"] == Web3.to_hex(tip["hash"])
            assert (
                result["meta"]["indexedBlock"] == tip["number"]
                and not result["meta"]["isStale"]
            )
            return result["data"]

        def audit() -> dict[str, Any]:
            tip = chain.eth.get_block("latest")
            height = tip["number"]
            digest = Web3.to_hex(tip["hash"])
            pin = gateway.pin(height, digest)
            assert client.get("/health/ready").status_code == 200
            assert get("system/sync")["reconciled"]
            with reader(settings) as conn:
                repo = EventRepository(conn, Namespace.of(manifest))
                assert repo.checkpoint() == (height, digest)
                assert conn.exec_driver_sql("PRAGMA integrity_check").scalar() == "ok"
                assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
                reconcile(repo, pin, manifest, exhaustive=True)
                rows = {
                    table.name: sorted(
                        json.dumps(dict(r), sort_keys=True) for r in repo.read(table)
                    )
                    for table in (*DERIVED, raw_events, block_headers, checkpoints)
                }
                logs = sorted(
                    (
                        r["block_number"],
                        r["tx_index"],
                        r["log_index"],
                        r["block_hash"],
                        r["tx_hash"],
                    )
                    for r in repo.read(raw_events)
                )
                assert logs == [
                    (
                        e["blockNumber"],
                        e["transactionIndex"],
                        e["logIndex"],
                        Web3.to_hex(e["blockHash"]),
                        Web3.to_hex(e["transactionHash"]),
                    )
                    for e in chain.eth.get_logs({"fromBlock": 1, "toBlock": height})
                ]
            overview = get("protocol/overview")
            pools = get("pools")
            budgets = {p["poolId"]: p["budget"] for p in pools}
            assert set(budgets) == {"flexible", "locked"}
            for field in ("stakingPaidRaw", "referralPaidRaw"):
                assert overview[field] == str(
                    sum(int(b[field]) for b in budgets.values())
                )
            total = 0
            for pool in pools:
                role = pool["poolId"]
                total += pin.total_staked(role)
                assert pool["stakedRaw"] == str(pin.total_staked(role))
                assert (
                    get(f"pools/{role}/history")["items"][-1]["principalRaw"]
                    == pool["stakedRaw"]
                )
                budget = functions(role).getBudgetState().call(block_identifier=height)
                assert pool["budget"] == dict(
                    zip(
                        (
                            "stakingFundedRaw",
                            "stakingPaidRaw",
                            "referralFundedRaw",
                            "referralPaidRaw",
                            "referralOutstandingRaw",
                        ),
                        map(str, budget),
                        strict=True,
                    )
                )
            assert (
                overview["principalTvlRaw"]
                == str(total)
                == get("analytics/tvl")["items"][-1]["principalRaw"]
            )
            for wallet in (alice, bob):
                base = f"users/{wallet}"
                balances = get(base + "/portfolio")["balances"]
                assert balances["availableRaw"] == str(pin.balance(wallet))
                positions = get(base + "/positions")["items"]
                rewards = {r["poolId"]: r for r in get(base + "/rewards")}
                assert rewards.keys() == budgets.keys()
                credit_total = 0
                for role, budget in budgets.items():
                    credit = pin.referral_credit(role, wallet)
                    credit_total += credit
                    # Only Bob claims staking rewards; only Alice is a referrer.
                    assert rewards[role] == {
                        "poolId": role,
                        "stakingPaidRaw": budget["stakingPaidRaw"]
                        if wallet == bob
                        else "0",
                        "stakingUnclaimedRaw": str(
                            sum(
                                int(p["earnedRaw"])
                                for p in positions
                                if p["poolId"] == role
                            )
                        ),
                        "referralPaidRaw": budget["referralPaidRaw"]
                        if wallet == alice
                        else "0",
                        "referralUnclaimedRaw": str(credit),
                    }
                    if wallet == alice:
                        assert budget["referralOutstandingRaw"] == str(credit)
                assert balances["claimableReferralRaw"] == str(credit_total)
                assert len(positions) == (1 if wallet == alice else 2)
                for pos in positions:
                    role = pos["poolId"]
                    pid = int(pos["positionId"])
                    assert pos["earnedRaw"] == str(pin.earned(role, pid))
                    assert pos["principalRaw"] == str(
                        functions(role)
                        .getPosition(pid)
                        .call(block_identifier=height)[1]
                    )
                    assert pos["withdrawableRaw"] == str(
                        functions(role).withdrawable(pid).call(block_identifier=height)
                    )
                assert balances["claimableRewardsRaw"] == str(
                    sum(int(p["earnedRaw"]) for p in positions)
                )
                assert balances["stakedRaw"] == str(
                    sum(int(p["principalRaw"]) for p in positions)
                )
            print(
                "verified",
                height,
                digest,
                "logs",
                len(logs),
                "principal",
                total,
                "paid",
                overview["stakingPaidRaw"],
                overview["referralPaidRaw"],
            )
            return {
                "rows": rows,
                "data": [
                    get(path)
                    for path in (
                        "protocol/overview",
                        "pools",
                        "analytics/tvl",
                        "analytics/performance",
                        user + "/points",
                        user + "/activity",
                        user + "/rewards",
                        ref + "/referrals",
                        user + "/positions",
                    )
                ],
            }

        audit()
        assert get(user + "/referrals")["referrer"] == alice.lower()
        assert get(user + "/portfolio")["balances"]["stakedRaw"] == str(300 * UNIT + 1)
        fork = rpc("evm_snapshot")
        send(bob, lock.withdraw(1, 200 * UNIT), 309)
        worker("sync")
        audit()
        cursor = get(user + "/activity?limit=1")["nextCursor"]
        assert cursor and rpc("evm_revert", fork)
        send(bob, lock.withdraw(1, 190 * UNIT), 309)
        worker("sync")
        audit()
        assert (
            client.get(
                "/api/v1/" + user + "/activity", params={"limit": 1, "cursor": cursor}
            ).status_code
            == 400
        )
        send(bob, flex.withdraw(2, 100 * UNIT + 1), 310)
        worker("sync")
        audit()
        closed = next(
            p for p in get(user + "/positions")["items"] if p["poolId"] == "flexible"
        )
        reward, _ = accrue(100 * UNIT + 1, 500, 302, 0)
        assert closed["status"] == "CLOSED" and closed["earnedRaw"] == str(reward)
        send(bob, flex.claim(2), 311)
        send(bob, flex.claim(2), 312, reject=True)
        send(alice, flex.claimReferralRewards(), 313)
        send(alice, lock.claimReferralRewards(), 314)
        send(alice, lock.claimReferralRewards(), 315, reject=True)
        send(alice, lock.withdraw(1, 10 * UNIT), 316, reject=True)
        send(alice, faucet.claim(), 86400)
        end = flex.getPoolConfig().call()[8] - start
        send(alice, flex.stake(10 * UNIT, ZERO), end, reject=True)
        send(bob, lock.claim(1), end + 600)
        worker("sync")
        canonical = audit()
        seconds = lock.getPoolConfig().call()[8] - start - 309
        locked_time = UNIT * (200 * 300 + 10 * seconds)
        expected_points = 100 + (locked_time + (100 * UNIT + 1) * 302) // (
            100 * UNIT * 86400
        )
        assert get(user + "/points")["totalPoints"] == str(expected_points)
        early, carry = accrue(200 * UNIT, 800, 91, 0)
        before_exit, carry = accrue(200 * UNIT, 800, 209, carry)
        after_exit, _ = accrue(10 * UNIT, 800, seconds, carry)
        first_credit, referral_carry = referral(early, 0)
        remaining, _ = referral(before_exit + after_exit, referral_carry)
        assert get(ref + "/portfolio")["balances"]["claimableReferralRaw"] == str(
            remaining
        )
        assert get("protocol/overview")["stakingPaidRaw"] == str(
            reward + early + before_exit + after_exit
        )
        assert get("protocol/overview")["principalTvlRaw"] == str(20 * UNIT)
        assert get(ref + "/portfolio")["balances"]["availableRaw"] == str(
            1990 * UNIT + int(get("protocol/overview")["referralPaidRaw"])
        )
        assert all(pool["currentAprBps"] == 0 for pool in get("pools"))
        assert get(ref + "/referrals")["directUsers"] == 1
        assert get("protocol/overview")["referralPaidRaw"] == str(
            referral(reward, 0)[0] + first_credit
        )
        activity = get(user + "/activity")["items"]
        exported = client.get("/api/v1/" + user + "/activity.csv").raise_for_status()
        assert list(csv.DictReader(io.StringIO(exported.text))) == [
            {k: "" if v is None else str(v) for k, v in item.items()}
            for item in activity
        ]
        with socket.socket() as unavailable:
            unavailable.bind(("127.0.0.1", 0))
            result = subprocess.run(
                [*cli, "sync"],
                env={
                    **os.environ,
                    "FIN_RPC_URL": f"http://127.0.0.1:{unavailable.getsockname()[1]}",
                },
                timeout=30,
            )
            assert result.returncode == 1
        assert client.get("/health/ready").status_code == 503
        assert (
            client.get("/api/v1/analytics/tvl")
            .raise_for_status()
            .json()["meta"]["isStale"]
        )
        for action in ("sync", "rebuild"):
            worker(action)
            assert audit() == canonical
