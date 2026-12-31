"""Run from backend: uv run --locked ../scripts/fin/e2e.py [source-commit]."""

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    commit = (
        sys.argv[1]
        if len(sys.argv) == 2
        else subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip()
    )
    subprocess.run(["forge", "build", "--quiet"], cwd=ROOT / "contracts", check=True)
    work = Path(tempfile.mkdtemp(prefix="fin-e2e-"))
    try:
        for name in ("contracts", "backend"):
            (work / name).symlink_to(ROOT / name, target_is_directory=True)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = {
            k: v for k, v in os.environ.items() if not k.startswith(("FIN_", "PYTEST_"))
        }
        env.update(
            FIN_ANVIL_PORT=str(port),
            FIN_ROOT=str(work),
            FIN_E2E_COMMIT=commit,
            FIN_RPC_URL=f"http://127.0.0.1:{port}",
            FIN_CONFIRMATIONS="0",
            FIN_BATCH_SIZE="4",
            # Seven full audits can exceed the default quota on fast hosts.
            FIN_API_REQUESTS_PER_MINUTE="300",
            FIN_DATABASE_PATH=str(work / "fin.sqlite3"),
            FIN_RPC_ATTEMPTS="2",
            NO_PROXY="127.0.0.1",
            no_proxy="127.0.0.1",
        )
        with (work / "run.log").open("w") as log:
            subprocess.run(
                [
                    "bash",
                    "scripts/fin/anvil.sh",
                    sys.executable,
                    "-m",
                    "pytest",
                    "-q",
                    "-s",
                    "--tb=short",
                    "backend/tests/test_e2e.py",
                ],
                env=env,
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        print((work / "run.log").read_text())
    except BaseException:
        print(f"Failure retained at {work}", file=sys.stderr)
        raise
    shutil.rmtree(work)


if __name__ == "__main__":
    main()
