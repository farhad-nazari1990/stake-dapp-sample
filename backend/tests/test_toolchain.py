from importlib import import_module
from importlib.metadata import version
from pathlib import Path
import sys
import tomllib

import pytest


@pytest.mark.parametrize(
    ("distribution", "module"),
    [
        ("alembic", "alembic"),
        ("fastapi", "fastapi"),
        ("pydantic", "pydantic"),
        ("sqlalchemy", "sqlalchemy"),
        ("web3", "web3"),
    ],
)
def test_locked_dependency_imports(distribution: str, module: str) -> None:
    lockfile = Path(__file__).resolve().parents[1] / "uv.lock"
    with lockfile.open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    locked_version = next(
        package["version"] for package in packages if package["name"] == distribution
    )

    import_module(module)
    assert version(distribution) == locked_version


def test_project_import_and_runtime() -> None:
    assert sys.version_info[:2] == (3, 12)
    assert import_module("fin_backend").__package__ == "fin_backend"
