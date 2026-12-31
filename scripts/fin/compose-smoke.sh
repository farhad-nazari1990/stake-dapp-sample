#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
export PATH="$HOME/.foundry/bin:$PATH"
sha="${1:-$(git rev-parse HEAD)}"
scratch="$(mktemp -d)"
project="fin-smoke-${scratch##*.}"
project="${project,,}"
stack=(docker compose -p "$project" -f infrastructure/compose.yaml --profile local)
export FIN_SHARED_DIR="$scratch/shared" FIN_CONTRACT_OUT="$PWD/contracts/out"
export FIN_API_PORT="${FIN_API_PORT:-18680}" FIN_ANVIL_PORT="${FIN_ANVIL_PORT:-18685}"
export FIN_RPC_URL=http://anvil:8545 FIN_CONFIRMATIONS=0 FIN_RPC_ATTEMPTS=1
export FIN_API_REQUESTS_PER_MINUTE=10000 FIN_MANIFEST_PATH=shared/deployments/anvil.json
unset FIN_CURSOR_SECRET
rpc="http://127.0.0.1:$FIN_ANVIL_PORT"
api="http://127.0.0.1:$FIN_API_PORT"

cleanup() {
    result=$?
    if (( result != 0 )); then
        "${stack[@]}" logs --no-color migrate indexer api >"$scratch/services.log" 2>&1 || true
        "${stack[@]}" stop || true
        printf 'Failure retained: %s (project %s)\n' "$scratch" "$project" >&2
    else
        "${stack[@]}" down --volumes
        rm -rf -- "$scratch"
    fi
}
trap cleanup EXIT

wait_for() {
    for ((attempt=0; attempt<90; attempt++)); do
        if "$@"; then return 0; fi
        sleep 1
    done
    printf 'Timed out waiting for %s\n' "$1" >&2
    return 1
}
rpc_ready() { [[ "$(cast chain-id --rpc-url "$rpc" 2>/dev/null || true)" == 31337 ]]; }
ready() { curl -fsS "$api/health/ready" >/dev/null 2>&1; }
unready() { [[ "$(curl -s -o /dev/null -w '%{http_code}' "$api/health/ready")" == 503 ]]; }
overview() { curl -fsS "$api/api/v1/protocol/overview"; }
at_block() { [[ "$(overview | jq -r '.meta.indexedBlock')" == "$1" ]]; }

mkdir -p "$FIN_SHARED_DIR"
ln -s "$PWD/contracts" "$scratch/contracts"
"${stack[@]}" config --quiet
"${stack[@]}" build
(cd contracts && forge build --quiet)
"${stack[@]}" up -d anvil
wait_for rpc_ready
[[ "$(cast block-number --rpc-url "$rpc")" == 0 ]]
FIN_DEPLOYMENT_RPC="$rpc" uv run --directory backend --locked -m fin_backend.deployment deploy \
    --root "$scratch" --source-commit "$sha" --journal "$scratch/receipts.json"
"${stack[@]}" up -d api
wait_for ready
faucet="$(jq -r '.contracts.faucet.address' "$FIN_SHARED_DIR/deployments/anvil.json")"
wallet="$(cast rpc --rpc-url "$rpc" eth_accounts | jq -r '.[0]')"
cast send --rpc-url "$rpc" --unlocked --from "$wallet" "$faucet" 'claim()' >/dev/null
height="$(cast block-number --rpc-url "$rpc")"
wait_for at_block "$height"
curl -fsS "$api/api/v1/users/$wallet/activity" | jq -e '.data.items | any(.kind == "FaucetClaimed")'
canonical="$(overview | jq -S .)"
"${stack[@]}" exec -T indexer sh -ec 'test "$(id -u)" = 10001; test "$(stat -c %u /data/fin.sqlite3)" = 10001'
"${stack[@]}" exec -T api sh -ec 'test "$(id -u)" = 10001; ! touch /data/write-probe'
"${stack[@]}" exec -T indexer sh -ec 'test ! -e /app/backend/.env; test ! -e /app/backend/tests; test ! -e /app/.git'
if "${stack[@]}" exec -T indexer python -m fin_backend sync >"$scratch/writer.log" 2>&1; then
    echo "Second writer unexpectedly succeeded" >&2; exit 1
fi
grep -F 'database writer is already running' "$scratch/writer.log"

"${stack[@]}" stop api indexer
exit_code() { docker inspect -f '{{.State.ExitCode}}' "$("${stack[@]}" ps -aq "$1")"; }
[[ "$(exit_code indexer)" == 0 ]]
api_exit="$(exit_code api)"
# Uvicorn completes lifespan shutdown, then re-raises the original signal.
[[ "$api_exit" == 0 || "$api_exit" == 143 ]]
"${stack[@]}" logs --no-color api | grep -F 'Application shutdown complete.'
"${stack[@]}" start indexer api
wait_for ready
[[ "$(overview | jq -S .)" == "$canonical" ]]
"${stack[@]}" exec -T anvil test -s /home/foundry/state.json
"${stack[@]}" stop anvil
wait_for unready
overview | jq -e '.meta.isStale'
"${stack[@]}" start anvil
wait_for ready
[[ "$(overview | jq -S .)" == "$canonical" ]]

"${stack[@]}" exec -T indexer python /app/sqlite-copy.py backup /data/smoke-backup.sqlite3
"${stack[@]}" exec -T -e FIN_DATABASE_PATH=/data/restored.sqlite3 indexer \
    python /app/sqlite-copy.py restore /data/smoke-backup.sqlite3
"${stack[@]}" exec -T -e FIN_DATABASE_PATH=/data/restored.sqlite3 indexer \
    python -m fin_backend status | jq -e --argjson height "$height" '.indexedBlock == $height'
if "${stack[@]}" exec -T -e FIN_DATABASE_PATH=/data/restored.sqlite3 indexer \
    python /app/sqlite-copy.py restore /data/smoke-backup.sqlite3; then
    echo "Restore unexpectedly overwrote an existing database" >&2; exit 1
fi
docker version --format '{{.Server.Version}}'
docker compose version
uname -sr
nproc
free -m
uv run --directory backend --locked ../scripts/fin/load.py "$FIN_API_PORT"
docker stats --no-stream --format '{{.Name}} {{.MemUsage}}' \
    "$("${stack[@]}" ps -q api)" "$("${stack[@]}" ps -q indexer)"
