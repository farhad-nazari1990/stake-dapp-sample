# FIN backend status

## Task 13 — targeted performance follow-up

Retained the original Task 13 measurements below (including 674.12 and
510.57 ms misses; other percentiles were not collected then). Repeated the
same warm overview workload in three independent client invocations per build.
Ubuntu 24.04 WSL2, i7-1255U, 2 logical CPUs, 1,904 MiB RAM, Docker 29.1.3,
Compose 2.40.3. Only the API, polling indexer and Anvil were running in Docker.
The same local named volume and canonical block 16 (hash below) were used
before and after; rebuilt only the API using Compose `up -d --no-deps --build api`.
No timing instrumentation ran during load. No host scheduling controls were
imposed; baseline variability is real but its environmental cause is unproven.

From the WSL verification copy, ran the following loop for each build, with
`p=fin-smoke-9wi5suc4o0`. The [driver](../../scripts/fin/load.py) adds reporting
only: nearest-rank percentiles on all samples and requests per 60-second window.
Same readiness and overview warmups, 20 threads, 200 ms minimum reader cycle,
5 s timeout, stale check and smoke-only quota. Memory in MiB sampled immediately
after each run, not peak. DB endpoint only; no live RPC or response cache.

```bash
for i in 1 2 3; do
  uv run --directory backend --offline --locked ../scripts/fin/load.py 18682
  docker stats --no-stream "$p-api-1" "$p-indexer-1"
done
```

| Run | Requests | Errors (%) | req/s | p50 ms | p95 ms | p99 ms | API MiB | Indexer MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Before 1 | 3146 | 0 (0%) | 52.43 | 340.46 | 702.85 | 913.75 | 109.6 | 65.86 |
| Before 2 | 4883 | 0 (0%) | 81.38 | 215.38 | 373.06 | 472.19 | 110.6 | 65.87 |
| Before 3 | 4847 | 0 (0%) | 80.78 | 223.56 | 368.42 | 430.23 | 111.6 | 65.88 |
| After 1 | 5976 | 0 (0%) | 99.60 | 14.78 | 136.16 | 239.08 | 110.6 | 65.90 |
| After 2 | 5992 | 0 (0%) | 99.87 | 40.85 | 128.45 | 210.41 | 112.4 | 65.91 |
| After 3 | 5990 | 0 (0%) | 99.83 | 25.91 | 114.66 | 208.40 | 113.9 | 65.91 |
| Fresh Compose smoke | 5986 | 0 (0%) | 99.77 | 24.41 | 111.03 | 188.16 | 110.9 | 66.83 |

Separate in-container cProfile probes (one warmup, 100 synchronous snapshot
dependencies, overview handlers and JSON dumps, excluding HTTP transport)
took 838 → 345 ms. SQL compiler initializations fell from 600 to 100
(253 → 19 ms cumulative); revision checking fell from 234 to 76 ms.
SQLite cursor execution was 28 → 21 ms and JSON dumping 2 → 2 ms.
These are overlapping profile categories, not additive end-to-end timings.
Per-request engine disposal discarded compiled SQL and Alembic repeatedly
loaded the packaged migration graph. [Database](../../backend/src/fin_backend/database.py)
and [API](../../backend/src/fin_backend/api.py) now reuse compiler state and
packaged heads per app. NullPool opens a fresh read-only handle each time;
the same transaction still checks live revision, identity, health and snapshot.
[Regression tests](../../backend/tests/test_persistence.py) verify visibility
across WAL snapshots and rejection of a changed revision on the reused reader.

**Task 13 local gate passed**, superseding the historical miss below. Ran
`bash scripts/fin/ci.sh 866ed5e1b7e98ae8eeb04527d554d38c101447fd` then
`bash scripts/fin/compose-smoke.sh 866ed5e1b7e98ae8eeb04527d554d38c101447fd`
in the same locked verification copy with the updated sources.

| Criterion | Result |
| --- | --- |
| 20 readers, 60 seconds, DB p95 <500 ms | Pass in all four corrected trials; worst 136.16 ms |
| Errors <1% | Pass, zero throughout |
| API + indexer memory ≤512 MiB | Pass, largest combined sample 179.81 MiB |
| Cached p95 / live RPC | Not applicable to this DB workload |
| Build, format, Ruff, strict mypy, ABI/OpenAPI | Passed |
| Contracts, financial invariants, gas | 38 passed, 16,384 invariant calls without revert, snapshot matched |
| Contract coverage | 96.07% lines / 87.90% branches, pass |
| Python, pinned accounting and replay | 52 passed, seven opt-in skips covered separately; 22 fixture tests and two fresh E2Es passed |
| Compose | Fresh build, migration, ingestion, ownership, single writer, shutdown, persistence, RPC recovery, restore and load passed |
| Hosted CI / release-only checks | Hosted workflow not run; backend line coverage and Slither not remeasured. No public release assessment. |

No remaining Task 13 blocker on this host. Stop pending separate assignment.

## Task 13 — Packaging and CI

[Compose](../../infrastructure/compose.yaml) runs a one-shot migration and
registration job, a single indexer, a read-only API and an optional loopback
Anvil. The [image](../../infrastructure/Dockerfile) uses digest-pinned bases,
locked dependencies and UID/GID 10001; the runtime manifest, ABIs and build
artifacts are mounted read-only. The indexer now handles SIGTERM/SIGINT by
finishing its current polling cycle and releasing the writer lock.
See the [operations guide](operations.md) and [environment template](../../infrastructure/.env.example)
for safe startup, inspection, shutdown, restart and online backup/restore.

### Local regression and CI

- Read Task 06–12 deployment, persistence, gateway, indexer and verification
  artifacts. Before editing, reran the Task 12 launcher on fresh Anvil: passed
  (40.08 s), in addition to the two accepted runs below.
- On Ubuntu 24.04 WSL, in the disposable Task 12 source archive with Task 13
  changes copied in, ran `bash scripts/fin/ci.sh 866ed5e1b7e98ae8eeb04527d554d38c101447fd`.
  Forge build/format and 38 tests passed; seeded accounting invariant ran
  16,384 calls with no reverts; gas snapshot passed. Contract coverage was
  96.07% lines and 87.90% branches. Python: 51 passed, 7 opt-in skips covered
  by the separate Anvil executions (gateway 7, ingestion 8, projection 2,
  API 3, analytics 2, and the two full E2E runs at 44.14 and 48.90 s).
  Ruff, strict mypy (36 files), published ABI and OpenAPI drift checks passed.
  Also ran `uv build --offline` in backend: sdist and wheel passed.
- The scoped [GitHub Actions workflow](../../.github/workflows/fin-backend.yml)
  runs locked bootstrap, the above regressions and the Compose smoke/load
  suite. Verified commands locally only; no hosted run was triggered or observed.

