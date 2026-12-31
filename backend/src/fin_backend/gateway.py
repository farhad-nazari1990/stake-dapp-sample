"""Read-only validated chain adapter. No signing or transaction submission."""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from typing import Literal, NamedTuple, Protocol, cast

import requests
from eth_utils.abi import get_abi_output_types
from hexbytes import HexBytes
from web3 import Web3
from web3.contract import Contract
from web3.providers.rpc import HTTPProvider
from web3.types import FilterParams, RPCEndpoint, RPCResponse

from fin_backend.deployment import Deployment, Manifest
from fin_backend.settings import Settings

PoolKey = Literal["flexible", "locked"]
LOG = logging.getLogger(__name__)
READ_METHODS = frozenset(
    {
        "eth_chainId",
        "eth_blockNumber",
        "eth_getBlockByNumber",
        "eth_getTransactionByHash",
        "eth_getTransactionReceipt",
        "eth_getCode",
        "eth_call",
        "eth_getLogs",
    }
)
MAX_LOG_BLOCKS = 2000


class RpcError(RuntimeError):
    """Redacted transport or provider failure."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        super().__init__(kind)


class ReadProvider(HTTPProvider):
    def __init__(self, settings: Settings) -> None:
        self.attempts = settings.rpc_attempts
        session = requests.Session()
        session.trust_env = False
        super().__init__(
            settings.rpc_url.get_secret_value(),
            session=session,
            request_kwargs={"timeout": settings.rpc_timeout, "allow_redirects": False},
            exception_retry_configuration=None,
        )

    def make_request(self, method: RPCEndpoint, params: object) -> RPCResponse:
        if method not in READ_METHODS:
            raise RpcError("method is not permitted")
        for attempt in range(self.attempts):
            retry_after = 0.0
            try:
                response = super().make_request(method, params)
            except requests.HTTPError as exc:
                status = exc.response.status_code if exc.response is not None else 0
                if status == 429 and exc.response is not None:
                    header = exc.response.headers.get("Retry-After", "")
                    if header.isascii() and header.isdecimal() and len(header) <= 9:
                        retry_after = min(float(header), 5.0)
                if status == 429:
                    kind = "rate limited"
                elif status in (408, 500, 502, 503, 504):
                    kind = "upstream unavailable"
                else:
                    raise RpcError("HTTP request rejected") from None
            except requests.Timeout:
                kind = "timeout"
            except requests.ConnectionError:
                kind = "connection failed"
            except (requests.RequestException, ValueError):
                raise RpcError("invalid RPC response") from None
            else:
                if "error" not in response:
                    if "result" not in response:
                        raise RpcError("invalid RPC response")
                    return response
                error = response["error"]
                if not isinstance(error, dict):
                    raise RpcError("invalid RPC response")
                code = error.get("code")
                message = str(error.get("message", "")).lower()
                if (
                    code in (429, -32016)
                    or "rate limit" in message
                    or "too many requests" in message
                ):
                    kind = "rate limited"
                elif method == "eth_getLogs" and (
                    code == -32005
                    or any(
                        term in message
                        for term in (
                            "block range",
                            "query returned more",
                            "response size",
                            "too many results",
                        )
                    )
                ):
                    raise RpcError("log range limit")
                else:
                    raise RpcError("RPC request rejected")
            if attempt + 1 == self.attempts:
                raise RpcError(kind)
            LOG.warning(
                "rpc_retry method=%s reason=%s attempt=%d", method, kind, attempt + 1
            )
            time.sleep(
                max(retry_after, min(2.0, 0.2 * 2**attempt) + random.uniform(0, 0.1))
            )
        raise AssertionError("retry budget must be positive")


@dataclass(frozen=True)
class Header:
    number: int
    hash: str
    parent_hash: str
    timestamp: int


@dataclass(frozen=True)
class ChainLog:
    address: str
    block_number: int
    block_hash: str
    tx_hash: str
    tx_index: int
    log_index: int
    topics: tuple[str, ...]
    data: str
    removed: bool


class PoolConfig(NamedTuple):
    token: str
    registry: str
    apr_bps: int
    referral_bps: int
    min_stake: int
    capacity: int
    lock_duration: int
    reward_start: int
    reward_end: int
    max_active_positions: int
    deposits_paused: bool
    activated: bool


class BudgetState(NamedTuple):
    staking_funded: int
    staking_paid: int
    referral_funded: int
    referral_paid: int
    referral_outstanding: int


class Position(NamedTuple):
    owner: str
    principal: int
    accrued_rewards: int
    reward_remainder: int
    opened_at: int
    unlock_at: int
    last_accrual_time: int
    closed: bool


class BlockReader(Protocol):
    @property
    def header(self) -> Header: ...

    def balance(self, wallet: str) -> int: ...
    def pool_config(self, pool: PoolKey) -> PoolConfig: ...
    def budget(self, pool: PoolKey) -> BudgetState: ...
    def total_staked(self, pool: PoolKey) -> int: ...
    def staked_by(self, pool: PoolKey, wallet: str) -> int: ...
    def referral_credit(self, pool: PoolKey, wallet: str) -> int: ...
    def position(self, pool: PoolKey, position_id: int) -> Position: ...
    def earned(self, pool: PoolKey, position_id: int) -> int: ...
    def withdrawable(self, pool: PoolKey, position_id: int) -> int: ...


class Gateway(Protocol):
    manifest: Manifest

    def header(self, block: int | Literal["latest"]) -> Header: ...
    def logs(self, start: int, end: int) -> list[ChainLog]: ...
    def pin(self, number: int, expected_hash: str | None = None) -> BlockReader: ...


class Web3Gateway:
    def __init__(self, settings: Settings) -> None:
        self._web3 = Web3(ReadProvider(settings))
        manifest = Manifest.model_validate_json(settings.manifest.read_bytes())
        deployment = Deployment(settings.root, self._web3, manifest.deployer)
        self.manifest = deployment.validate(manifest)
        self._contracts: dict[str, Contract] = {
            name: deployment.contract(name)
            for name in manifest.contracts.model_fields_set
        }

    def header(self, block: int | Literal["latest"]) -> Header:
        record = self._web3.eth.get_block(block)
        return Header(
            record["number"],
            Web3.to_hex(record["hash"]),
            Web3.to_hex(record["parentHash"]),
            record["timestamp"],
        )

    def logs(self, start: int, end: int) -> list[ChainLog]:
        if start < 0 or not 0 < end - start + 1 <= MAX_LOG_BLOCKS:
            raise ValueError("invalid or unbounded log range")
        query: FilterParams = {
            "fromBlock": start,
            "toBlock": end,
            "address": [
                Web3.to_checksum_address(contract.address)
                for contract in self._contracts.values()
                if contract.address is not None
            ],
        }
        return [
            ChainLog(
                log["address"].lower(),
                log["blockNumber"],
                Web3.to_hex(log["blockHash"]),
                Web3.to_hex(log["transactionHash"]),
                log["transactionIndex"],
                log["logIndex"],
                tuple(Web3.to_hex(topic) for topic in log["topics"]),
                Web3.to_hex(log["data"]),
                log.get("removed", False),
            )
            for log in self._web3.eth.get_logs(query)
        ]

    def pin(self, number: int, expected_hash: str | None = None) -> BlockReader:
        if number < 0:
            raise ValueError("expected a nonnegative block number")
        header = self.header(number)
        if expected_hash is not None and header.hash != expected_hash:
            raise RpcError("pinned block hash mismatch")
        return _PinnedBlock(self._web3, self._contracts, header)


@dataclass(frozen=True)
class _PinnedBlock:
    web3: Web3
    contracts: dict[str, Contract]
    header: Header

    def _call(self, key: str, function: str, *args: object) -> object:
        contract = self.contracts[key]
        types = get_abi_output_types(contract.get_function_by_name(function).abi)
        tx = {"to": contract.address, "data": contract.encode_abi(function, args=args)}
        # Bypass Web3's number-based contract-call helper: EIP-1898 requires
        # the specified block hash to be canonical, including across a reorg.
        result = self.web3.manager.request_blocking(
            RPCEndpoint("eth_call"),
            [tx, {"blockHash": self.header.hash, "requireCanonical": True}],
        )
        decoded = self.web3.codec.decode(types, HexBytes(result))
        (value,) = decoded
        return value

    def balance(self, wallet: str) -> int:
        return cast(
            int, self._call("token", "balanceOf", Web3.to_checksum_address(wallet))
        )

    def pool_config(self, pool: PoolKey) -> PoolConfig:
        value = cast(
            tuple[str, str, int, int, int, int, int, int, int, int, bool, bool],
            self._call(pool, "getPoolConfig"),
        )
        return PoolConfig(*value)

    def budget(self, pool: PoolKey) -> BudgetState:
        return BudgetState(
            *cast(tuple[int, int, int, int, int], self._call(pool, "getBudgetState"))
        )

    def total_staked(self, pool: PoolKey) -> int:
        return cast(int, self._call(pool, "totalStaked"))

    def staked_by(self, pool: PoolKey, wallet: str) -> int:
        return cast(
            int, self._call(pool, "totalStakedBy", Web3.to_checksum_address(wallet))
        )

    def referral_credit(self, pool: PoolKey, wallet: str) -> int:
        return cast(
            int,
            self._call(
                pool, "claimableReferralRewards", Web3.to_checksum_address(wallet)
            ),
        )

    def position(self, pool: PoolKey, position_id: int) -> Position:
        value = cast(
            tuple[str, int, int, int, int, int, int, bool],
            self._call(pool, "getPosition", position_id),
        )
        return Position(*value)

    def earned(self, pool: PoolKey, position_id: int) -> int:
        return cast(int, self._call(pool, "earned", position_id))

    def withdrawable(self, pool: PoolKey, position_id: int) -> int:
        return cast(int, self._call(pool, "withdrawable", position_id))
