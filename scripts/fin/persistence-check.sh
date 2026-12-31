#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$root"
: "${FIN_DEPLOYMENT_RPC:?Run inside scripts/fin/anvil.sh}"
[[ "$FIN_DEPLOYMENT_RPC" =~ ^http://127\.0\.0\.1:[0-9]{1,5}$ ]]
mode="${1:-}"
if [[ "$mode" == ingestion || "$mode" == projection || "$mode" == api || "$mode" == analytics ]]; then
    shift
fi
source_commit="${1:-$(git rev-parse HEAD)}"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
(cd contracts && forge build --quiet)
ln -s "$root/contracts" "$root/backend" "$scratch/"
cd backend
export FIN_INTEGRATION_ROOT="$scratch" FIN_ROOT="$scratch" FIN_RPC_URL="$FIN_DEPLOYMENT_RPC"
export FIN_DATABASE_PATH="$scratch/fin.sqlite3" FIN_MANIFEST_PATH=shared/deployments/anvil.json
uv run --locked -m fin_backend.deployment deploy --root "$scratch" \
    --source-commit "$source_commit" --journal "$scratch/receipts.json"
for action in migrate register verify verify; do
    uv run --locked -m fin_backend "$action"
done
uv run --locked pytest -q tests/test_gateway.py
if [[ "$mode" == ingestion || "$mode" == projection || "$mode" == api || "$mode" == analytics ]]; then
    export FIN_CONFIRMATIONS=0 FIN_BATCH_SIZE=4
    uv run --locked -m fin_backend sync
    uv run --locked -m fin_backend sync
    uv run --locked pytest -q tests/test_ingestion.py
fi
if [[ "$mode" == projection || "$mode" == api || "$mode" == analytics ]]; then
    uv run --locked -m fin_backend rebuild
    uv run --locked -m fin_backend status
    uv run --locked pytest -q tests/test_projection.py -x --tb=short
fi
if [[ "$mode" == api || "$mode" == analytics ]]; then
    uv run --locked pytest -q tests/test_api.py -x --tb=short
fi
if [[ "$mode" == analytics ]]; then
    uv run --locked pytest -q tests/test_analytics.py -x --tb=short
fi
