"""Scoped canonical history recovery and verified worker lifecycle."""

import json
import logging
import time
from contextlib import nullcontext
from collections.abc import Callable
from threading import Event as StopEvent
from typing import Any
from sqlalchemy import select, text
from sqlalchemy.engine import Connection, Engine

from fin_backend.database import reader, writer
from fin_backend.deployment import Manifest, encoded
from fin_backend.gateway import ChainLog, Gateway, Header, RpcError, Web3Gateway
from fin_backend.ingestion import EventRepository, IngestionError, Ingestor, Event
from fin_backend.projection import DERIVED, Projector, check, reconcile, snapshot
from fin_backend.repositories import Namespace
from fin_backend.schema_v1 import block_headers, checkpoints, deployments, raw_events
from fin_backend.settings import Settings

LOG = logging.getLogger(__name__)


def report(
    repo: EventRepository,
    reason: str | None,
    head: int | None = None,
    verified: str | None = None,
) -> None:
    repo.connection.execute(
        text("""
        INSERT INTO worker_health(chain_id,deployment_id,head,last_success,verified_hash,reason)
        VALUES(:chain,:deployment,:head,:success,:verified,:reason)
        ON CONFLICT(chain_id,deployment_id) DO UPDATE SET
        head=coalesce(excluded.head,head), last_success=coalesce(excluded.last_success,last_success),
        verified_hash=coalesce(excluded.verified_hash,verified_hash),reason=excluded.reason
        """),
        dict(
            chain=repo.namespace.chain_id,
            deployment=repo.namespace.deployment_id,
            head=head,
            success=int(time.time()) if verified else None,
            verified=verified,
            reason=reason,
        ),
    )


def health(
    settings: Settings,
    manifest: Manifest,
    now: int | None = None,
    *,
    snapshot: Connection | None = None,
) -> dict[str, Any]:
    with reader(settings) if snapshot is None else nullcontext(snapshot) as connection:
        repo = EventRepository(connection, Namespace.of(manifest))
        state = (
            connection.execute(
                text(
                    "SELECT * FROM worker_health WHERE chain_id=:chain AND deployment_id=:deployment"
                ),
                dict(chain=manifest.chainId, deployment=manifest.deploymentId),
            )
            .mappings()
            .first()
        )
        checkpoint = repo.checkpoint()
        timestamp = None
        if checkpoint:
            timestamp = repo.read(
                block_headers, block_headers.c.number == checkpoint[0]
            )[0]["timestamp"]
        success = state["last_success"] if state else None
        reason = state["reason"] if state else "not verified"
        head = state["head"] if state else None
        age = (
            (int(time.time()) if now is None else now) - success
            if success is not None
            else None
        )
        verified = bool(
            state and checkpoint and state["verified_hash"] == checkpoint[1]
        )
        stale = not verified or bool(reason) or age is None or age > 180
        return dict(
            head=head,
            indexedBlock=checkpoint[0] if checkpoint else None,
            indexedHash=checkpoint[1] if checkpoint else None,
            lag=max(0, head - checkpoint[0])
            if head is not None and checkpoint
            else None,
            dataAsOf=timestamp,
            lastSuccessfulPoll=success,
            degradedReason=reason,
            reconciled=verified and not reason,
            verifiedSnapshot=verified,
            stale=stale,
            ready=not stale,
        )


def replay(repo: EventRepository, ingestor: Ingestor, until: int | None) -> None:
    for table in DERIVED:
        repo.connection.execute(table.delete().where(repo._scope(table)))
    repo.connection.execute(checkpoints.delete().where(repo._scope(checkpoints)))
    cutoff = ingestor.first - 1 if until is None else until
    repo.connection.execute(
        block_headers.delete().where(
            repo._scope(block_headers), block_headers.c.number > cutoff
        )
    )
    if until is None:
        return
    parent = ingestor.header(ingestor.first - 1)
    projector = Projector(ingestor.gateway.manifest)
    query = (
        select(block_headers)
        .where(repo._scope(block_headers))
        .order_by(block_headers.c.number)
    )
    for row in repo.connection.execute(query).mappings():
        header = Header(
            row["number"], row["hash"], row["parent_hash"], row["timestamp"]
        )
        check(
            header.number == parent.number + 1 and header.parent_hash == parent.hash,
            "broken replay history",
        )
        changed: Event | None = None
        logs = (
            select(raw_events)
            .where(repo._scope(raw_events), raw_events.c.block_number == header.number)
            .order_by(raw_events.c.tx_index, raw_events.c.log_index)
        )
        for item in repo.connection.execute(logs).mappings():
            log = ChainLog(
                item["address"],
                header.number,
                item["block_hash"],
                item["tx_hash"],
                item["tx_index"],
                item["log_index"],
                tuple(json.loads(item["topics_json"])),
                item["data"],
                False,
            )
            event = ingestor.decoder.decode(log, header)
            projector(repo, event)
            if not event.standard:
                changed = event
        if changed:
            snapshot(repo, changed)
        parent = header
    check(parent == ingestor.header(until), "changed replay tip")
    repo.advance(parent)


