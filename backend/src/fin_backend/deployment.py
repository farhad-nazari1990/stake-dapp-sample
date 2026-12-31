"""Task 06 deployment artifacts and fail-closed RPC validation."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal, cast

import requests
from hexbytes import HexBytes
from pydantic import BaseModel, ConfigDict, Field
from web3 import Web3
from web3.types import BlockIdentifier, Nonce, TxParams, TxReceipt, Wei
from web3.utils import get_create_address

UNIT = 10**18
ZERO = Web3.to_checksum_address("0x" + "00" * 20)
NETWORKS = {31337: "anvil", 11155111: "sepolia"}
NAMES = {
    "token": "FINToken",
    "faucet": "Faucet",
    "registry": "ReferralRegistry",
    "flexible": "StakingPool",
    "locked": "StakingPool",
}
BUDGETS = {
    "flexible": (300_000 * UNIT, 40_000 * UNIT),
    "locked": (500_000 * UNIT, 60_000 * UNIT),
}
STEPS = (
    *NAMES,
    "authorize-flexible",
    "authorize-locked",
    "freeze",
    "inventory",
    "approve-flexible",
    "fund-flexible",
    "approve-locked",
    "fund-locked",
    "activate-flexible",
    "activate-locked",
)
Hash = Annotated[str, Field(pattern=r"^0x[0-9a-f]{64}$")]
Address = Annotated[str, Field(pattern=r"^0x[0-9a-f]{40}$")]
Commit = Annotated[str, Field(pattern=r"^[0-9a-f]{40}$")]
BlockNumber = Annotated[int, Field(ge=1)]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Receipt(Record):
    transactionHash: Hash
    block: BlockNumber
    blockHash: Hash


class ContractRecord(Record):
    address: Address
    deploymentBlock: BlockNumber
    deploymentBlockHash: Hash
    abiPath: str
    abiHash: Hash
    runtimeCodeHash: Hash


class Contracts(Record):
    token: ContractRecord
    faucet: ContractRecord
    registry: ContractRecord
    flexible: ContractRecord
    locked: ContractRecord


class Pool(Record):
    aprBps: Literal[500, 800]
    lockDuration: Literal[0, 300]
    referralBps: Literal[1000]
    minStake: Literal["10000000000000000000"]
    capacity: Literal["5000000000000000000000000"]
    maxActivePositions: Literal[10]
    rewardStart: Annotated[int, Field(ge=0)]
    rewardEnd: Annotated[int, Field(gt=0)]


class Pools(Record):
    flexible: Pool
    locked: Pool


class Manifest(Record):
    schemaVersion: Literal[1]
    deploymentVersion: Literal[1]
    network: Literal["anvil", "sepolia"]
    chainId: Literal[31337, 11155111]
    genesisHash: Hash
    sourceCommit: Commit
    buildHash: Hash
    deploymentId: Hash
    deployer: Address
    tokenDecimals: Literal[18]
    setupBlock: BlockNumber
    setupBlockHash: Hash
    contracts: Contracts
    poolConfig: Pools
    receipts: Annotated[
        list[Receipt], Field(min_length=len(STEPS), max_length=len(STEPS))
    ]


class DeploymentError(ValueError):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise DeploymentError(message)


def encoded(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode()


def digest(data: bytes) -> str:
    return Web3.to_hex(Web3.keccak(data))


def save(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("wb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def connect(url: str) -> Web3:
    # Do not inherit proxies or netrc credentials for deployment RPC.
    session = requests.Session()
    session.trust_env = False
    return Web3(
        Web3.HTTPProvider(
            url,
            session=session,
            request_kwargs={"timeout": 15, "allow_redirects": False},
        )
    )


@dataclass(frozen=True)
class Step:
    target: str
    data: bytes


def load_builds(root: Path) -> dict[str, dict[str, Any]]:
    return {
        name: json.loads(
            (root / "contracts" / "out" / f"{name}.sol" / f"{name}.json").read_bytes()
        )
        for name in sorted(set(NAMES.values()))
    }


def abi_path(name: str) -> Path:
    return Path("shared") / "abi" / f"{name}.json"


def export_abis(root: Path, builds: dict[str, dict[str, Any]]) -> None:
    for name, build in builds.items():
        save(root / abi_path(name), encoded(build["abi"]))
    save(
        root / "shared/schemas/deployment-v1.schema.json",
        encoded(Manifest.model_json_schema()),
    )


class Deployment:
    def __init__(self, root: Path, web3: Web3, owner: str) -> None:
        self.root = root
        self.web3 = web3
        self.owner = Web3.to_checksum_address(owner)
        self.chain = web3.eth.chain_id
        require(self.chain in NETWORKS, "unsupported chain ID")
        self.genesis = Web3.to_hex(web3.eth.get_block(0)["hash"])
        self.addresses = {
            key: get_create_address(self.owner, Nonce(nonce))
            for nonce, key in enumerate(NAMES)
        }
        self.builds = load_builds(root)
        self.build_hash = digest(
            encoded(
                {
                    name: {
                        field: build[field]
                        for field in ("abi", "bytecode", "deployedBytecode")
                    }
                    for name, build in self.builds.items()
                }
            )
        )
        self.plan = self.make_plan()

    def contract(self, key: str) -> Any:
        return self.web3.eth.contract(
            address=self.addresses[key], abi=self.builds[NAMES[key]]["abi"]
        )

    def make_plan(self) -> list[Step]:
        token, faucet, registry, flexible, locked = self.addresses.values()
        args: list[tuple[list[str], list[object]]] = [
            ([], []),
            (["address", "address"], [token, self.owner]),
            (["address", "address"], [token, self.owner]),
            (
                ["address", "address", "bool", "address"],
                [token, registry, False, self.owner],
            ),
            (
                ["address", "address", "bool", "address"],
                [token, registry, True, self.owner],
            ),
        ]
        plan = [
            Step(
                ZERO,
                HexBytes(self.builds[name]["bytecode"]["object"])
                + self.web3.codec.encode(types, values),
            )
            for name, (types, values) in zip(NAMES.values(), args, strict=True)
        ]

        def call(key: str, function: str, *values: object) -> Step:
            return Step(
                self.addresses[key],
                HexBytes(self.contract(key).encode_abi(function, args=values)),
            )

        plan.extend(
            [
                call("registry", "authorizePool", flexible),
                call("registry", "authorizePool", locked),
                call("registry", "freeze"),
                call("token", "transfer", faucet, 7_000_000 * UNIT),
            ]
        )
        for key, amounts in BUDGETS.items():
            plan.extend(
                [
                    call("token", "approve", self.addresses[key], sum(amounts)),
                    call(key, "fundBudgets", *amounts),
                ]
            )
        plan.extend(call(key, "activate") for key in BUDGETS)
        return plan

    def transaction(self, nonce: int) -> TxParams:
        step = self.plan[nonce]
        tx: TxParams = {
            "from": self.owner,
            "data": HexBytes(step.data),
            "nonce": Nonce(nonce),
            "value": Wei(0),
        }
        if step.target != ZERO:
            tx["to"] = step.target
        return tx

    def receipt(self, nonce: int, tx_hash: str) -> TxReceipt:
        web3 = self.web3
        tx = web3.eth.get_transaction(HexBytes(tx_hash))
        receipt = web3.eth.get_transaction_receipt(HexBytes(tx_hash))
        step = self.plan[nonce]
        require(
            tx["from"] == self.owner
            and tx["nonce"] == nonce
            and tx["value"] == 0
            and (tx["to"] or ZERO) == step.target
            and tx["input"] == step.data,
            f"unexpected transaction for {STEPS[nonce]}",
        )
        block = web3.eth.get_block(receipt["blockNumber"])
        require(
            receipt["status"] == 1
            and receipt["blockHash"] == block["hash"]
            and receipt["transactionHash"] in block["transactions"],
            f"failed or noncanonical receipt for {STEPS[nonce]}",
        )
        if nonce < len(NAMES):
            require(
                receipt["contractAddress"] == list(self.addresses.values())[nonce],
                f"unexpected address for {STEPS[nonce]}",
            )
        return receipt

    def manifest(self, source: str, hashes: list[str]) -> Manifest:
        require(len(hashes) == len(self.plan), "incomplete setup")
        receipts = [
            self.receipt(nonce, tx_hash) for nonce, tx_hash in enumerate(hashes)
        ]
        order = [
            (receipt["blockNumber"], receipt["transactionIndex"])
            for receipt in receipts
        ]
        require(order == sorted(set(order)), "setup transactions are not ordered")
        setup = receipts[-1]["blockNumber"]
        setup_hash = self.web3.to_hex(receipts[-1]["blockHash"])
        records = {}
        for nonce, (key, name) in enumerate(NAMES.items()):
            block = receipts[nonce]["blockNumber"]
            address = self.addresses[key]
            data = self.transaction(nonce)
            del data["nonce"]
            # Execute the exact build/constructor arguments against pre-creation state.
            # Compare all bytes, including the immutable words patched by the constructor.
            expected = self.web3.eth.call(data, block_identifier=block - 1)
            code = self.web3.eth.get_code(address, block_identifier=block)
            require(
                bool(code)
                and code == expected
                and self.web3.eth.get_code(address) == expected,
                f"runtime bytecode mismatch for {key}",
            )
            path = abi_path(name)
            abi = (self.root / path).read_bytes()
            require(abi == encoded(self.builds[name]["abi"]), f"ABI mismatch for {key}")
            records[key] = ContractRecord(
                address=address.lower(),
                deploymentBlock=block,
                deploymentBlockHash=self.web3.to_hex(receipts[nonce]["blockHash"]),
                abiPath=path.as_posix(),
                abiHash=digest(abi),
                runtimeCodeHash=digest(code),
            )
        pools = self.verify_state(setup, receipts)
        require(
            self.web3.to_hex(self.web3.eth.get_block(setup)["hash"]) == setup_hash,
            "setup block changed",
        )
        return Manifest.model_validate(
            {
                "schemaVersion": 1,
                "deploymentVersion": 1,
                "network": NETWORKS[self.chain],
                "chainId": self.chain,
                "genesisHash": self.genesis,
                "sourceCommit": source,
                "buildHash": self.build_hash,
                "deploymentId": digest(
                    encoded([self.chain, self.genesis, hashes[0], setup_hash, 1])
                ),
                "deployer": self.owner.lower(),
                "tokenDecimals": 18,
                "setupBlock": setup,
                "setupBlockHash": setup_hash,
                "contracts": records,
                "poolConfig": pools,
                "receipts": [
                    Receipt(
                        transactionHash=self.web3.to_hex(r["transactionHash"]),
                        block=r["blockNumber"],
                        blockHash=self.web3.to_hex(r["blockHash"]),
                    )
                    for r in receipts
                ],
            }
        )

    def verify_state(self, setup: int, receipts: list[TxReceipt]) -> dict[str, Pool]:
        def read(
            key: str, function: str, *args: object, block: BlockIdentifier = setup
        ) -> Any:
            return getattr(self.contract(key).functions, function)(*args).call(
                block_identifier=block
            )

        token, faucet, registry, flexible, locked = self.addresses.values()
        require(
            read("token", "totalSupply") == 10_000_000 * UNIT, "incorrect token supply"
        )
        require(read("token", "decimals") == 18, "incorrect token decimals")
        for address, amount in zip(
            (self.owner, faucet, registry, flexible, locked),
            (2_100_000, 7_000_000, 0, 340_000, 560_000),
            strict=True,
        ):
            require(
                read("token", "balanceOf", address) == amount * UNIT,
                "incorrect initial distribution",
            )
        for key in ("faucet", "registry", "flexible", "locked"):
            require(
                read(key, "owner") == self.owner and read(key, "pendingOwner") == ZERO,
                f"incorrect {key} owner",
            )
        require(
            not read("faucet", "paused")
            and read("faucet", "claimable", self.owner) == 1_000 * UNIT,
            "incorrect initial faucet state",
        )
        for block in (setup, "latest"):
            require(read("registry", "frozen", block=block), "registry must be frozen")
            for address in (flexible, locked):
                require(
                    read("registry", "authorizedPools", address, block=block),
                    "pool is not authorized",
                )
        pools = {}
        for key, apr, lock in (("flexible", 500, 0), ("locked", 800, 300)):
            activation = receipts[STEPS.index(f"activate-{key}")]["blockNumber"]
            start = self.web3.eth.get_block(activation)["timestamp"]
            end = start + 365 * 86400
            expected = (
                token,
                registry,
                apr,
                1000,
                10 * UNIT,
                5_000_000 * UNIT,
                lock,
                start,
                end,
                10,
            )
            initial = tuple(read(key, "getPoolConfig"))
            current = tuple(read(key, "getPoolConfig", block="latest"))
            require(
                initial == (*expected, False, True)
                and current[:10] == expected
                and current[11],
                f"incorrect {key} pool configuration",
            )
            staking, referral = BUDGETS[key]
            require(
                tuple(read(key, "getBudgetState")) == (staking, 0, referral, 0, 0)
                and read(key, "totalStaked") == 0
                and read("token", "allowance", self.owner, self.addresses[key]) == 0,
                f"incorrect {key} initial budget or allowance",
            )
            pools[key] = Pool.model_validate(
                dict(
                    aprBps=apr,
                    lockDuration=lock,
                    referralBps=1000,
                    minStake=str(10 * UNIT),
                    capacity=str(5_000_000 * UNIT),
                    maxActivePositions=10,
                    rewardStart=start,
                    rewardEnd=end,
                )
            )
        return pools

    def validate(self, manifest: Manifest) -> Manifest:
        require(
            manifest.chainId == self.chain and manifest.genesisHash == self.genesis,
            "wrong deployment chain",
        )
        require(manifest.buildHash == self.build_hash, "wrong build provenance")
        expected = self.manifest(
            manifest.sourceCommit, [r.transactionHash for r in manifest.receipts]
        )
        require(expected == manifest, "manifest does not match the verified deployment")
        return expected


def deploy_local(
    deployment: Deployment, journal: Path, source: str, limit: int
) -> list[str]:
    # A single writer owns the journal and consumes the fixture's dedicated account.
    import fcntl

    web3 = deployment.web3
    journal.parent.mkdir(parents=True, exist_ok=True)
    identity = dict(
        chain=deployment.chain,
        genesis=deployment.genesis,
        owner=deployment.owner,
        build=deployment.build_hash,
        source=source,
    )
    with journal.with_suffix(".lock").open("ab") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if journal.exists():
            stored = json.loads(journal.read_bytes())
            require(stored["identity"] == identity, "journal identity mismatch")
            recorded = [Receipt.model_validate(item) for item in stored["receipts"]]
        else:
            require(
                web3.eth.get_transaction_count(deployment.owner) == 0,
                "journal missing for used signer",
            )
            recorded = []
            save(journal, encoded(dict(identity=identity, receipts=[])))
        count = web3.eth.get_transaction_count(deployment.owner)
        require(
            len(recorded) <= count <= len(deployment.plan), "unexpected signer nonce"
        )
        require(
            web3.eth.get_transaction_count(deployment.owner, "pending") == count,
            "pending transaction; wait for mining before resuming",
        )
        for nonce, entry in enumerate(recorded):
            receipt = deployment.receipt(nonce, entry.transactionHash)
            require(
                entry.block == receipt["blockNumber"]
                and entry.blockHash == Web3.to_hex(receipt["blockHash"]),
                "journal receipt changed",
            )

        def append(nonce: int, transaction_hash: str) -> None:
            receipt = deployment.receipt(nonce, transaction_hash)
            recorded.append(
                Receipt(
                    transactionHash=transaction_hash,
                    block=receipt["blockNumber"],
                    blockHash=Web3.to_hex(receipt["blockHash"]),
                )
            )
            save(
                journal,
                encoded(
                    dict(identity=identity, receipts=[r.model_dump() for r in recorded])
                ),
            )

        if len(recorded) < count:
            # Recover a mined transaction even if the process stopped before storing its hash.
            start = recorded[-1].block if recorded else 1
            for height in range(start, web3.eth.block_number + 1):
                for item in web3.eth.get_block(height, full_transactions=True)[
                    "transactions"
                ]:
                    tx = cast("dict[str, Any]", item)
                    if tx["from"] == deployment.owner and tx["nonce"] >= len(recorded):
                        require(tx["nonce"] == len(recorded), "noncontiguous recovery")
                        append(tx["nonce"], Web3.to_hex(tx["hash"]))
            require(len(recorded) == count, "could not recover mined transactions")
        for nonce in range(count, min(limit, len(deployment.plan))):
            tx_hash = web3.eth.send_transaction(deployment.transaction(nonce))
            web3.eth.wait_for_transaction_receipt(tx_hash, timeout=30)
            append(nonce, Web3.to_hex(tx_hash))
        return [entry.transactionHash for entry in recorded]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("simulate", "deploy", "export", "validate"))
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--journal", type=Path)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--source-commit")
    parser.add_argument(
        "--limit", type=int, choices=range(1, len(STEPS) + 1), default=len(STEPS)
    )
    args = parser.parse_args()
    root = args.root.resolve()
    url = os.environ.get("FIN_DEPLOYMENT_RPC", "http://127.0.0.1:8545")
    try:
        if args.action == "export":
            export_abis(root, load_builds(root))
            return
        web3 = connect(url)
        if args.action == "validate":
            path = args.manifest or root / "shared/deployments/anvil.json"
            manifest = Manifest.model_validate_json(path.read_bytes())
            checked = Deployment(root, web3, manifest.deployer).validate(manifest)
            print(
                f"Validated {checked.deploymentId} at setup block {checked.setupBlock}"
            )
            return

        import re

        require(
            bool(re.fullmatch(r"http://127\.0\.0\.1:[0-9]{1,5}", url)),
            "deployment requires literal loopback RPC",
        )
        require(
            web3.eth.chain_id == 31337
            and web3.client_version.lower().startswith("anvil/"),
            "deployment requires local Anvil on chain 31337",
        )
        deployment = Deployment(root, web3, web3.eth.accounts[0])
        if args.action == "simulate":
            require(
                web3.eth.get_transaction_count(deployment.owner) == 0,
                "simulation requires a fresh signer",
            )
            plan = web3.codec.encode(
                ["address", "(address,bytes)[]"],
                [
                    deployment.owner,
                    [(step.target, step.data) for step in deployment.plan],
                ],
            )
            subprocess.run(
                [
                    "forge",
                    "script",
                    "script/SimulateDeployment.s.sol",
                    "--fork-url",
                    url,
                    "--non-interactive",
                ],
                cwd=root / "contracts",
                env={**os.environ, "FIN_SIMULATION_PLAN": Web3.to_hex(plan)},
                check=True,
            )
            return
        source = (
            args.source_commit
            or subprocess.check_output(
                ["git", "rev-parse", "HEAD"],
                cwd=root,
                text=True,
            ).strip()
        )
        require(
            bool(re.fullmatch(r"[a-f0-9]{40}", source)),
            "source commit must be a full Git SHA",
        )
        journal = args.journal or root / "backend/data/fin-anvil/receipts.json"
        hashes = deploy_local(deployment, journal, source, args.limit)
        if len(hashes) != len(STEPS):
            print(f"Setup paused after {len(hashes)}/{len(STEPS)} transactions")
            return
        export_abis(root, deployment.builds)
        manifest = deployment.manifest(source, hashes)
        save(root / "shared/deployments/anvil.json", encoded(manifest.model_dump()))
        print(f"Deployed {manifest.deploymentId} at setup block {manifest.setupBlock}")
    except DeploymentError as exc:
        parser.exit(1, f"FIN deployment: {exc}\n")
    except Exception as exc:
        parser.exit(1, f"FIN deployment failed ({type(exc).__name__})\n")


if __name__ == "__main__":
    main()