### Infrastructure acceptance

Ran `docker compose -f infrastructure/compose.yaml --profile local config --quiet`,
`docker compose -f infrastructure/compose.yaml build`, and the full
[smoke script](../../scripts/fin/compose-smoke.sh) in WSL using Docker 29.1.3
and Compose 2.40.3. The final smoke used `FIN_API_PORT=18682 FIN_ANVIL_PORT=18687`
and the same source SHA as above. It created a fresh Compose project with
isolated database and chain volumes. The Windows CLI could validate the
configuration but had no daemon, so runtime verification used WSL Engine.

| Criterion | Evidence |
| --- | --- |
| Compose, images, secrets and ownership | Config and digest-pinned builds passed. The API and indexer ran as UID 10001, DB owned by that UID, API write refused by its mount. Image excludes the local environment, manifests, tests and checkout metadata; Anvil startup logs disabled. |
| Initialization, startup order, readiness and ingestion | Fresh migration and registration completed before API/indexer startup. Fresh deployment reached setup block 15; a real faucet transaction was indexed at block 16 and returned by the activity API. |
| Single writer and graceful shutdown | Second writer rejected with the SQLite lock diagnostic. Indexer exited zero; Uvicorn reported complete lifespan shutdown. |
| Persistence and RPC recovery | API and indexer restarted against the same volume and returned the same indexed response. Stopping Anvil yielded readiness 503 and stale overview; restarting it restored the same canonical snapshot. |
| Backup/restore | Online backup restored to a new DB at the verified height. Restore rejected an existing destination. |

Found and corrected two packaging/verification issues in the smoke runs:
Uvicorn re-raises SIGTERM after graceful shutdown, so the check now accepts
143 only with the shutdown-complete log; the initial Anvil state mount was
root-owned, so dumps silently failed under the image's UID 1000. The named
volume now seeds from the Foundry-owned home, retains historical state, and
the smoke test requires a non-empty dump before testing RPC restart.
With ownership fixed but historical snapshots disabled, Anvil retained the
head but rejected pinned historical reads. Enabling
`--preserve-historical-states` resolved it. The full functional smoke then
passed at block 16, hash
`0x390177fb68c3dc00671b7a2264772f889f3f17bdc60872e58947687d7abe4e15`.
Failed-run logs/volumes were retained for diagnosis. No contract, financial
logic or API schema changes.

### Load target and remaining gate

Warm Ubuntu 24.04.4 WSL2 on Intel i7-1255U, 2 visible logical CPUs and
1,904 MiB RAM. Both trials used 20 concurrent readers for 60 s against the
DB-backed protocol overview; neither includes live RPC latency.

| Criterion | Smoke | Isolated warm retry |
| --- | ---: | ---: |
| Readers / duration | 20 / 60 s | 20 / 60 s |
| Requests / errors (target <1%) | 3,002 / 0 — pass | 3,796 / 0 — pass |
| DB p95 (target <500 ms) | 674.12 ms — **miss** | 510.57 ms — **miss** |
| Combined API/indexer RAM (target 512 MiB) | Not sampled after failed load assertion | 178.8 MiB after load — pass (sample, not peak) |

Retried on the same recovered stack with
`uv run --directory backend --offline --locked ../scripts/fin/load.py 18682`;
then sampled with `docker stats --no-stream`. The smoke driver returned 1
on latency and retained its isolated project and logs
(`/tmp/fin-compose-smoke-history.log`, `/tmp/fin-warm-load.log` in WSL).
Task 13 implementation and functional acceptance are complete; the DB
latency target remains unmet on this host. No threshold was relaxed.
Next safe action: investigate DB-backed latency or remeasure on the intended
runner; no Task 14 started.

Task 13 does not invoke the full release gate. For Blueprint §8, contract
coverage thresholds, financial regression, drift, E2E/recovery and functional
Compose smoke were verified as above. Backend line coverage and Slither/security
triage were not rerun; no release or audit claim. The separate cached-response
latency target is not applicable to the DB-backed endpoint measured here.

## Task 12 — acceptance rerun, 2026-12-31

Reused the existing launcher and extended [test_e2e.py](../../backend/tests/test_e2e.py).
At each audit both wallets' paid and unpaid amounts by pool now match pinned
budgets, positions and referral credits, including portfolio and overview totals.
The reference accrual and referral oracles independently check carry through
partial exit and expiry. Duplicate referral payout and non-owner withdrawal
reverted without logs. Other edits: this record and [frontend status](../frontend-status.md).

Used a disposable WSL archive of HEAD (including backend-plan/vectors.json),
with the updated test copied in after prerequisites. Ran the reproduction
commands below with `sha=866ed5e1b7e98ae8eeb04527d554d38c101447fd`, using
`bash scripts/fin/dev.sh bootstrap`, then `uv sync --offline --locked` in backend
and `forge build` in contracts. Pinned versions as below. No new dependencies.

- Prerequisites passed: gateway 7, ingestion 8, projection 2, API 3, analytics 2;
  deployment recovery/idempotence and chain, address and ABI rejection passed.
  Includes atomic rollback, duplicate prevention, namespace isolation, deep
  recovery, pagination, errors, daily analytics, points, performance and CSV.
- Dev check passed: 38 Forge, 51 Python with seven opt-in skips covered separately.
  Seeded financial suite, 256 × 64 invariant (zero reverts), gas snapshot,
  Forge format/build and coverage (96.07% lines, 87.90% branches) passed.
  Ruff lint/format and strict mypy passed on 34 files; offline sdist/wheel,
  OpenAPI drift test and served schema equality passed.
- Initial faucet receipt timed out after 10 s; WSL evidence retained at
  `/tmp/fin-e2e-14obznux`. Cause undetermined. No changed timeout or retries
  inside the test. Two subsequent fresh runs passed all seven audits each,
  including branch replacement, RPC outage/stale readiness, restart and rebuild.

| Run | Block 39 hash at sync, recovery and replay | pytest |
| --- | --- | ---: |
| 1 | `0x15b350c5be98405b0522b6d051f6a7cc489b5ddc8b0e053ee25ee07f320c56cc` | 54.75 s |
| 2 | `0x889f539b758f36ce41568dea62cb8495c0d234efbc8e5f82f099d5f2dcc347ca` | 48.41 s |

Both: 52 logs, 20 FIN principal, raw staking/referral paid
800190728056823946 / 9405124302384. Task 12 accepted; no confirmed production
defect or blocker. Exhaustion is unreachable under the funded bounds below.
Slither and release-only gates were not rerun. Stop pending separate assignment.

## Task 12 — Cross-stack acceptance (original run)

