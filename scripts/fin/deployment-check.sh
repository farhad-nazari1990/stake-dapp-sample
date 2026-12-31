#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$root"
: "${FIN_DEPLOYMENT_RPC:?Run this check inside scripts/fin/anvil.sh}"
source_commit="${1:-$(git rev-parse HEAD)}"
scratch="$(mktemp -d)"
trap 'rm -rf -- "$scratch"' EXIT
deploy=(bash scripts/fin/deploy.sh)
journal="$scratch/receipts.json"

# Forge simulation must leave the fixture untouched.
"${deploy[@]}" simulate
[[ "$(cast block-number --rpc-url "$FIN_DEPLOYMENT_RPC")" == 0 ]]

# Model the process dying after the flexible funding transaction was mined
# but before its receipt was durably appended.
"${deploy[@]}" deploy --journal "$journal" --source-commit "$source_commit" --limit 10
cp "$journal" "$scratch/checkpoint.json"
"${deploy[@]}" deploy --journal "$journal" --source-commit "$source_commit" --limit 11
mv "$scratch/checkpoint.json" "$journal"
"${deploy[@]}" deploy --journal "$journal" --source-commit "$source_commit"
"${deploy[@]}" validate

manifest=shared/deployments/anvil.json
cp "$manifest" "$scratch/manifest.json"
head="$(cast block-number --rpc-url "$FIN_DEPLOYMENT_RPC")"
[[ "$head" == 15 ]]
"${deploy[@]}" deploy --journal "$journal" --source-commit "$source_commit"
cmp "$manifest" "$scratch/manifest.json"
[[ "$(cast block-number --rpc-url "$FIN_DEPLOYMENT_RPC")" == "$head" ]]

expect_failure() {
    local expected="$1" result
    shift
    if result="$("$@" 2>&1)"; then
        printf 'Unexpected success; expected %s\n' "$expected" >&2
        exit 1
    fi
    [[ "$result" == *"$expected"* ]]
    printf 'Rejected: %s\n' "$expected"
}

sed 's/"chainId":31337/"chainId":11155111/' "$manifest" > "$scratch/wrong-chain.json"
expect_failure 'wrong deployment chain' "${deploy[@]}" validate --manifest "$scratch/wrong-chain.json"

# Copy only consumable artifacts; never corrupt the actual generated files.
ln -s "$root/contracts" "$scratch/contracts"
mkdir -p "$scratch/shared"
cp -r shared/abi shared/deployments "$scratch/shared/"
(
    cd backend
    cli=(uv run --locked -m fin_backend.deployment validate --root "$scratch")
    sed -E 's/"address":"0x[0-9a-f]{40}"/"address":"0x0000000000000000000000000000000000000001"/' \
        "../$manifest" > "$scratch/wrong-address.json"
    expect_failure 'manifest does not match' "${cli[@]}" --manifest "$scratch/wrong-address.json"
    printf '[]\n' > "$scratch/shared/abi/StakingPool.json"
    expect_failure 'ABI mismatch' "${cli[@]}"
)
printf 'Verified interruption recovery, idempotence, wrong chain, wrong address, and corrupted ABI.\n'
