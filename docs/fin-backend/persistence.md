# FIN persistence and gateway

Use the pinned WSL environment and contract build from the
[deployment runbook](deployment.md). The saved Anvil manifest is evidence
from a stopped fixture, not a live RPC endpoint.

From the repository root, run the isolated acceptance fixture:

```bash
bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh
```

This builds contracts, deploys fresh local instances, migrates a temporary
SQLite database, registers the validated deployment and checks it after
reopening the database. It then runs the gateway tests, including a local stake
and its removal from the fixture chain. Neither the repository's deployment
manifest nor any user database is overwritten.

For an already-running, verified deployment, use the commands below from
the backend directory. Export the matching RPC, manifest and database paths
listed in the [example environment](../../backend/.env.example). Relative
paths resolve against the repository root (`FIN_ROOT` can override it).
The application does not load .env implicitly.

```bash
uv run --locked -m fin_backend migrate
uv run --locked -m fin_backend register
uv run --locked -m fin_backend verify
```

- **Storage:** Use a local permanent disk in production. Alembic revision
  0001 creates the schema in one transaction. Migrations and the worker
  take the same nonblocking per-database OS file lock; keep the lock file
  in place. A worker holds the lock for its entire lifetime. WAL and
  foreign keys are enforced, and the busy timeout is bounded. Read-side
  callers use SQLite mode=ro plus query_only and an explicit transaction
  for a coherent snapshot. Connections refuse a missing/currently
  unmigrated schema. Back up SQLite using its backup API, not by copying
  only the live database file.
- **Namespaces and values:** The chain ID and deployment ID scope all
  tables and repository writes. Composite foreign keys protect references
  to deployment contracts and canonical block headers. Positions and raw
  amounts persist as canonical decimal TEXT and are returned as Python
  ints, including uint256 max. Use Python for numeric operations and
  numeric comparisons; do not order or aggregate these columns as SQL
  numbers or strings. UTC timestamps are integer seconds.
- **Gateway:** The production adapter uses the Task 06 validator before
  it exposes reads or permits startup registration. The validator needs
  the trusted compiled artifacts and historical RPC state; the deployed
  chain is the source of truth. Retry only transient reads, with a bounded
  attempt count, request timeout, exponential jitter and capped 429
  backoff. Provider log-range limits surface separately for callers.
  Hash-pinned contract calls require EIP-1898 canonical-block support;
  there is no fallback to latest or to a different chain. Operational
  logs include reason codes, not raw URLs, provider payloads or secrets.
- **Boundaries:** The gateway and pinned-reader protocols are injectable in
  tests. Repositories operate within caller transactions and never commit
  internally. This increment does not start an ingestion loop, project
  balances, implement HTTP routes or claim API readiness.
