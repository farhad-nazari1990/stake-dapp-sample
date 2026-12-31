"""Keep operational state separate from rebuildable financial projections."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""CREATE TABLE worker_health (
        chain_id INTEGER NOT NULL, deployment_id TEXT NOT NULL,
        head INTEGER, last_success INTEGER, verified_hash TEXT, reason TEXT,
        PRIMARY KEY(chain_id, deployment_id),
        FOREIGN KEY(chain_id, deployment_id) REFERENCES deployments(chain_id, deployment_id) ON DELETE CASCADE
    )""")


def downgrade() -> None:
    op.drop_table("worker_health")
