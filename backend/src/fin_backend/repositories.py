"""Transaction-bound, deployment-scoped persistence primitives."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, RowMapping, Table, and_, select
from sqlalchemy.engine import Connection

from fin_backend.deployment import Manifest, encoded
from fin_backend.schema_v1 import SCOPE, contracts, deployments, metadata
from fin_backend.schema_analytics import daily_snapshots


@dataclass(frozen=True)
class Namespace:
    chain_id: int
    deployment_id: str

    @classmethod
    def of(cls, manifest: Manifest) -> "Namespace":
        return cls(manifest.chainId, manifest.deploymentId)


class Repository:
    """Repositories never commit; one caller transaction owns a set of changes."""

    def __init__(self, connection: Connection, namespace: Namespace) -> None:
        self.connection = connection
        self.namespace = namespace

    def _scope(self, table: Table) -> ColumnElement[bool]:
        if (
            metadata.tables.get(table.name) is not table
            and table is not daily_snapshots
        ):
            raise ValueError("expected a FIN persistence table")
        return and_(
            table.c.chain_id == self.namespace.chain_id,
            table.c.deployment_id == self.namespace.deployment_id,
        )

    def read(self, table: Table, *conditions: ColumnElement[bool]) -> list[RowMapping]:
        return list(
            self.connection.execute(
                select(table).where(self._scope(table), *conditions)
            ).mappings()
        )

    def insert(self, table: Table, **values: Any) -> None:
        self._scope(table)
        if set(SCOPE) & values.keys():
            raise ValueError("cannot override repository namespace")
        self.connection.execute(
            table.insert().values(
                chain_id=self.namespace.chain_id,
                deployment_id=self.namespace.deployment_id,
                **values,
            )
        )

    def register(self, manifest: Manifest) -> None:
        if self.namespace != Namespace.of(manifest):
            raise ValueError("manifest namespace mismatch")
        data = encoded(manifest.model_dump()).decode("ascii")
        existing = self.read(deployments)
        if existing:
            if existing[0]["manifest_json"] != data:
                raise ValueError("conflicting deployment manifest")
            return
        self.insert(
            deployments,
            version=manifest.deploymentVersion,
            genesis_hash=manifest.genesisHash,
            setup_block=manifest.setupBlock,
            manifest_json=data,
        )
        for role, contract in manifest.contracts.model_dump().items():
            self.insert(
                contracts,
                role=role,
                address=contract["address"],
                deployment_block=contract["deploymentBlock"],
                deployment_block_hash=contract["deploymentBlockHash"],
                abi_path=contract["abiPath"],
                abi_hash=contract["abiHash"],
                runtime_code_hash=contract["runtimeCodeHash"],
            )
