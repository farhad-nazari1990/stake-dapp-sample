#!/usr/bin/env bash
set -euo pipefail

if (( $# == 0 )); then
    printf 'Usage: bash scripts/fin/anvil.sh COMMAND [ARG...]\n' >&2
    exit 2
fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
export PATH="$HOME/.foundry/bin:$PATH"
port="${FIN_ANVIL_PORT:-18545}"
[[ "$port" =~ ^[0-9]{1,5}$ ]]
export FIN_DEPLOYMENT_RPC="http://127.0.0.1:$port"
if cast chain-id --rpc-url "$FIN_DEPLOYMENT_RPC" >/dev/null 2>&1; then
    printf 'Refusing to reuse an existing RPC endpoint.\n' >&2
    exit 1
fi

# Never save Anvil's startup output: it includes the ephemeral account's key.
anvil --host 127.0.0.1 --port "$port" --chain-id 31337 \
    --accounts 1 --mnemonic-random 12 --hardfork cancun >/dev/null 2>&1 &
anvil_pid=$!
cleanup() {
    kill "$anvil_pid" 2>/dev/null || true
    wait "$anvil_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
for ((attempt=0; attempt<50; attempt++)); do
    kill -0 "$anvil_pid"
    if [[ "$(cast chain-id --rpc-url "$FIN_DEPLOYMENT_RPC" 2>/dev/null || true)" == 31337 ]]; then
        cd "$root"
        "$@"
        exit
    fi
    sleep 0.1
done
printf 'Anvil failed its readiness check.\n' >&2
exit 1
