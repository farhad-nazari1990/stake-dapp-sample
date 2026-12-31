#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../contracts"
export PATH="$HOME/.foundry/bin:$PATH"
seed=0x0505

case "${1:-}" in
    test) forge test --fuzz-seed "$seed" ;;
    coverage) forge coverage --fuzz-seed "$seed" --report summary ;;
    gas) forge snapshot --fuzz-seed "$seed" --snap .gas-snapshot ;;
    check-gas) forge snapshot --fuzz-seed "$seed" --check .gas-snapshot ;;
    slither) uvx --from slither-analyzer==0.11.3 slither . ;;
    *) echo 'Usage: bash scripts/fin/financial.sh {test|coverage|gas|check-gas|slither}' >&2; exit 2 ;;
esac
