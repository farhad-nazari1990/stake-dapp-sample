#!/usr/bin/env bash
set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
export PATH="$HOME/.foundry/bin:$PATH"

case "${1:-}" in
    bootstrap|check) ;;
    *) printf 'Usage: bash scripts/fin/dev.sh {bootstrap|check}\n' >&2; exit 2 ;;
esac

if ! command -v forge >/dev/null || [[ "$(forge --version)" != "forge Version: 1.11.0"$'\n'* ]]; then
    printf 'FIN requires Foundry 1.11.0; install with foundryup -i v1.11.0.\n' >&2
    exit 1
fi
if ! command -v uv >/dev/null || [[ ! "$(uv --version)" =~ ^uv\ 0\.9\.18($|[[:space:]]) ]]; then
    printf 'FIN requires uv 0.9.18. See docs/fin-backend/status.md.\n' >&2
    exit 1
fi

if [[ "$1" == bootstrap ]]; then
    (
        cd "$root/contracts"
        mkdir -p lib
        scratch="$(mktemp -d lib/.bootstrap.XXXXXXXX)"
        trap 'rm -rf -- "$scratch"' EXIT
        while read -r name url commit; do
            if [[ -z "$name" || "$name" == \#* ]]; then
                continue
            fi
            target="lib/$name"
            if [[ -e "$target" || -L "$target" ]]; then
                if [[ ! -d "$target/.git" || "$(git -C "$target" rev-parse HEAD)" != "$commit" || -n "$(git -C "$target" status --porcelain)" ]]; then
                    printf 'Dependency %s does not match the clean lock; leaving it untouched.\n' "$target" >&2
                    exit 1
                fi
                continue
            fi
            checkout="$scratch/$name"
            git init -q "$checkout"
            git -C "$checkout" fetch -q --depth=1 "$url" "$commit"
            git -C "$checkout" checkout -q --detach "$commit"
            mv -T --no-clobber -- "$checkout" "$target"
            if [[ -e "$checkout" ]]; then
                printf 'Dependency path %s appeared during bootstrap; retry.\n' "$target" >&2
                exit 1
            fi
        done < dependencies.lock
    )
    (cd "$root/backend" && uv sync --locked --python 3.12)
    (cd "$root/contracts" && forge build)
else
    (cd "$root/contracts" && forge fmt --check && forge build && forge test)
    (
        cd "$root/backend"
        uv lock --check
        uv run --locked ruff check .
        uv run --locked ruff format --check .
        uv run --locked mypy src tests
        uv run --locked pytest
    )
fi
