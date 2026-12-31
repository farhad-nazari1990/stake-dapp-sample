#!/usr/bin/env bash
set -euo pipefail
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
export PATH="$HOME/.foundry/bin:$PATH"
(cd "$root/contracts" && forge build --quiet)
cd "$root/backend"
exec uv run --locked -m fin_backend.deployment "$@" --root "$root"