Added the [isolated launcher](../../scripts/fin/e2e.py) and
[process-level integration test](../../backend/tests/test_e2e.py).
Documentation only in [frontend status](../frontend-status.md). No new dependencies,
production changes, contract/interface changes or public transactions.

### Reproduction and evidence

Linux/WSL, existing Task 00 bootstrap (Python 3.12, uv 0.9.18, Foundry 1.11.0,
solc 0.8.30). Run from the root with Foundry and uv on PATH. The verification
copy had no Git metadata, so the deployment commands used the actual checkout
HEAD as an explicit argument. Source, test and script directories were compared
with the checkout, as was the published OpenAPI file.

```bash
set -e
sha=6ace0bc664a1db474b0e6a55ae5a9eae8973d727 # in a checkout use git rev-parse HEAD
bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh analytics "$sha"
bash scripts/fin/dev.sh check
for mode in test check-gas coverage; do bash scripts/fin/financial.sh "$mode"; done
# Deployment check writes shared artifacts: use a disposable copy.
FIN_ANVIL_PORT=18612 bash scripts/fin/anvil.sh bash scripts/fin/deployment-check.sh "$sha"
cd backend
uv run --locked ruff check . ../scripts/fin/e2e.py
uv run --locked ruff format --check . ../scripts/fin/e2e.py
uv run --locked mypy src tests alembic ../scripts/fin/e2e.py
uv run --locked pytest -q tests/test_api.py -k schema
uv build --offline
for run in 1 2; do uv run --locked ../scripts/fin/e2e.py "$sha"; done
```

- Before implementation, Task 11 prerequisite passed on fresh Anvil:
  gateway 7, ingestion 8, projection 2, API 3, analytics 2. This includes
  injected mid-batch rollback, duplicate replay, namespace isolation, shallow
  and 66-block recovery, migration replay, stale state, pagination and CSV.
  Deployment regression separately passed interrupted setup, rerun without
  additional transactions and wrong chain/address/ABI rejection. An initial
  scratch backend symlink resolved relative artifact paths outside the copy;
  reran with a physical backend copy.
- Dev check: 38 Forge passed; 51 pytest passed, seven opt-in skips covered
  by the separate Anvil commands. Lock, build, formatting, Ruff, strict mypy
  (34 files including migrations and launcher), generated schema drift and
  served OpenAPI equality passed. Isolated offline sdist/wheel build passed
  after a no-isolation attempt lacked setuptools. Dependency deprecations only.
- Seed 0x0505 financial tests and gas comparison passed; accounting invariant
  256 runs / 16,384 calls / zero reverts. Forge coverage 96.07% lines,
  87.90% branches. `bash scripts/fin/financial.sh slither` exited 255 with
  91 results (30 contracts, 100 detectors), matching the Task 05 count; see
  existing triage below. Not a clean scan or an audit.
- Each invocation owns a new loopback Anvil, temporary artifact root, journal,
  database and Uvicorn socket. Worker CLI starts anew for each sync and rebuild.
  Successful temporary trees are removed; failures retain run.log, timeline.jsonl,
  receipts, manifest, ABIs and DB. Receipt timestamps/statuses are also printed.
  An initial fast run exceeded 120 requests/minute (429 on sixth audit);
  fixed the timing-dependent harness by setting only its quota to 300. Failure
  retained in WSL at `/tmp/fin-e2e-n84gwfnt`. API limits unchanged and tested.

### Final clean runs — both passed

| Run | First claim UTC seconds | Block 37 canonical hash (incremental, restart and rebuild) | pytest |
| --- | ---: | --- | --- |
| 1 | 1798718056 | `0x85eea5ebb9401269c2b9843a3a0162a36bdb6fb79290bc7225010c533162986b` | 45.81 s |
| 2 | 1798718105 | `0x81f9e92d31c49b98e2ac46574da90fe88325c84573e0dc3d282e6b236b5c2aa9` | 45.31 s |

Fresh random deployers; hashes compared within each run, not between networks.
Verified setup at block 15. Two non-admin wallets claimed, approved and staked;
checked cooldown including exact day, minimum minus one raw unit, dust, locked
claim and exit one second early, then full exit at unlock. Replaced block 29
at the same timestamp with a partial withdrawal: 38 logs became 37, 10 FIN
remained locked-pool principal, old cursor returned 400. Flexible closure
retained whole unpaid rewards until explicit claim; duplicate claim reverted.
Both referral payouts, end-exclusive deposit rejection and post-end claim ran.

Seven audits per run checked pinned contract state, all positions and credits,
ordered RPC log identities vs SQLite, checkpoint, integrity and foreign keys,
HTTP hash/height, balances, budgets, TVL and pool history. Independent integer
checks covered points and payouts; CSV matched JSON. Real refused loopback RPC
with bounded retry caused failed sync, readiness 503 and flagged stale analytics.
Recovery and full replay matched incremental rows and selected HTTP data.
Both finished with 52 logs, principal 20000000000000000000, staking paid
800190728056823946 and referral paid 9405124302384 (raw).

No confirmed production defect, specification change or outstanding Task 12
gate. Budget exhaustion is unreachable under approved caps: maximum staking
250k/400k and referral 25k/40k FIN are below funded amounts; no forced storage
mutation. Backend coverage percentage, load and Compose release gates were not
measured here. Stop; Task 13 only on separate assignment.

## Task 11 — Analytics and business reporting

Added [analytics queries and response models](../../backend/src/fin_backend/analytics.py),
[daily closes and points projection](../../backend/src/fin_backend/analytics_projection.py),
[migration 0003](../../backend/alembic/versions/0003_analytics.py),
[API routes](../../backend/src/fin_backend/api.py) and
[analytics tests](../../backend/tests/test_analytics.py). Regenerated
[OpenAPI](../../shared/schemas/openapi.json) and captured
[sample responses from the local Anvil fixture](../../shared/fixtures/analytics-anvil-sample.json).
The sample is an illustration from a disposable chain, not live market data.
No dependencies added.

- Pool history and protocol TVL report UTC daily closes of staked principal,
  gross deposits, gross withdrawals, signed net flow, active and cumulative
  unique wallets. Protocol users are deduplicated across pools. Start at the
  first observed snapshot, not before deployment. A verified day without
  changes carries forward the last close with zero flows and an explicit flag.
  The first observed and latest indexed days are marked partial. Supports
  7D/30D/90D/ALL, default 30D, with at most 366 days per snapshot-bound page.
- Performance is a simple-interest model, not market performance. Both
  series start at 100 at the later activation, stop at their respective
  expiries and show zero effective APR at expiry. Values are fixed to eight
  decimal places using integer arithmetic. No price assumptions.
