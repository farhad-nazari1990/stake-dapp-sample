from pathlib import Path
import json
import logging
import os
import shutil
from typing import Any, Iterator
from unittest.mock import Mock

import pytest
import requests
from pydantic import SecretStr, ValidationError
from web3 import Web3
from web3.types import RPCEndpoint

from fin_backend.deployment import DeploymentError, Manifest, ZERO, connect, encoded
from fin_backend.gateway import MAX_LOG_BLOCKS, ReadProvider, RpcError, Web3Gateway
from fin_backend.settings import Settings


@pytest.fixture
def transport(
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[tuple[ReadProvider, Mock, Mock]]:
    request, delay = Mock(), Mock()
    monkeypatch.setattr(Web3.HTTPProvider, "make_request", request)
    monkeypatch.setattr("fin_backend.gateway.time.sleep", delay)
    yield (
        ReadProvider(
            Settings(rpc_url=SecretStr("http://localhost/secret"), rpc_attempts=3)
        ),
        request,
        delay,
    )


@pytest.mark.parametrize(
    ("failure", "category"),
    [
        (requests.Timeout("secret"), "timeout"),
        (requests.ConnectionError("secret"), "connection failed"),
    ],
)
def test_retries_are_finite_and_redacted(
    transport: tuple[ReadProvider, Mock, Mock],
    caplog: pytest.LogCaptureFixture,
    failure: Exception,
    category: str,
) -> None:
    provider, request, delay = transport
    request.side_effect = failure
    with (
        caplog.at_level(logging.WARNING),
        pytest.raises(RpcError, match=category) as error,
    ):
        provider.make_request(RPCEndpoint("eth_chainId"), [])
    assert request.call_count == 3
    assert delay.call_count == 2
    assert "secret" not in caplog.text + str(error.value)
    assert error.value.__suppress_context__ or error.value.__context__ is None


def http_error(status: int, retry_after: str = "") -> requests.HTTPError:
    response = requests.Response()
    response.status_code = status
    response.headers["Retry-After"] = retry_after
    return requests.HTTPError("secret url", response=response)


def test_429_honors_capped_backoff_then_succeeds(
    transport: tuple[ReadProvider, Mock, Mock],
) -> None:
    provider, request, delay = transport
    request.side_effect = [
        http_error(429, "100"),
        {"error": {"code": -32000, "message": "rate limited"}},
        {"result": "0x7a69"},
    ]
    assert provider.make_request(RPCEndpoint("eth_chainId"), [])["result"] == "0x7a69"
    assert request.call_count == 3
    assert delay.call_args_list[0].args == (5.0,)
    assert 0.4 <= delay.call_args_list[1].args[0] <= 0.5


def test_does_not_retry_permanent_errors_or_send(
    transport: tuple[ReadProvider, Mock, Mock],
) -> None:
    provider, request, delay = transport
    with pytest.raises(RpcError, match="not permitted"):
        provider.make_request(RPCEndpoint("eth_sendTransaction"), [])
    request.assert_not_called()
    request.side_effect = [
        http_error(401),
        {"error": {"code": -32005, "message": "block range too wide"}},
        {"error": {"code": -32602, "message": "secret input"}},
        {"jsonrpc": "2.0"},
    ]
    for method, category in [
        ("eth_call", "HTTP request rejected"),
        ("eth_getLogs", "log range limit"),
        ("eth_call", "RPC request rejected"),
        ("eth_call", "invalid RPC response"),
    ]:
        with pytest.raises(RpcError, match=category):
            provider.make_request(RPCEndpoint(method), [])
    assert request.call_count == 4
    delay.assert_not_called()


def test_settings_do_not_surface_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FIN_RPC_URL", "http://user:secret@127.0.0.1:8545")
    monkeypatch.setenv("FIN_RPC_TIMEOUT", "2.5")
    assert Settings.from_env().rpc_timeout == 2.5
    assert "secret" not in str(Settings.from_env())
    monkeypatch.setenv("FIN_RPC_URL", "not a URL with secret")
    with pytest.raises(ValidationError) as error:
        Settings.from_env()
    assert "secret" not in str(error.value)


@pytest.fixture
def integration() -> Settings:
    if os.getenv("FIN_INTEGRATION_ROOT") is None:
        pytest.skip("run the local Anvil persistence acceptance fixture")
    return Settings.from_env()


def test_anvil_pinned_state_and_logs(integration: Settings) -> None:
    gateway = Web3Gateway(integration)
    manifest = gateway.manifest
    pinned = gateway.pin(manifest.setupBlock, manifest.setupBlockHash)
    assert pinned.balance(manifest.deployer) == 2_100_000 * 10**18
    assert pinned.total_staked("flexible") == 0
    assert pinned.pool_config("locked").lock_duration == 300
    assert pinned.budget("flexible").staking_funded == 300_000 * 10**18
    with pytest.raises(RpcError, match="hash mismatch"):
        gateway.pin(manifest.setupBlock, manifest.genesisHash)
    with pytest.raises(ValueError, match="unbounded"):
        gateway.logs(0, MAX_LOG_BLOCKS)

    # Test-only local writes to prove that historical reads do not fall back to latest.
    url = integration.rpc_url.get_secret_value()
    assert url.startswith("http://127.0.0.1:")
    web3 = connect(url)
    assert web3.eth.chain_id == 31337 and web3.client_version.startswith("anvil/")
    snapshot = web3.manager.request_blocking(RPCEndpoint("evm_snapshot"), [])
    owner = Web3.to_checksum_address(manifest.deployer)
    test_amount = 10 * 10**18 + 1
    token, pool = (
        web3.eth.contract(
            address=Web3.to_checksum_address(record.address),
            abi=json.loads((integration.root / record.abiPath).read_bytes()),
        )
        for record in (manifest.contracts.token, manifest.contracts.flexible)
    )
    approval = token.functions.approve(pool.address, test_amount).transact(
        {"from": owner}
    )
    assert web3.eth.wait_for_transaction_receipt(approval)["status"] == 1
    stake = pool.functions.stake(test_amount, ZERO).transact({"from": owner})
    receipt = web3.eth.wait_for_transaction_receipt(stake)
    assert receipt["status"] == 1
    current = gateway.pin(receipt["blockNumber"])
    assert current.total_staked("flexible") == test_amount
    assert current.staked_by("flexible", owner) == test_amount
    assert current.position("flexible", 1).principal == test_amount
    assert current.withdrawable("flexible", 1) == test_amount
    assert current.earned("flexible", 1) == 0
    assert current.referral_credit("flexible", owner) == 0
    assert pinned.total_staked("flexible") == 0
    assert current.balance(owner) == pinned.balance(owner) - test_amount
    logs = gateway.logs(receipt["blockNumber"], receipt["blockNumber"])
    assert logs and all(log.block_hash == current.header.hash for log in logs)
    assert {log.address for log in logs} == {
        manifest.contracts.flexible.address,
        manifest.contracts.token.address,
        manifest.contracts.registry.address,
    }
    assert web3.manager.request_blocking(RPCEndpoint("evm_revert"), [snapshot])
    with pytest.raises(RpcError, match="RPC request rejected"):
        current.total_staked("flexible")


def test_anvil_rejects_artifact_and_identity_mismatches(
    integration: Settings, tmp_path: Path
) -> None:
    (tmp_path / "contracts").symlink_to(
        integration.root / "contracts", target_is_directory=True
    )
    shutil.copytree(integration.root / "shared", tmp_path / "shared")
    settings = integration.model_copy(update={"root": tmp_path})
    manifest = Manifest.model_validate_json(settings.manifest.read_bytes())
    cases: tuple[tuple[dict[str, Any], str], ...] = (
        ({"chainId": 11155111, "network": "sepolia"}, "wrong deployment chain"),
        ({"genesisHash": "0x" + "00" * 32}, "wrong deployment chain"),
        (
            {
                "contracts": manifest.contracts.model_copy(
                    update={
                        "flexible": manifest.contracts.flexible.model_copy(
                            update={"address": ZERO}
                        )
                    }
                )
            },
            "manifest does not match",
        ),
    )
    for changes, message in cases:
        settings.manifest.write_bytes(
            encoded(manifest.model_copy(update=changes).model_dump())
        )
        with pytest.raises(DeploymentError, match=message):
            Web3Gateway(settings)
    settings.manifest.write_bytes(encoded(manifest.model_dump()))
    (tmp_path / manifest.contracts.token.abiPath).write_bytes(b"[]\n")
    with pytest.raises(DeploymentError, match="ABI mismatch"):
        Web3Gateway(settings)
