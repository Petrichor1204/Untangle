"""
The Alembic history must produce exactly the schema the models describe, and
databases created before Alembic must be adopted without losing data.
"""
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

import db_upgrade
import models  # noqa: F401
from database import Base


def _schema_diff(engine):
    with engine.connect() as conn:
        ctx = MigrationContext.configure(conn, opts={"compare_type": True})
        return compare_metadata(ctx, Base.metadata)


def _revision(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT version_num FROM alembic_version")).scalar()


def test_fresh_database_matches_models(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'fresh.db'}")
    db_upgrade.upgrade_database(engine)

    assert _schema_diff(engine) == []
    assert _revision(engine) == db_upgrade.BASELINE_REVISION


def test_upgrade_is_repeatable(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'twice.db'}")
    db_upgrade.upgrade_database(engine)
    db_upgrade.upgrade_database(engine)

    assert _schema_diff(engine) == []


def test_pre_alembic_database_is_adopted(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'legacy.db'}")
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        # An old database from before follow-up emails existed.
        conn.execute(text("ALTER TABLE intake_sessions DROP COLUMN followup_sent_at"))
        conn.execute(text(
            "INSERT INTO users (id, email, password_hash, name, role) "
            "VALUES ('u1', 'old@example.com', 'x', 'Old Stylist', 'stylist')"
        ))

    db_upgrade.upgrade_database(engine)

    columns = {c["name"] for c in inspect(engine).get_columns("intake_sessions")}
    assert "followup_sent_at" in columns
    assert _revision(engine) == db_upgrade.BASELINE_REVISION
    with engine.connect() as conn:
        assert conn.execute(text("SELECT email FROM users")).scalar() == "old@example.com"
