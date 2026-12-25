import os
from contextlib import contextmanager

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./untangle.db")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)


def enable_sqlite_foreign_keys(engine):
    """Make SQLite reject rows that point to a parent that doesn't exist.

    SQLite ignores foreign keys unless each new connection turns them on.
    Other databases, such as PostgreSQL, always enforce them.
    """
    if engine.dialect.name != "sqlite":
        return

    @event.listens_for(engine, "connect")
    def _turn_on(dbapi_connection, _connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")


enable_sqlite_foreign_keys(engine)


@contextmanager
def migration_connection(engine):
    """Open a transaction for migrations, with SQLite foreign keys paused.

    Alembic changes SQLite tables by dropping and rebuilding them. With foreign
    keys on, dropping a table that other rows point to would fail.
    """
    is_sqlite = engine.dialect.name == "sqlite"
    with engine.connect() as conn:
        if is_sqlite:
            # SQLite ignores this setting inside a transaction, so set it first.
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            conn.commit()
        try:
            with conn.begin():
                yield conn
        finally:
            if is_sqlite:
                # The connection may be reused, so turn enforcement back on.
                conn.exec_driver_sql("PRAGMA foreign_keys=ON")
                conn.commit()


SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
