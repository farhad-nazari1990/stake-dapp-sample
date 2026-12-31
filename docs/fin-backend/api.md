# FIN read API

Use the [persistence setup](persistence.md) to migrate, register and synchronize
a validated deployment. From the backend directory start the API on loopback:

```bash
uv run --locked uvicorn fin_backend.api:create_app --factory --host 127.0.0.1
```

The API never starts the worker or writes to SQLite. It opens one WAL read
transaction per request using the configured manifest and database. Start the
worker separately. `/health/live` checks the process; `/health/ready` requires
a verified, fresh checkpoint. `/api/v1/system/status` and
`/api/v1/system/sync` report the worker's last observation, not the live head.

Under `/api/v1`, read protocol overview, pool list/detail, and each wallet's
portfolio, positions, rewards, activity and referrals. See the
[generated contract](../../shared/schemas/openapi.json) for exact names, types,
and response envelopes. Raw amounts and position IDs are decimal strings.
Timestamps are UTC, and APR is in integer basis points. Overview block
coverage is the contiguous indexed range, not a yield or price metric.

- Projections are read at one verified checkpoint. Earned amounts reuse the
  projector's preview at that block's timestamp. Closed positions are included.
- Portfolio balance uses pinned on-chain `balanceOf` at that same block hash.
  Cached balances can be returned stale only on transient RPC failure and
  only for the same deployment, hash and wallet. If there is no such value the
  request returns 503. An orphaned or unverified snapshot is not served.
- Activity and positions default to 20 results and accept 1–100. Cursors bind
  the endpoint, filters, limit, deployment and block hash. Restart pagination
  on 400 after the indexed snapshot changes. Set a shared random
  `FIN_CURSOR_SECRET` (32 bytes minimum) to keep cursors valid across API
  processes or restarts when the snapshot is unchanged.
- CORS defaults to no origins. Set `FIN_CORS_ORIGINS` to explicit comma-separated
  frontend origins. Credentials and write methods are not allowed. The
  per-process peer rate limit defaults to 120 requests per minute
  (`FIN_API_REQUESTS_PER_MINUTE`). Configure trusted proxy handling at the
  HTTP server; the app does not read arbitrary forwarding headers.
- Errors carry a request ID, a stable code, and a retryable flag. API responses
  are marked no-store; stale snapshot handling happens inside the process.

Regenerate OpenAPI from backend with
`uv run --locked -m fin_backend.api`. Run the full local endpoint fixture
from the repository root with
`bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh api`.
History, analytics, points, admin aggregates and CSV are deferred to Task 11.
