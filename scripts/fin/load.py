"""Drive the local Compose DB-backed overview with 20 concurrent readers."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import time

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    args = parser.parse_args()
    with httpx.Client(
        base_url=f"http://127.0.0.1:{args.port}", trust_env=False, timeout=5
    ) as client:
        client.get("/health/ready").raise_for_status()
        client.get("/api/v1/protocol/overview").raise_for_status()
        deadline = time.monotonic() + 60

        def read() -> list[tuple[float, bool]]:
            results = []
            while time.monotonic() < deadline:
                start = time.monotonic()
                try:
                    response = client.get("/api/v1/protocol/overview")
                    ok = response.is_success and not response.json()["meta"]["isStale"]
                except (httpx.HTTPError, ValueError, KeyError):
                    ok = False
                elapsed = time.monotonic() - start
                results.append((elapsed * 1000, ok))
                # Up to 100 requests/s, below the smoke-only per-client quota.
                time.sleep(max(0, 0.2 - elapsed))
            return results

        with ThreadPoolExecutor(max_workers=20) as workers:
            results = [
                sample
                for batch in workers.map(lambda _: read(), range(20))
                for sample in batch
            ]
    timings = sorted(ms for ms, _ in results)
    errors = sum(not ok for _, ok in results)
    p95 = timings[math.ceil(len(timings) * 0.95) - 1]
    print(
        json.dumps(
            dict(
                readers=20,
                duration_s=60,
                requests=len(results),
                errors=errors,
                error_rate=errors / len(results),
                requests_per_second=round(len(results) / 60, 2),
                p50_ms=round(timings[math.ceil(len(timings) * 0.50) - 1], 2),
                p95_ms=round(p95, 2),
                p99_ms=round(timings[math.ceil(len(timings) * 0.99) - 1], 2),
            )
        )
    )
    if errors / len(results) >= 0.01 or p95 >= 500:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