- Points v1 integrates open principal through withdrawal, verified reference
  time or pool expiry, whichever comes first. Sum raw principal-seconds
  across positions and pools before one integer division. First stake adds
  100 and a valid first referral adds 50 to the referrer. No new financial
  events, rewards or entitlements. Admin returns public operational and pool
  aggregates. CSV streams the same bounded activity page and filters as
  JSON, with formula-sensitive cells neutralized and pagination in
  `X-Next-Cursor`.
- Migration 0003 invalidates verification markers but leaves raw events
  intact. Run `uv run --locked -m fin_backend migrate` and then
  `uv run --locked -m fin_backend sync` from backend to replay and verify.
  Daily and points writes share the ingestion transaction and are cleared
  and rebuilt within the affected namespace on replay. The API returns
  503 until the rebuilt checkpoint is verified.

### Verification

- Before implementation, compared Task 09–10 code and OpenAPI with the
  pinned WSL copy. On fresh Anvil the API fixture passed seven gateway,
  eight ingestion, two projection and three API tests.
- `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh analytics`
  passed all of those suites plus two analytics tests. The Git-free WSL copy
  supplied the original HEAD as an additional argument. Fresh chain 31337,
  setup block 15 hash `0x9b8a12acc033642547519818fd6395c2f86b97cfc53251b14c2807ac7fff5ff2`.
  Actual balances of 600 flexible and 400 locked returned 620 bps, zero
  principal returned null, and expiry returned zero APR. Daily TVL matched
  pinned contract totals. Verified distinct wallets, partial and eventless
  days, no predeployment rows, range/cursor boundaries, point-split
  invariance and expiry, CSV safety and JSON parity.
- A real replacement withdrawal changed the daily net flow from −100 to
  −200 FIN. Full replay and migration from schema 0002 produced the same
  analytics as incremental processing. Reconciliation ran against all
  fixture positions. To regenerate example responses from a new deployment,
  set `FIN_ANALYTICS_SAMPLES` to an absolute output path when running the
  analytics fixture.
- `bash scripts/fin/dev.sh check`: Forge format/build and 38 tests, uv lock,
  Ruff lint/format, mypy and 51 Python tests passed. Six Anvil-only tests
  skipped there passed in the fixture. Strict
  `uv run --locked mypy src tests alembic` passed on 32 files. Shell syntax
  and generated OpenAPI drift checks passed.

No unverified local Task 11 acceptance criteria or blockers. Existing
Starlette/Web3.py warnings remain. No live public RPC verification, public
broadcast, commit, contract change or frontend code change. Task 12 not started.

## Task 10 — Portfolio and protocol HTTP API

Added the [FastAPI application](../../backend/src/fin_backend/api.py),
[typed contract](../../backend/src/fin_backend/api_models.py),
[snapshot and pinned read service](../../backend/src/fin_backend/api_reads.py),
[endpoint tests](../../backend/tests/test_api.py), [generated OpenAPI](../../shared/schemas/openapi.json)
and [runbook](api.md). Updated API settings, shared worker health reads and
the isolated fixture. Pinned Uvicorn for serving and HTTPX for API tests.

Coverage: liveness/readiness; system status/sync; protocol overview; pool
list/detail; wallet portfolio, positions, rewards, activity and referrals.
All are read-only. Each request uses a deployment-scoped SQLite read snapshot.
Financial previews reuse the projector; wallet availability is pinned
balanceOf, not an event-derived number. Raw amounts and IDs are decimal
strings. Exact-origin CORS is deny-by-default; bounded per-peer request
limits, request IDs and structured errors do not expose provider payloads.
Pagination binds endpoint, filters, limit and block hash: a changed snapshot
requires restarting the listing. Stale verified data is flagged; unknown or
orphaned data and uncached pinned RPC failures return 503.

### Verification

- **Data Pipeline Verification Gate passed before implementation.** Compared
  Task 07–09 sources and the projection test to the WSL copy. Ran
  `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh projection`
  on fresh Anvil: seven gateway, eight ingestion and two projection tests
  passed, including duplicate/resume and short/deep reorg/replay.
- `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh api` passed:
  the pipeline checks and three API tests passed on fresh chain 31337,
  setup block 15 hash `0x5801a47608099fef977de53549d7a554a77d37c1e5749ce3ab18f563bd608dd8`.
  In the Git-free WSL copy both fixture commands took the original HEAD as
  the last argument. Real stake, withdrawal, claim and transfer events
  drove API assertions. TVL, wallet balance, closed unpaid earnings and
  referral credits matched pinned reads. Checked 400/404/422/429/503,
  empty history, CORS, request IDs, deterministic pagination, reorg cursor
  invalidation, staleness, injected RPC timeout and cached/uncached behavior.
- `bash scripts/fin/dev.sh check` passed: Forge format/build and 38 tests,
  uv lock, Ruff, mypy and 50 Python tests. Five Anvil-only tests skipped
  there passed in the fixture. Strict `uv run --locked mypy src tests alembic`
  passed on 27 files. Bash syntax and generated OpenAPI drift checks passed.
- Loopback Uvicorn smoke passed: liveness returned 200, readiness returned
  503 without creating a missing database, and served OpenAPI matched the
  generated artifact. The smoke server was stopped.

No unverified local acceptance criteria or blockers. Dependency warnings
from Web3.py/Starlette and a discarded non-Staked log in the test receipt
remain non-blocking. No public RPC check, broadcast, commit, contract change
or frontend code change. Anvil was stopped. Task 11 not started.

## Task 09 — Projection and recovery

Added the [projector and reconciliation](../../backend/src/fin_backend/projection.py),
[worker and recovery](../../backend/src/fin_backend/worker.py), [health migration](../../backend/alembic/versions/0002_worker_health.py)
and [projection tests](../../backend/tests/test_projection.py). Updated ingestion,
CLI, migration expectations and the isolated Anvil fixture. No new dependency.

From backend, with Task 07 configuration for an actual deployment, run
`uv run --locked -m fin_backend migrate`, then `register` for a new deployment.
Use the same command prefix with `sync` for a single scheduler invocation,
`poll` for a 30-second worker, `rebuild` to replay and catch up, or `status`
for local JSON diagnostics. Keep the WAL database on persistent disk and
schedule only one writer. A failed one-shot exits nonzero. Task 08 raw-only
history is replayed automatically before the first verified sync.

- Only newly inserted canonical logs drive projection. Position settlement
  uses old principal, integer divmod and the block timestamp capped at expiry.
  Closure clears fractional carry only. First-stake attribution spans pools;
  referral credits and pulls are pool-specific. Standard transfers are not
  staking actions. Wallet availability requires pinned balanceOf; it is never
  inferred from activity. Snapshots reflect protocol changes at block end,
  with gross flows for that block. Headers, events, projections, snapshots
  and checkpoint commit together. Operational health is separate.