def recover(
    engine: Engine, ingestor: Ingestor, settings: Settings, head: Header, rebuild: bool
) -> None:
    manifest = ingestor.gateway.manifest
    with engine.connect() as connection:
        repo = EventRepository(connection, ingestor.namespace)
        registered = repo.read(deployments)
        check(
            bool(registered)
            and registered[0]["manifest_json"]
            == encoded(manifest.model_dump()).decode(),
            "deployment registration mismatch",
        )
        checkpoint = repo.checkpoint()
        if not checkpoint:
            return
        height, block_hash = checkpoint
        # Task 08 databases have raw history but no projection marker.
        initialized = connection.execute(
            text(
                "SELECT 1 FROM worker_health WHERE chain_id=:chain AND deployment_id=:deployment AND verified_hash IS NOT NULL"
            ),
            dict(chain=manifest.chainId, deployment=manifest.deploymentId),
        ).scalar()
        canonical = height <= head.number and ingestor.header(height).hash == block_hash
        if canonical and not rebuild and initialized:
            return
    with engine.begin() as connection:
        report(
            EventRepository(connection, ingestor.namespace), "rebuilding", head.number
        )
    ancestor: int | None = height if canonical else None
    if not canonical:
        with engine.connect() as connection:
            repo = EventRepository(connection, ingestor.namespace)
            for number in range(
                min(head.number, height - 1), max(ingestor.first - 1, height - 65), -1
            ):
                rows = repo.read(block_headers, block_headers.c.number == number)
                if rows and rows[0]["hash"] == ingestor.header(number).hash:
                    ancestor = number
                    break
    if ancestor is None:
        validated = Web3Gateway(settings)
        check(validated.manifest == manifest, "deployment changed during deep recovery")
        ingestor.gateway = validated
    with engine.begin() as connection:
        replay(EventRepository(connection, ingestor.namespace), ingestor, ancestor)


def cycle(
    settings: Settings,
    engine: Engine,
    ingestor: Ingestor,
    *,
    rebuild: bool = False,
    exhaustive: bool = False,
) -> int:
    namespace = ingestor.namespace
    head: Header | None = None
    try:
        head = ingestor.gateway.header("latest")
        recover(engine, ingestor, settings, head, rebuild)
        count = ingestor.sync(engine)
        with engine.connect() as connection:
            repo = EventRepository(connection, namespace)
            checkpoint = repo.checkpoint()
            if not checkpoint or checkpoint[0] < ingestor.gateway.manifest.setupBlock:
                raise IngestionError("awaiting confirmed setup")
            number, block_hash = checkpoint
            pinned = ingestor.gateway.pin(number, block_hash)
            reconcile(repo, pinned, ingestor.gateway.manifest, exhaustive=exhaustive)
        head = ingestor.gateway.header("latest")
        target = head.number - ingestor.depth
        check(target >= number, "checkpoint above confirmed head")
        check(
            ingestor.header(target).timestamp - pinned.header.timestamp <= 180,
            "confirmed head lag",
        )
        check(ingestor.header(number) == pinned.header, "changed reconciliation tip")
        with engine.begin() as connection:
            report(
                EventRepository(connection, namespace), None, head.number, block_hash
            )
        return count
    except Exception as exc:
        reason = (
            str(exc)
            if isinstance(exc, (IngestionError, RpcError))
            else type(exc).__name__
        )
        with engine.begin() as connection:
            repo = EventRepository(connection, namespace)
            if repo.read(deployments):
                report(repo, reason, head.number if head else None)
        raise


def run(
    settings: Settings,
    *,
    once: bool,
    rebuild: bool = False,
    factory: Callable[[Settings], Gateway] = Web3Gateway,
    stop: StopEvent | None = None,
) -> None:
    manifest = Manifest.model_validate_json(settings.manifest.read_bytes())
    namespace = Namespace.of(manifest)
    with writer(settings) as engine:
        ingestor = None
        while stop is None or not stop.is_set():
            try:
                if ingestor is None:
                    gateway = factory(settings)
                    check(gateway.manifest == manifest, "deployment changed at startup")
                    ingestor = Ingestor(
                        settings, gateway, Projector(manifest), snapshot
                    )
                count = cycle(settings, engine, ingestor, rebuild=rebuild)
                LOG.info("ingested_events=%d reconciled=true", count)
            except Exception as exc:
                reason = (
                    str(exc)
                    if isinstance(exc, (IngestionError, RpcError))
                    else type(exc).__name__
                )
                if ingestor is None:
                    with engine.begin() as connection:
                        repo = EventRepository(connection, namespace)
                        if repo.read(deployments):
                            report(repo, reason)
                if once:
                    raise
                LOG.warning("poll_failed reason=%s", reason)
                ingestor = None
            if once:
                return
            if stop is None:
                time.sleep(30)
            else:
                stop.wait(30)
