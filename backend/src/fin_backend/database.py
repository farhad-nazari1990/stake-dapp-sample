"""SQLite connections, migrations and one process-wide writer per database."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import fcntl
import sqlite3

from alembic import command
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Connection, Engine

from fin_backend.settings import Settings


class DatabaseError(RuntimeError):
    pass


class WriterBusy(DatabaseError):
    pass


@contextmanager
def exclusive_writer(path: Path) -> Iterator[None]:
    path = path.resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Keep this inode on disk: deleting it while another process holds it breaks locking.
    with path.with_name(path.name + ".writer.lock").open("ab") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise WriterBusy("database writer is already running") from None
        yield


def _engine(settings: Settings, *, readonly: bool) -> Engine:
    path = settings.database
    if not readonly:
        path.parent.mkdir(parents=True, exist_ok=True)
    uri = f"{path.as_uri()}?mode={'ro' if readonly else 'rwc'}"

    def open_connection() -> sqlite3.Connection:
        connection = sqlite3.connect(
            uri, uri=True, isolation_level=None, check_same_thread=False
        )
        try:
            connection.execute(f"PRAGMA busy_timeout = {settings.busy_timeout_ms}")
            connection.execute("PRAGMA foreign_keys = ON")
            if readonly:
                connection.execute("PRAGMA query_only = ON")
                mode = connection.execute("PRAGMA journal_mode").fetchone()[0]
            else:
                mode = connection.execute("PRAGMA journal_mode = WAL").fetchone()[0]
            if mode != "wal":
                raise DatabaseError("database is not in WAL mode")
        except BaseException:
            connection.close()
            raise
        return connection

    engine = create_engine("sqlite://", creator=open_connection)

    @event.listens_for(engine, "begin")
    def begin(connection: Connection) -> None:
        connection.exec_driver_sql("BEGIN" if readonly else "BEGIN IMMEDIATE")

    return engine


def migration_config(settings: Settings) -> Config:
    config = Config()
    config.set_main_option(
        "script_location", str(settings.root / "backend/alembic").replace("%", "%%")
    )
    return config


def _check_revision(connection: Connection, settings: Settings) -> None:
    expected = set(ScriptDirectory.from_config(migration_config(settings)).get_heads())
    current = set(MigrationContext.configure(connection).get_current_heads())
    if not expected or current != expected:
        raise DatabaseError("database migrations are not at head")


def migrate(settings: Settings) -> None:
    with exclusive_writer(settings.database):
        engine = _engine(settings, readonly=False)
        try:
            with engine.begin() as connection:
                config = migration_config(settings)
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
                _check_revision(connection, settings)
        finally:
            engine.dispose()


@contextmanager
def writer(settings: Settings) -> Iterator[Engine]:
    """Hold this context for the worker's lifetime, not just one transaction."""
    with exclusive_writer(settings.database):
        if not settings.database.is_file():
            raise DatabaseError("run database migrations before starting the writer")
        engine = _engine(settings, readonly=False)
        try:
            with engine.connect() as connection:
                _check_revision(connection, settings)
            yield engine
        finally:
            engine.dispose()


@contextmanager
def reader(settings: Settings) -> Iterator[Connection]:
    """Provide a query-only WAL snapshot, without initializing a missing DB."""
    engine = _engine(settings, readonly=True)
    try:
        with engine.begin() as connection:
            _check_revision(connection, settings)
            yield connection
    finally:
        engine.dispose()