- Divergence marks the namespace unavailable, searches up to 64 prior
  headers, prunes orphaned history and rebuilds retained rows in order.
  Deeper divergence revalidates the deployment before scoped resync. No
  network switching. Failed RPC, mismatch, unverified checkpoint, verified
  poll age over 180 seconds or excessive confirmed-head time lag prevent
  readiness. Status reports the last observed head, not a live RPC query.
- Reconciliation checks pool principal, funding, payouts, outstanding
  credits, liability coverage and aggregate referral rounding. Normal runs
  check up to 16 positions and 16 credit wallets per pool against pinned
  reads; integration checks all, including closed unpaid positions. No
  HTTP service or points projection is part of this increment.

### Verification

Pinned Ubuntu WSL copy, Foundry 1.11.0, uv 0.9.18, Python 3.12. Before edits,
the fresh Task 08 fixture passed seven gateway and eight ingestion tests,
backfilling 17 logs then zero duplicates.

- `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh projection`
  passed (Git-free copy supplied original HEAD as final argument). Fresh
  chain 31337, setup block 15, deployment
  `0x3226b568c4b9a8b35de0a3696201d53f16b93daae49fe0fa9caabdebae541659`.
  Seven gateway, eight ingestion and two projection tests passed. CLI
  rebuild reported ready, reconciled and zero lag at block 16.
- Real transfers, three positions across two pools, partial and full exits,
  delayed closed claim, locked claim and both referral pulls matched pinned
  state. A deliberate projected-write interruption rolled back the batch;
  restart succeeded. Repeat sync added nothing. Two- and 66-block replacement
  histories matched clean replay across derived rows, headers, raw logs and
  checkpoints. The other namespace survived. Injected principal mismatch,
  startup timeout and 180/181-second freshness boundaries behaved as expected.
- `bash scripts/fin/dev.sh check`: 38 Forge tests and 48 Python tests passed,
  four Anvil-only tests skipped there and passed in the fixture. Forge
  format/build, lock, Ruff lint/format, shell syntax and strict
  `uv run --locked mypy src tests alembic` passed (23 files).

No outstanding Task 09 acceptance criteria or blockers. Existing Web3.py
deprecation warning remains. No live Sepolia check, public broadcast,
contract or frontend edits. Fixture stopped. Task 10 not started.

## Task 08 — Canonical event ingestion

Added [ingestion and event repository](../../backend/src/fin_backend/ingestion.py),
[tests](../../backend/tests/test_ingestion.py), [CLI commands](../../backend/src/fin_backend/__main__.py)
and [configuration](../../backend/.env.example). Extended the isolated
[Anvil fixture](../../scripts/fin/persistence-check.sh). No new dependency or migration.

After Task 07 migration and registration, run `uv run --locked -m fin_backend sync`
from backend for a single catch-up or use `poll` for a 30-second polling interval.
Use a dedicated ingestion database until projection is wired: raw-only checkpoints
do not imply projected data or API readiness. FIN_BATCH_SIZE defaults to 100
(1–2000), FIN_CONFIRMATIONS to six (reduced depth only on Anvil). Each poll
targets the confirmed head, not finality. Provider range errors halve the
request down to one block. Task 07 bounds transient read retries with jitter
and rate-limit backoff; exhausted transient reads defer to the next poll.

The validated manifest selects sources and ABI hashes. Decode static ABI
words to exact integers, classify standard events separately, and reject
unrecognized signatures, conflicting identities and noncanonical logs.
Order by block, transaction and log index. Check the existing checkpoint,
deployment anchors and every parent link, including empty blocks. The batch
tip is reread before commit. Headers, raw events, optional callback writes
and checkpoint share a single writer transaction. A callback must use the
supplied repository, never commit or perform external side effects. A fork
halts progress without deleting data. No projection or reorg repair implemented.

Verification on the pinned Linux-native WSL copy:

- Before editing: compared Task 07 sources/tests and four ABIs with the workspace.
  Fresh Task 07 Anvil fixture passed seven gateway tests; five persistence
  tests passed separately.
- `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh ingestion`:
  seven gateway and eight ingestion tests passed. In the Git-free verification
  copy supplied the original HEAD as the final argument. Fresh chain 31337,
  setup block 15 hash `0x0ef963475d62c7b34914ff705794d90362630802ea063849333b80f887372703`.
  Four-block backfill stored 17 real logs; a second process added zero.
  A callback interrupted the real faucet batch; neither log nor checkpoint
  advanced. Restart stored Transfer then FaucetClaimed exactly once. Reverting
  and replacing the block triggered checkpoint rejection. Fixture stopped.
- Injected cases covered empty blocks, six confirmations, out-of-order and
  duplicate logs, unknown topics, uint256 max, invalid deployment, precommit
  fork, timeout/connection/429 failures, range limits and retry.
- `bash scripts/fin/dev.sh check`: 38 Forge tests, format/build, uv lock,
  Ruff, mypy and 47 Python tests passed. Three Anvil-only tests skipped here
  passed in the fixture. `uv run --locked mypy src tests alembic` passed on
  19 files; shell syntax passed. Existing Web3.py deprecation warning remains.

No unverified Task 08 acceptance gates or local blockers. No public RPC test,
public broadcast or changes to contract or frontend code. Task 09 not started.

## Task 07 — Persistence and gateway

Implemented [settings](../../backend/src/fin_backend/settings.py),
[SQLite connections, migration runner and worker lock](../../backend/src/fin_backend/database.py),
[schema revision 0001](../../backend/alembic/versions/0001_persistence.py),
[scoped repositories](../../backend/src/fin_backend/repositories.py),
[read-only RPC gateway](../../backend/src/fin_backend/gateway.py) and
the [migrate/register/verify CLI](../../backend/src/fin_backend/__main__.py).
The [runbook](persistence.md) documents configuration and reproduction.
No new dependencies, contract/interface changes, or frontend code changes.

SQLite uses WAL, foreign keys, bounded busy waits and explicit transactions.
The writer holds a per-database OS lock; readers use a separate mode=ro,
query-only connection and a WAL snapshot. The 14 persistence tables use
chain/deployment namespaces. Raw uint256 values and IDs are canonical
decimal TEXT with exact Python-int conversion; schema constraints reject
out-of-range or noncanonical input. No financial projection runs in this task.

The gateway reuses Task 06 validation of chain/genesis, addresses, ABI,
creation/runtime code and setup. Transient RPC reads get bounded retries
with jitter and capped 429 backoff; range limits and permanent failures
are reported without retrying or printing provider payloads. Pinned reads
use EIP-1898 canonical block hashes and fail instead of falling back to
latest. Both gateway and reader can be injected without network access.

- Prerequisite: compared the existing manifest, four ABIs, schema and
  contract sources against the pinned WSL verification copy. Offline
  ABI/schema export reproduced all bytes. The Task 06 acceptance fixture
  passed again on fresh Anvil, including interrupted setup, ABI/address
  corruption and wrong-chain rejection.
