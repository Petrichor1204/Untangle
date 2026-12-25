"""
Bring the database schema up to date. Run before starting the API:

    python db_upgrade.py

Databases created before Alembic (by Base.metadata.create_all plus the old
startup ALTERs) are stamped at the baseline revision first, so their existing
tables aren't re-created.
"""
from pathlib import Path

from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import Engine, inspect, text

load_dotenv()

from database import migration_connection  # noqa: E402  needs .env loaded first

BASELINE_REVISION = "b3163e2c5091"

# Columns the pre-Alembic startup code added to intake_sessions over time.
LEGACY_INTAKE_COLUMNS = {
    "stylist_note": "TEXT",
    "adjusted_price_min": "REAL",
    "adjusted_price_max": "REAL",
    "appointment_at": "DATETIME",
    "reminder_sent_at": "DATETIME",
    "followup_sent_at": "DATETIME",
}


def _alembic_config() -> Config:
    return Config(str(Path(__file__).with_name("alembic.ini")))


def _adopt_legacy_database(engine: Engine, cfg: Config) -> bool:
    tables = set(inspect(engine).get_table_names())
    if "alembic_version" in tables or "users" not in tables:
        return False

    existing = {c["name"] for c in inspect(engine).get_columns("intake_sessions")}
    with engine.begin() as conn:
        for col, ddl_type in LEGACY_INTAKE_COLUMNS.items():
            if col not in existing:
                conn.execute(text(f"ALTER TABLE intake_sessions ADD COLUMN {col} {ddl_type}"))
        cfg.attributes["connection"] = conn
        command.stamp(cfg, BASELINE_REVISION)
    return True


def upgrade_database(engine: Engine) -> None:
    cfg = _alembic_config()
    if _adopt_legacy_database(engine, cfg):
        print(f"Adopted existing database at baseline revision {BASELINE_REVISION}")
    with migration_connection(engine) as conn:
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


if __name__ == "__main__":
    from database import engine

    upgrade_database(engine)
