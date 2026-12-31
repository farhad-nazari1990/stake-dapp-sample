# FIN local container operations

Use Docker Engine with Compose v2 and the pinned tools from the backend status
record. From the repository root in Bash:

```bash
bash scripts/fin/dev.sh bootstrap
cp infrastructure/.env.example infrastructure/.env
stack=(docker compose --env-file infrastructure/.env -f infrastructure/compose.yaml -p fin-local --profile local)
"${stack[@]}" up -d anvil
# This deploy command accepts literal loopback Anvil only. Keep its journal for resume.
FIN_DEPLOYMENT_RPC=http://127.0.0.1:18545 bash scripts/fin/deploy.sh deploy
"${stack[@]}" up -d --build api
curl -fsS http://127.0.0.1:8000/health/ready
"${stack[@]}" ps -a
"${stack[@]}" logs migrate indexer api
```

Use the configured ports if you override the defaults. Do not expose or use
the local Anvil's funded ephemeral accounts outside the isolated dev network.
Anvil persists its chain state; retain the same project and deployment journal.
Keep the manifest, matching ABIs and exact Foundry artifacts together. Set
`FIN_SHARED_DIR` and `FIN_CONTRACT_OUT` to absolute paths for a separate deployment.
They are mounted read-only, not baked into the image. For an existing authorized
deployment, omit the local profile, configure its manifest and RPC privately,
and leave the default confirmation depth at six unless explicitly overridden.
Do not share rendered Compose configuration containing an RPC credential or
cursor secret. Docker administrators can inspect service environment values.

The migration job upgrades and registers under the existing SQLite writer
lock. The indexer holds that lock for its lifetime. The API mounts the volume
read-only, checks readiness separately from liveness, and serves marked stale
snapshots when available. A fresh volume inherits UID/GID 10001 from the image.
Do not chown or replace pre-existing data arbitrarily; use a fresh volume and
restore if adapting storage from another owner.

```bash
"${stack[@]}" stop api indexer       # leaves database and chain intact
"${stack[@]}" start indexer api      # for already initialized containers
"${stack[@]}" restart indexer api    # same configuration and volumes
```

For a migration or changed configuration, first stop the API and indexer,
then run `up -d --build api` again. Inspect migration logs before retrying a
failed startup. For a temporary RPC outage, restore connectivity and let the
indexer retry; do not clear the database. `down` removes containers and the
network, not named volumes; do not use `down --volumes` on retained environments.
Use `"${stack[@]}" exec indexer python -m fin_backend verify` to distinguish
a connectivity failure from a deployment identity or artifact mismatch.

## Backup and restore

The online backup copies a consistent SQLite snapshot including committed WAL
contents. It verifies database integrity, foreign keys and migration revision.
Copy the backup off the volume and protect it as operational data:

```bash
"${stack[@]}" exec -T indexer python /app/sqlite-copy.py backup /data/backup.sqlite3
"${stack[@]}" cp indexer:/data/backup.sqlite3 ./fin-backup.sqlite3
```

Restore into a **new** project/volume with the same deployment artifacts and
compatible schema. Make the backup readable by UID 10001 before mounting it:

```bash
restore=(docker compose --env-file infrastructure/.env -f infrastructure/compose.yaml -p fin-restore)
"${restore[@]}" run --rm --no-deps \
  -v "$PWD/fin-backup.sqlite3:/backup.sqlite3:ro" \
  migrate python /app/sqlite-copy.py restore /backup.sqlite3
```

The restore takes the writer lock and refuses to overwrite any existing
database. Start it with the RPC for the same chain history; validate ready and
compare indexed height/hash before directing readers to the restored stack.

## Verification

`bash scripts/fin/ci.sh` runs local CI regression commands without external RPC.
`bash scripts/fin/compose-smoke.sh` exercises the stack and runs the 20-reader,
60-second DB-backed load test. It uses a unique project and fresh volumes,
loopback ports 18680 and 18685 by default, and requires jq and curl. Success
removes only its own resources; failure stops its services and retains
diagnostics and volumes with the project name printed. Load results do not
represent live RPC latency.