- `bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh`: passed.
  A fresh chain 31337 deployed all five contracts at setup block 15, hash
  `0x993b749087cc5bd651399070f5dd2a7e445fbbd986ec79bf1d15ce9b423b8800`.
  CLI migration, registration and two independent verification runs passed.
  All seven gateway tests passed, including wrong chain/genesis/address/ABI,
  timeout/connection errors, HTTP 429, a stake of 10 FIN plus one raw unit,
  unchanged historical reads, and rejection of an orphaned hash after revert.
- `bash scripts/fin/dev.sh check`: Forge format/build and 38 tests passed;
  `bash scripts/fin/financial.sh check-gas` reproduced the gas snapshot;
  uv lock, Ruff, mypy and pytest passed (40 passed; two Anvil-only cases
  skipped here and passed in the fixture). `uv run --locked mypy src tests
  alembic` also passed. Persistence tests covered empty migration/restart,
  uint256 max and storage affinity, namespace isolation, atomic rollback,
  foreign key/integrity checks, query-only access, WAL snapshots and a
  competing writer process.

No local acceptance criteria remain unverified and no blockers remain.
Sepolia RPC support was not live-tested. The local fixture was stopped
and its transient deployment/database were not retained in the repository.
The existing Web3.py deprecation warning remains. No public broadcast.
Next: Task 08 only on explicit assignment.

## Task 06 — Repeatable deployment and artifacts

Deployed all five instances on fresh Anvil 31337 using Foundry 1.11.0,
solc 0.8.30 and Python 3.12.3 on WSL. The [verified Anvil manifest](../../shared/deployments/anvil.json)
records 15 successful canonical receipts, five CREATE addresses (blocks 1–5),
and setup block 15, hash `0xe9b648f780112a3eb6e7719555007257d12dc3418160cb3c2a8b65c68aee194f`.
Deployment ID: `0x7e723f77173a721a097c94cd50bb83f2e31fdc0df4e6f807cb2f01c17c72d57a`.

Verified 10,000,000 FIN supply at 18 decimals: 7,000,000 faucet, 300,000 +
40,000 flexible budgets, 500,000 + 60,000 locked budgets, and 2,100,000 retained.
Both intended pools were authorized before freeze, then funded and activated;
initial rewards paid, principal, outstanding referral balances and unused
allowances were zero. Verified ownership, pause defaults, 500/800 bps, 0/300 s
locks, activation starts 1798671657/1798671658 UTC epoch seconds, and exact
one-year windows. Validated ABI bytes and creation/runtime provenance including
immutables for each instance. The manifest records Git HEAD as its baseline and
the actual compiled build hash; the input worktree was not clean.

- Added [Forge simulation](../../contracts/script/SimulateDeployment.s.sol),
  [Python exporter/validator and resume journal](../../backend/src/fin_backend/deployment.py),
  [CLI wrapper](../../scripts/fin/deploy.sh), [Anvil fixture](../../scripts/fin/anvil.sh),
  and [deployment acceptance check](../../scripts/fin/deployment-check.sh).
  Generated the [four ABIs](../../shared/abi/), the
  [manifest schema](../../shared/schemas/deployment-v1.schema.json), and the
  Anvil manifest. See the [runbook](deployment.md) for usage and canonical hashes.
- `bash scripts/fin/anvil.sh bash scripts/fin/deployment-check.sh`: passed.
  Forge simulation left block height zero. Resumed after flexible funding was
  mined but its journal receipt was removed to emulate interruption. Replay
  matched the canonical transaction, finished at block 15 and sent no additional
  transactions on a completed retry. Wrong manifest chain, wrong address and
  corrupt ABI were rejected. A second Anvil on chain 31338 rejected deployment
  before any transaction (head remained zero).
- `bash scripts/fin/deploy.sh export`: passed without a reachable RPC; all ABI
  and schema bytes reproduced. Shell syntax checks passed.
- `bash scripts/fin/dev.sh check` and `bash scripts/fin/financial.sh check-gas`:
  passed; Forge format/build, 38 tests, gas snapshot, uv lock, Ruff, strict mypy,
  and 30 Python tests. The temporary copy initially lacked the existing oracle
  vectors; the full rerun passed after copying them. The existing Web3.py
  deprecation warning remains. Final exporter adjustments also passed Ruff,
  strict mypy and the complete Anvil acceptance check.

No unverified local Task 06 acceptance criteria or remaining local blockers.
Sepolia was not deployed or live-validated; no public artifact or transaction
was created. The local fixture was stopped, so the saved manifest is historical
evidence, not a reusable live RPC configuration. No frontend or financial
contract code changed, and no credentials or journal are included. Next safe
action: Task 07 only when explicitly assigned.

## Task 05 — Financial verification

**Confirmed defect (medium, privileged availability risk, fixed).** The [faucet](../../contracts/src/Faucet.sol) previously allowed an owner to pause and renounce ownership, making unpause impossible and stranding remaining inventory. The regression failed before the fix (renunciation succeeded) and passed after requiring an unpaused faucet for renunciation. Unpaused renunciation and subsequent claims still work. No financial formula or frozen interface changed.

### Evidence and reproduction

Ubuntu WSL, Forge 1.11.0, solc 0.8.30, CPython 3.12.3, uv 0.9.18. Verified source/test trees and Foundry configuration against the Linux-native copy. Before implementation, formatting, build and all 27 Task 04 tests passed. After bootstrap, run the [verification script](../../scripts/fin/financial.sh) from the root as `bash scripts/fin/financial.sh <mode>`.

| Command or mode | Result |
| --- | --- |
| `forge fmt --check`, `forge build --quiet` in contracts | Passed. |
| `test` | 38 passed, 0 failed or skipped. Fixed seed `0x0505`. Three fuzz tests × 1,000 runs (weighted principal, cooldown, existing import smoke). Stateful invariant: 256 runs × depth 64, 16,384 calls, zero reverts; [fail_on_revert enabled](../../contracts/foundry.toml). |
| `gas`, then `check-gas` | Generated and reproduced the [gas snapshot](../../contracts/.gas-snapshot), 38 tests each. Numbers include test harness work, not transaction fee estimates. |
| `coverage` | Production sources: 229/230 lines (99.57%), 72/80 branches (90%), 37/37 functions. Forge total including fixtures: 391/393 lines and 109/119 branches. Both targets met. |
| `slither` | Slither 0.11.3 via isolated uvx, 30 contracts, 100 detectors, 91 reports before and after the fix. Final exit 255 for findings, not a clean scan. No detector exclusions. |
| Backend: `uv lock --check`, then `uv run --locked` with `ruff check .`, `ruff format --check .`, `mypy src tests`, `pytest -q` | Passed; 30 Python tests including the oracle, with the existing Web3.py deprecation warning. |

