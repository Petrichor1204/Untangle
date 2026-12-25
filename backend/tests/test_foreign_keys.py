"""
Links between tables must point to real rows. SQLite only checks this when
foreign keys are turned on, which database.py does for every connection.
"""
import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import String, create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import database
import models


def _add_stylist(db):
    """Save a user, their profile and one service."""
    db.add(models.User(id="u1", email="ama@example.com", password_hash="x", name="Ama", role="stylist"))
    db.flush()
    db.add(models.StylistProfile(id="p1", user_id="u1", slug="ama"))
    db.flush()
    db.add(models.Service(id="s1", stylist_id="p1", name="Braids", base_price=100, base_time_hours=3))
    db.commit()


def test_app_engine_enforces_foreign_keys():
    # Checks the engine the app really uses, not the separate test one.
    with database.engine.connect() as conn:
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1


def test_profile_without_real_user_is_rejected(db):
    db.add(models.StylistProfile(id="p1", user_id="no-such-user", slug="ghost"))

    with pytest.raises(IntegrityError, match="FOREIGN KEY"):
        db.commit()

    db.rollback()
    assert db.query(models.StylistProfile).count() == 0


def test_deleting_booked_service_keeps_the_intake(client, db):
    # Go through the API, since that is how stylists delete services.
    signup = client.post("/auth/register", json={
        "name": "Ama", "email": "ama@example.com", "password": "Passw0rd1", "slug": "ama",
    })
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}
    service = client.post("/services", headers=headers, json={
        "name": "Braids", "base_price": 100, "base_time_hours": 3,
    }).json()
    started = client.post("/intake/ama/start", json={
        "client_name": "Efua", "client_email": "efua@example.com", "service_id": service["id"],
    })
    assert started.status_code == 200

    deleted = client.delete(f"/services/{service['id']}", headers=headers)

    assert deleted.status_code == 200
    # The client's request survives, but no longer points to a service.
    intake = db.query(models.IntakeSession).one()
    assert intake.client_name == "Efua"
    assert intake.service_id is None


def test_migration_can_rebuild_a_table_other_rows_point_to(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'rebuild.db'}")
    database.enable_sqlite_foreign_keys(engine)
    database.Base.metadata.create_all(engine)
    with Session(engine) as db:
        _add_stylist(db)

    with database.migration_connection(engine) as conn:
        operations = Operations(MigrationContext.configure(conn))
        # "always" forces the drop-and-rebuild that real column changes need.
        with operations.batch_alter_table("users", recreate="always") as batch:
            batch.alter_column("name", existing_type=String(), nullable=True)

    with engine.connect() as conn:
        # No data was lost, every link is intact, and enforcement is back on.
        assert conn.execute(text("SELECT user_id FROM stylist_profiles")).scalar() == "u1"
        assert conn.execute(text("SELECT id FROM users")).scalar() == "u1"
        assert conn.exec_driver_sql("PRAGMA foreign_key_check").all() == []
        assert conn.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    engine.dispose()
