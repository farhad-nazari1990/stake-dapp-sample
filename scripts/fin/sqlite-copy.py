"""Take a SQLite online backup or restore into a new database."""

import argparse
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import tempfile

from fin_backend.database import exclusive_writer, reader
from fin_backend.settings import Settings


def copy_database(source: Path, target: Path) -> None:
    if target.exists():
        raise FileExistsError("destination already exists")
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        staged = Path(scratch) / "copy.sqlite3"
        with (
            closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as src,
            closing(sqlite3.connect(staged)) as dst,
        ):
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("SQLite integrity check failed")
            if dst.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("SQLite foreign key check failed")
            if dst.execute("PRAGMA journal_mode=WAL").fetchone() != ("wal",):
                raise ValueError("could not enable WAL")
        staged.chmod(0o600)
        with reader(Settings(database_path=staged)):
            pass  # Require the packaged migration revision on both backup and restore.
        with staged.open("rb") as handle:
            os.fsync(handle.fileno())
        os.link(staged, target)  # Atomic publication, fails if a destination appeared.
        directory = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("backup", "restore"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    database = Settings.from_env().database
    try:
        if args.action == "backup":
            copy_database(database, args.file.resolve())
        else:
            with exclusive_writer(database):
                copy_database(args.file.resolve(), database)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        parser.exit(1, f"SQLite {args.action} failed: {exc}\n")
    print(f"SQLite {args.action} complete")


if __name__ == "__main__":
    main()