[Differential and boundary tests](../../contracts/test/FinancialVerification.t.sol) replay all eight shared cases using the fixture's segment rewards, carry, totals and referrals. The Python oracle checks the same data independently; this is fixture-based comparison, not live Python execution inside Forge. Additional checks include exact distribution, donations, explicit compounding, pagination after 101 exits, two-step administration and rollback of a failed referral pull. Existing lifecycle tests cover event ordering, guards, failed transfers, time boundaries and both full-capacity liabilities.

The [handler and ghost ledger](../../contracts/test/AccountingInvariant.t.sol) track three wallets across both pools. Expected rewards integrate withdrawn slices from opening to exit plus remaining principal through expiry, rounding the lifetime sum once. Referral credit uses cumulative referred payouts divided by ten minus pulls. Checks compare stored and previewed rewards, remainder, ownership, lock times, active counts, principal, balances, supply, budget liabilities and donations. Some generated calls intentionally do nothing when there is no eligible position or payment. A deterministic replay exercises every action.

### Slither triage

| Reported severity and count | Assessment |
| --- | --- |
| High (2) | Weak PRNG: the modulo computes deterministic reward carry, not randomness. Incorrect exponentiation: OpenZeppelin Math uses intentional XOR to seed a modular inverse. Neither is a confirmed defect. |
| Medium (12) | Ten divide-before-multiply reports: nine in library arithmetic and one in pool configuration, where both annual maxima divide exactly. Two ignored set results: fresh monotonic IDs cannot duplicate, and only an open position can close. The ledger checks active counts and failed transactions revert atomically. |
| Low (12) | Ten timestamp reports concern required chain-time rules; block producers can affect inclusion near boundaries. One pending-owner zero check is intentional cancellation in Ownable2Step. One registry interaction precedes the cached binding write; the real frozen registry has no callback, and stake and payouts are guarded. |
| Informational (65) | 59 assembly, one mixed pragma, four compiler-range and one large-literal report. Library implementation details and compatible pragma ranges; build pinned to 0.8.30. |

No confirmed unresolved high/medium issue or unverified Task 05 acceptance gate. Assumptions: the approved fixed-supply FIN token and immutable pool pair, correct owner selection at setup, and monotonic chain time. Tests are bounded, not exhaustive or an audit; production coverage leaves one line and eight branches unobserved. No public deployment or frontend changes. Next: Task 06 only if explicitly assigned.

## Task 04 — Complete staking pool

Added [StakingPool](../../contracts/src/StakingPool.sol) and [Forge lifecycle tests](../../contracts/test/StakingPool.t.sol). Updated [compiled error selectors](error-selectors.md). No new dependencies or interface changes.

- Construct with FIN, registry, locked flag (false: 500 bps / 0 s; true: 800 bps / 300 s), and initial owner. Authorize and freeze the pair, approve and fund exact staking/referral amounts (300k/40k and 500k/60k FIN), then activate each once. Direct donations do not fund budgets. A nonzero end marks activation even if the start is zero.
- Preview and settlement share checked integer arithmetic. The largest numerator is below 2^117. Integrated principal cannot exceed capacity × one year; even with turnover, staking liability is bounded by 250k/400k FIN and referrals by 25k/40k. Principal exits never depend on claiming or querying the registry. Closing clears only fractional carry. Referral carry is per pool and referrer, including across pulls.
- Active sets are unordered and capped at ten. History is append-only, oldest first; page limits are 1–100. Stored positions expose settled fields; earned previews through the earlier of now and expiry.

Verification on Ubuntu WSL, Linux-native copy:

- Before implementation: Forge formatting, build and all 15 existing tests passed, including six registry checks.
- `forge test --match-path test/StakingPool.t.sol`: 12 passed. Real FIN and registry tests cover both lifecycles, concurrent positions, post-close and expired claims/exits, exact lock boundaries, golden payouts and carry, maximum annual rewards, independent referral pulls, solvency, access control, pagination, event ordering, errors, transfer rollback and a callback-token reentrancy probe.
- `bash scripts/fin/dev.sh check`: Forge format/build and 27 tests passed, none skipped. Python lock, Ruff, mypy and 30 pytest checks passed, including the independent oracle and all supplied vectors. `forge inspect StakingPool errors --json` confirmed the frozen selectors. Frontend Git diff and status were clean.

Forge lint flagged timestamp comparisons, exact incoming balance deltas, division before referral multiplication and external calls before the stake event. The fixed annual maxima divide exactly; guarded registry registration must precede Staked. Existing registry/faucet lint and Web3.py deprecation warnings remain. No Task 04 acceptance gaps or blockers. Task 05 is not started.

## Task 03 — Referral registry

Implemented [ReferralRegistry](../../contracts/src/ReferralRegistry.sol) against the unchanged frozen interface. Added [Forge tests](../../contracts/test/ReferralRegistry.t.sol) and refreshed [compiled error selectors](error-selectors.md).

Setup: deploy the token, construct the registry with the expected token and initial owner, then construct both pools referencing that registry. Authorize the flexible (500 bps / 0 seconds) and locked (800 bps / 300 seconds) contracts in either order. Freeze before activation or registration. Authorization and freeze both check reported token, registry, and pool type. Configuration checks do not authenticate bytecode; the owner must select the intended deployments. Ownership cannot be renounced before freeze.

- Task 02 prerequisite: `forge fmt --check`, `forge build --quiet`, and all nine existing Forge tests passed before implementation.
- `bash scripts/fin/dev.sh check` passed on a Linux-native WSL copy: format, build, 15 Forge tests (six new registry tests), 30 Python tests, uv lock check, Ruff, and mypy. Tests verify zero and nonzero binding, cross-pool immutability, rejection of self/forward/cyclic referrals and untrusted callers, setup checks and events, and rollback on a reverted fixture stake. `forge inspect ReferralRegistry errors --json` confirmed the frozen interface selectors.
- Frontend Git status and diff were clean. Forge lint flagged address zero checks (zero has no code and is rejected) and an access-control event (the inherited `PoolAuthorized` is emitted and tested). Existing faucet timestamp and Web3.py deprecation warnings remain non-blocking.

No unverified Task 03 gates or blockers. Next: Task 04 only when explicitly assigned.

## Task 02 — Contract interfaces and token distribution

Added [interfaces and ABI-ordered types](../../contracts/src/interfaces/), [FINToken](../../contracts/src/FINToken.sol), [Faucet](../../contracts/src/Faucet.sol), and [Forge tests](../../contracts/test/TokenDistribution.t.sol). Published [compiled error selectors](error-selectors.md). No dependency or frontend changes.

