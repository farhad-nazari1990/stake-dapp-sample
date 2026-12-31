#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.."
export PATH="$HOME/.foundry/bin:$PATH"
sha="${1:-$(git rev-parse HEAD)}"
bash scripts/fin/dev.sh check
bash scripts/fin/financial.sh test
bash scripts/fin/financial.sh check-gas
bash scripts/fin/financial.sh coverage
bash scripts/fin/anvil.sh bash scripts/fin/persistence-check.sh analytics "$sha"
(
    cd backend
    uv run --locked ruff check ../scripts/fin/*.py
    uv run --locked ruff format --check ../scripts/fin/*.py
    uv run --locked mypy src tests alembic ../scripts/fin/*.py
    # Also compares all freshly deployed ABI bytes and the served OpenAPI schema.
    for run in 1 2; do uv run --locked ../scripts/fin/e2e.py "$sha"; done
)
