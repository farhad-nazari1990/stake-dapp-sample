"""Persistence, chain verification and canonical ingestion commands."""

import argparse
import json
import logging
import signal
from threading import Event

from fin_backend.database import DatabaseError, migrate, reader, writer
from fin_backend.deployment import DeploymentError, Manifest, encoded
from fin_backend.gateway import BlockReader, Gateway, RpcError, Web3Gateway
from fin_backend.repositories import Namespace, Repository
from fin_backend.schema_v1 import deployments
from fin_backend.settings import Settings
from fin_backend.ingestion import IngestionError
from fin_backend.worker import run, health

LOG = logging.getLogger("fin_backend")


def register(settings: Settings, gateway: Gateway) -> None:
    with writer(settings) as engine, engine.begin() as connection:
        Repository(connection, Namespace.of(gateway.manifest)).register(
            gateway.manifest
        )


def verify(settings: Settings, gateway: Gateway) -> BlockReader:
    manifest = gateway.manifest
    with reader(settings) as connection:
        existing = Repository(connection, Namespace.of(manifest)).read(deployments)
        if not existing:
            raise DatabaseError("deployment is not registered")
        if existing[0]["manifest_json"] != encoded(manifest.model_dump()).decode(
            "ascii"
        ):
            raise DatabaseError("stored deployment identity does not match")
    pinned = gateway.pin(manifest.setupBlock, manifest.setupBlockHash)
    # Exercise the pinned read protocol as part of readiness verification.
    pinned.pool_config("flexible")
    return pinned


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("migrate", "register", "verify", "sync", "poll", "rebuild", "status"),
    )
    args = parser.parse_args()
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    LOG.addHandler(handler)
    LOG.propagate = False
    try:
        settings = Settings.from_env()
        LOG.setLevel(settings.log_level)
        if args.action == "migrate":
            migrate(settings)
            LOG.info("migrations_at_head")
            return
        if args.action == "status":
            print(
                json.dumps(
                    health(
                        settings,
                        Manifest.model_validate_json(settings.manifest.read_bytes()),
                    )
                )
            )
            return
        if args.action in ("sync", "poll", "rebuild"):
            stop = None
            if args.action == "poll":
                stopping = Event()

                def request_stop(_signum: int, _frame: object) -> None:
                    stopping.set()

                signal.signal(signal.SIGTERM, request_stop)
                signal.signal(signal.SIGINT, request_stop)
                stop = stopping
            run(
                settings,
                once=args.action != "poll",
                rebuild=args.action == "rebuild",
                stop=stop,
            )
            return
        gateway = Web3Gateway(settings)
        if args.action == "register":
            register(settings, gateway)
            LOG.info("deployment_registered chain=%d", gateway.manifest.chainId)
        else:
            block = verify(settings, gateway).header
            LOG.info(
                "deployment_verified chain=%d block=%d hash=%s",
                gateway.manifest.chainId,
                block.number,
                block.hash,
            )
    except (DatabaseError, DeploymentError, RpcError, IngestionError) as exc:
        LOG.error("operation_failed action=%s reason=%s", args.action, exc)
        raise SystemExit(1) from None
    except Exception as exc:
        # Third-party exceptions may contain credentials, URLs or raw RPC payloads.
        LOG.error("operation_failed action=%s type=%s", args.action, type(exc).__name__)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
