from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import REAL, Engine, Float

load_dotenv()

from database import Base, engine, migration_connection  # noqa: E402
import models  # noqa: E402,F401  registers tables on Base.metadata

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def _compare_type(context, inspected_column, metadata_column, inspected_type, metadata_type):
    # Pre-Alembic SQLite databases have REAL where the models say Float; same storage.
    if isinstance(inspected_type, REAL) and isinstance(metadata_type, Float):
        return False
    return None


def run_migrations_offline() -> None:
    context.configure(
        url=str(engine.url),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Callers (tests, db_upgrade.py) may hand us an existing connection.
    connectable = config.attributes.get("connection") or engine

    def _run(connection):
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=_compare_type,
            # SQLite can't ALTER most column properties; batch mode rebuilds the table.
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()

    if isinstance(connectable, Engine):
        with migration_connection(connectable) as connection:
            _run(connection)
    else:
        _run(connectable)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
