from pathlib import Path
import sqlite3
import subprocess
import sys
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError, OperationalError, StatementError

from fin_backend.__main__ import register, verify
from fin_backend.database import DatabaseError, SnapshotReader, migrate, reader, writer
from fin_backend.deployment import Manifest
from fin_backend.gateway import BlockReader, BudgetState, Header, PoolConfig, PoolKey
from fin_backend.repositories import Namespace, Repository
from fin_backend.schema_v1 import (
    UINT256_MAX,
    contracts,
    deployments,
    metadata,
    pools,
    positions,
)
from fin_backend.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(root=ROOT, database_path=tmp_path / "fin.sqlite3")


@pytest.fixture
def manifest(settings: Settings) -> Manifest:
    return Manifest.model_validate_json(settings.manifest.read_bytes())


def test_empty_migration_restart_and_readonly(
    settings: Settings, manifest: Manifest
) -> None:
    with pytest.raises(OperationalError), reader(settings):
        pass
    assert not settings.database.exists()
    with (
        pytest.raises(DatabaseError, match="run database migrations"),
        writer(settings),
    ):
        pass
    migrate(settings)
    migrate(settings)
    with writer(settings) as engine, engine.begin() as connection:
        repository = Repository(connection, Namespace.of(manifest))
        repository.register(manifest)
        repository.register(manifest)
        assert connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        names = set(
            connection.exec_driver_sql(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).scalars()
        )
        assert names == {
            *metadata.tables,
            "alembic_version",
            "worker_health",
            "daily_snapshots",
        }

    with reader(settings) as connection:
        repository = Repository(connection, Namespace.of(manifest))
        assert len(repository.read(contracts)) == 5
        assert len(repository.read(deployments)) == 1
        with pytest.raises(OperationalError):
            connection.exec_driver_sql("UPDATE deployments SET version = 9")
        # Even if connection-level query_only is disabled, the OS handle is read-only.
        connection.exec_driver_sql("PRAGMA query_only = OFF")
        with pytest.raises(OperationalError):
            connection.exec_driver_sql("DELETE FROM deployments")


def test_wal_snapshot_and_duplicate_writer(
    settings: Settings, manifest: Manifest
) -> None:
    migrate(settings)
    namespace = Namespace.of(manifest)
    snapshots = SnapshotReader(settings)
    with writer(settings) as engine, snapshots.read() as snapshot:
        assert not Repository(snapshot, namespace).read(deployments)
        with engine.begin() as transaction:
            Repository(transaction, namespace).register(manifest)
        assert not Repository(snapshot, namespace).read(deployments)
        probe = subprocess.run(
            [sys.executable, "-m", "fin_backend", "migrate"],
            env={
                "FIN_DATABASE_PATH": str(settings.database),
                "FIN_ROOT": str(settings.root),
            },
            capture_output=True,
            text=True,
            check=False,
        )
        assert probe.returncode == 1
        assert "database writer is already running" in probe.stderr
    with snapshots.read() as connection:
        assert len(Repository(connection, namespace).read(deployments)) == 1
    # A closed worker releases the lock even though the lock file persists.
    migrate(settings)


def test_reused_reader_rechecks_live_revision(settings: Settings) -> None:
    migrate(settings)
    snapshots = SnapshotReader(settings)
    with snapshots.read() as connection:
        assert connection.exec_driver_sql("PRAGMA query_only").scalar_one() == 1
    with writer(settings) as engine, engine.begin() as transaction:
        transaction.exec_driver_sql("DELETE FROM alembic_version")
    with pytest.raises(DatabaseError, match="migrations"), snapshots.read():
        pass


def pool_values() -> dict[str, Any]:
    return dict(
        pool="flexible",
        apr_bps=500,
        referral_bps=1000,
        lock_duration=0,
        reward_start=1,
        reward_end=31_536_001,
        max_active_positions=10,
        deposits_paused=False,
        min_stake=10**19,
        capacity=5_000_000 * 10**18,
        total_principal=0,
        active_count=0,
        staking_funded=0,
        staking_paid=0,
        referral_funded=0,
        referral_paid=0,
        referral_outstanding=0,
    )


