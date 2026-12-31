# FIN local deployment and validation

Use the pinned Task 00 WSL toolchain and bootstrap from [status](status.md). From
the repository root, run the deployment acceptance check:

```bash
bash scripts/fin/anvil.sh bash scripts/fin/deployment-check.sh
```

The fixture starts fresh Anvil on loopback port 18545 (override with
`FIN_ANVIL_PORT`), runs its child command, then stops Anvil even on failure.
It uses one randomly generated, unlocked account; neither the scripts nor Python
read or save its private key or mnemonic. No external signer, funded wallet,
.env file, fork RPC, or public broadcast is used. Addresses are nonce-derived
and repeatable for the same deployer and initial nonce, not identical across
random fixture accounts.

For manual inspection, run `bash scripts/fin/anvil.sh bash`, then inside the
fixture shell:

```bash
bash scripts/fin/deploy.sh simulate
bash scripts/fin/deploy.sh deploy
bash scripts/fin/deploy.sh validate
```

Simulation runs the exact calldata and creation plan in Forge without
`--broadcast`. Deployment uses only Anvil 31337 at a literal loopback URL.
The default journal is ignored under `backend/data/fin-anvil/`; choose a fresh
absolute `--journal` path for a new fixture. If the CLI is interrupted, keep the
**same** Anvil process, deployer and journal, then rerun `deploy`. Configuration,
compiled plan and canonical receipt history must match; any mined but
unrecorded transaction is recovered by sender/nonce and exact calldata before
the next transaction is sent. Pending, failed or replaced transactions and
changed chain history fail closed. `--limit` is an inclusive transaction count
for interruption tests, not a way to publish partial deployments.
`--source-commit` supplies the original Git HEAD when verifying a copied tree
without Git metadata; it is not proof that the worktree was clean.

The [manifest schema](../../shared/schemas/deployment-v1.schema.json) is generated
from the strict Pydantic model. Run `bash scripts/fin/deploy.sh export` to
regenerate the compiled ABIs and schema without an RPC or manifest change.
JSON hashes use Keccak-256, lowercase hex with
`0x`. ABI hash input is the exact ABI file bytes: sorted object keys, original
array order, ASCII escapes, compact separators and one trailing LF. Build hash
uses the same encoding of the map from Solidity names to Foundry ABI, bytecode
and deployedBytecode objects. Runtime hashes cover raw deployed code including
immutables, checked byte-for-byte against a historical creation call using the
approved build and the exact constructor arguments. Deployment ID hashes the
same canonical JSON encoding of `[chainId, genesisHash, firstTxHash,
setupBlockHash, deploymentVersion]`. Raw token quantities in pool configuration
are decimal strings. Other block and transaction hashes are node-provided
canonical hashes. Receipts are an ordered array indexed by the CLI's setup plan.

Startup consumers can load `Manifest` and call `Deployment.validate()` from
`fin_backend.deployment` before ingestion. It needs a trusted compiled build and
an RPC with historical state at the deployment blocks and their parents.
Validation binds chain/genesis, exact creation and setup transactions, addresses,
ABI bytes, runtime, frozen registry and fixed pool parameters. Initial funding,
roles and paused flags are checked at the setup block, so later legitimate
activity does not invalidate the initial split. CLI validation accepts Anvil or
Sepolia and does not send transactions. No Sepolia manifest is supplied; this
increment does not broadcast there. A saved Anvil manifest is historical
evidence, not live configuration once its fixture stops.
