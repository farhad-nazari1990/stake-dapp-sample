from alembic import context

from fin_backend.schema_v1 import metadata

connection = context.config.attributes.get("connection")
if connection is None:
    raise RuntimeError(
        "Run python -m fin_backend migrate to acquire the database writer lock"
    )
context.configure(
    connection=connection, target_metadata=metadata, transactional_ddl=True
)
with context.begin_transaction():
    context.run_migrations()