The token mints 10 million FIN once to the deployer. The faucet is funded separately by ERC-20 transfer; the test verifies the specified 7 million allocation. The later deployment increment owns the complete distribution. The faucet reports cumulative raw units, uses an inclusive cooldown per address, and leaves balances and claim eligibility unchanged if payment fails. Pause control uses two-step ownership. The registry and staking pool are interfaces only in this increment.

- Prerequisite: the Task 01 oracle ran on the mounted workspace; 24 tests passed.
- Verification: `bash scripts/fin/dev.sh check` passed on a fresh Linux-native WSL copy using the existing locked dependencies. Forge formatting and the Solidity 0.8.30 build passed. Nine Forge tests passed, including the 1,000-run toolchain fuzz regression and both false-returning and reverting token transfers. The full Python regression passed 30 tests; uv lock, Ruff and mypy passed.
- `forge inspect <contract> errors --json` succeeded for the two implementations and both future interfaces. Frontend Git diff and status were clean.

Forge flagged the required cooldown timestamp comparisons; Python retained the existing Web3.py deprecation warning. Neither blocked verification. No Task 02 gate remains unverified. Next: Task 03 only on explicit assignment.

## Task 01 — Independent accounting oracle

Added [reference model, schema source and tests](../../backend/tests/reference/), [accounting fixtures](../../shared/fixtures/accounting-v1.json) and [generated JSON Schema](../../shared/schemas/accounting-v1.schema.json). No new dependencies. The existing pytest entry point discovers these tests. No Solidity or RPC is involved.

Run from the backend directory on WSL with the Task 00 tools:

```bash
export UV_PROJECT_ENVIRONMENT="$(mktemp -d)/venv"
uv sync --locked --no-install-project
uv run --no-sync pytest -p no:cacheprovider -q tests/reference
```

Regenerate only the schema with `uv run --no-sync tests/reference/schema.py`. The check compares it against the Pydantic definition and compares all eight original cases against the supplied vectors. Demo tuples are available, staked and historical rewards in 18-decimal raw units, reversed without elapsed time. Sequence times are seconds since activation. Hand calculation: 200 FIN at 5% for half a year earns 5 FIN; after withdrawing 100, the second half adds 2.5. Locked claims split the supplied 300-second total at one second. Annual cap × rate bounds staking at 250k/400k and referrals at 25k/40k; even cap × 800 × year + D − 1 fits uint256.

Verification: 24 fixture tests passed on the mounted workspace, including invalid units, carry, claim/exit timing, cross-pool attribution, points and budget bounds. WSL denied setuptools temporary-file operations and pytest cache creation on the Windows mount. Used a separate Linux filesystem copy for full regression: `uv run --locked pytest -q` passed 30 tests with the existing Web3 deprecation warning; Ruff format/check and strict mypy passed. Frontend Git status remained clean. No remaining Task 01 blocker. Next: Task 02 only on explicit assignment.

## Task 00 — Repository and toolchain

The backend is isolated from the existing frontend. This increment adds no business logic, service endpoints, deployment scripts, or network writes.

### File ownership

| Path | Owns |
| --- | --- |
| [contracts/](../../contracts/) | Foundry settings, compiler pin, remappings, exact Git dependency lock, local artifact ignores, and a compiler/import fuzz test. |
| [backend/](../../backend/) | Python package, build and dependency pins, generated uv lock, example local settings, local state ignores, and runtime/import tests. |
| [scripts/fin/dev.sh](../../scripts/fin/dev.sh) | WSL bootstrap and verification entry point. |
| [docs/fin-backend/status.md](status.md) | Backend setup, verification, and handoff. |

`fin/` remains frontend-owned. No shared generated files, infrastructure, or workflow are needed for this increment.

### Bootstrap on Ubuntu 24.04 / WSL2

Use CPython 3.12 (verified with 3.12.3), Git, Bash, Foundry 1.11.0, and uv 0.9.18. If needed, use `foundryup -i v1.11.0` and the [pinned uv installer](https://astral.sh/uv/0.9.18/install.sh); ensure uv is on PATH. From the repository root:

```bash
bash scripts/fin/dev.sh bootstrap
bash scripts/fin/dev.sh check
```

Bootstrap fetches the locked Git commits, syncs the locked Python environment, and acquires solc if needed. No RPC, credentials, or database are needed. The example environment is reserved for later tasks and is not sourced by these commands. Bootstrap reuses clean matching contract dependencies and rejects dirty or mismatched copies without overwriting them.

- Solidity 0.8.30, Cancun target; forge-std v1.9.7 and OpenZeppelin Contracts v5.4.0, pinned by full commit in [dependencies.lock](../../contracts/dependencies.lock).
- Python 3.12, setuptools 80.9.0; FastAPI 0.116.1, Pydantic 2.11.7, Web3.py 7.13.0, SQLAlchemy 2.0.43, Alembic 1.16.4; pytest 8.4.1, Ruff 0.12.9, and mypy 1.17.1. Direct pins are in [pyproject.toml](../../backend/pyproject.toml); resolved runtime and development artifacts are in [uv.lock](../../backend/uv.lock).

### Verification

| Command or gate | Actual result |
| --- | --- |
| WSL distro and tool inspection | Ubuntu 24.04.4 LTS, CPython 3.12.3, Git 2.43.0, Forge 1.11.0, uv 0.9.18. The Windows sandbox denied WSL access; the approved WSL command ran successfully. |
| `uv lock --python 3.12` from the Python project | Generated the lock: 60 packages resolved. |
| `bash -n scripts/fin/dev.sh` | Passed. |
| `bash scripts/fin/dev.sh bootstrap` in a fresh WSL copy | Passed: installed 58 packages in a fresh virtual environment and compiled 23 Solidity files with solc 0.8.30. |
| `bash scripts/fin/dev.sh check` | Passed: Forge formatting, build and one fuzz test (1,000 runs); uv lock check, Ruff lint and format, strict mypy and all six Python runtime/import checks. |
| Repeat bootstrap and negative checks | Passed in a second fresh WSL copy. Repeat bootstrap reused the environment; bootstrap rejected a dirty dependency and left the probe intact; invalid usage returned status 2. |
| Workspace diff (`git diff --no-index --numstat` for untracked additions) | 14 added files: 7 under the Python project, 5 under the Foundry project, 1 script, and 1 status file. `git diff HEAD --exit-code -- fin` and `git status --porcelain -- fin` were clean. Existing untracked plans and frontend documents were preserved. |

Web3.py emitted a dependency warning about the deprecated `websockets.legacy` module; imports passed. No Task 00 acceptance gate remains unverified. Invariant, coverage, gas, Slither, migrations, drift, Anvil E2E, recovery and Compose gates require later deliverables and were not claimed. Next safe action: begin Task 01 only when explicitly assigned.