def test_exact_integer_namespaces_and_rollback(
    settings: Settings, manifest: Manifest
) -> None:
    migrate(settings)
    second = manifest.model_copy(update={"deploymentId": "0x" + "99" * 32})
    first_scope, second_scope = Namespace.of(manifest), Namespace.of(second)
    with writer(settings) as engine:
        with engine.begin() as connection:
            for item in (manifest, second):
                repo = Repository(connection, Namespace.of(item))
                repo.register(item)
                repo.insert(pools, **pool_values())
                for identifier, amount in (
                    (1, 0),
                    (2**64 + 1, 2**128 + 1),
                    (UINT256_MAX, UINT256_MAX),
                ):
                    repo.insert(
                        positions,
                        pool="flexible",
                        position_id=identifier,
                        principal=amount,
                        owner=item.deployer,
                        accrued_rewards=0,
                        reward_remainder=0,
                        opened_at=1,
                        unlock_at=1,
                        last_accrual_time=1,
                        closed=False,
                    )
            for invalid in (-1, 2**256, 1.0, "1", True):
                with pytest.raises(StatementError, match="uint256"):
                    repo.insert(pools, **(pool_values() | {"total_principal": invalid}))
            with pytest.raises(ValueError, match="override"):
                repo.insert(pools, **(pool_values() | {"chain_id": 31337}))
            with pytest.raises(IntegrityError):
                connection.exec_driver_sql("UPDATE positions SET principal = '01'")
            with pytest.raises(IntegrityError):
                connection.exec_driver_sql(
                    "UPDATE positions SET principal = ?", (str(2**256),)
                )
            with pytest.raises(IntegrityError):
                connection.exec_driver_sql("UPDATE positions SET owner = upper(owner)")
            with pytest.raises(IntegrityError):
                connection.exec_driver_sql("UPDATE positions SET pool = 'locked'")
        with (
            pytest.raises(RuntimeError, match="interrupt"),
            engine.begin() as connection,
        ):
            connection.execute(
                positions.delete().where(
                    positions.c.deployment_id == second.deploymentId
                )
            )
            raise RuntimeError("interrupt")

    with reader(settings) as connection:
        for scope in (first_scope, second_scope):
            repo = Repository(connection, scope)
            records = repo.read(positions)
            assert {row["position_id"]: row["principal"] for row in records} == {
                1: 0,
                2**64 + 1: 2**128 + 1,
                UINT256_MAX: UINT256_MAX,
            }
            assert {row["deployment_id"] for row in records} == {scope.deployment_id}
        raw = connection.exec_driver_sql(
            "SELECT typeof(principal), principal FROM positions WHERE principal = ?",
            (str(UINT256_MAX),),
        ).all()
        assert [tuple(row) for row in raw] == [("text", str(UINT256_MAX))] * 2

    with sqlite3.connect(settings.database) as connection:
        assert connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_manual_schema_without_revision_is_rejected(settings: Settings) -> None:
    with sqlite3.connect(settings.database) as connection:
        connection.execute("PRAGMA journal_mode = WAL")
    with pytest.raises(DatabaseError, match="not at head"), writer(settings):
        pass
    with pytest.raises(DatabaseError, match="not at head"), reader(settings):
        pass


def test_fake_gateway_injection(settings: Settings, manifest: Manifest) -> None:
    header = Header(
        manifest.setupBlock, manifest.setupBlockHash, manifest.genesisHash, 1
    )

    class FakeReader:
        def __init__(self) -> None:
            self.header = header

        def pool_config(self, pool: PoolKey) -> PoolConfig:
            assert pool == "flexible"
            return PoolConfig(
                manifest.contracts.token.address,
                manifest.contracts.registry.address,
                500,
                1000,
                10**19,
                5_000_000 * 10**18,
                0,
                1,
                31_536_001,
                10,
                False,
                True,
            )

        def budget(self, pool: PoolKey) -> BudgetState:
            raise AssertionError("unexpected budget call")

        def __getattr__(self, name: str) -> Any:
            raise AssertionError(f"unexpected reader call: {name}")

    class FakeGateway:
        def __init__(self) -> None:
            self.manifest = manifest

        def pin(self, number: int, expected_hash: str | None = None) -> BlockReader:
            assert (number, expected_hash) == (header.number, header.hash)
            return FakeReader()

        def __getattr__(self, name: str) -> Any:
            raise AssertionError(f"unexpected gateway call: {name}")

    migrate(settings)
    gateway = FakeGateway()
    register(settings, gateway)
    assert verify(settings, gateway).header == header
