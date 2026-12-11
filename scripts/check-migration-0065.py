"""Verify recurrence compatibility and immutable audit upgrades for migration 0065."""

import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

with tempfile.TemporaryDirectory(prefix="docofhome-0065-") as directory:
    env = {**os.environ, "JARVIS_DATA_DIR": directory}

    def migrate(target: str, direction: str = "upgrade") -> None:
        subprocess.run(
            [sys.executable, "-m", "alembic", direction, target],
            cwd=ROOT / "backend",
            env=env,
            check=True,
            capture_output=True,
        )

    migrate("0064")
    database = Path(directory) / "database/jarvis.sqlite3"
    with closing(sqlite3.connect(database)) as db, db:
        work_sql = """
            INSERT INTO work_items (
                id, item_type, activity_kind, title, recurrence_days, recurrence_mode,
                calendar_months, calendar_day, calendar_last_day, priority, status,
                created_at, updated_at
            ) VALUES (?, ?, 'maintenance', ?, ?, ?, ?, ?, 0, 'normal', 'open', ?, ?)
        """
        timestamp = "2026-12-01 12:00:00"
        db.execute(
            work_sql,
            ("1" * 32, "maintenance", "Sieben-Tage-Plan", 7, "interval", None, None, timestamp, timestamp),
        )
        db.execute(
            work_sql,
            ("2" * 32, "maintenance", "Jahresplan", None, "calendar", 12, 1, timestamp, timestamp),
        )
        db.execute(
            """
            INSERT INTO audit_events (id, object_type, object_id, action, change_json, created_at)
            VALUES (?, 'work_items', ?, 'create', '{}', ?)
            """,
            ("a" * 32, "1" * 32, timestamp),
        )
        db.execute(
            "INSERT INTO work_item_events (id, work_item_id, event_type, note, occurred_at, created_at) "
            "VALUES (?, ?, 'completed', 'Bestandshistorie', ?, ?)",
            ("b" * 32, "1" * 32, timestamp, timestamp),
        )

    migrate("head")
    with closing(sqlite3.connect(database)) as db, db:
        assert db.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0065"
        rows = db.execute(
            "SELECT title, recurrence_interval, recurrence_unit, recurrence_basis "
            "FROM work_items ORDER BY title"
        ).fetchall()
        assert rows == [
            ("Jahresplan", 1, "years", "completion"),
            ("Sieben-Tage-Plan", 7, "days", "completion"),
        ]
        assert db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == 1
        assert db.execute("SELECT note FROM work_item_events").fetchone() == ("Bestandshistorie",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        for statement in (
            "UPDATE audit_events SET action='tampered'",
            "DELETE FROM audit_events",
            "INSERT OR REPLACE INTO audit_events (id, object_type, object_id, action, change_json, created_at) "
            "SELECT id, object_type, object_id, 'tampered', change_json, created_at FROM audit_events",
        ):
            try:
                db.execute(statement)
            except sqlite3.IntegrityError:
                pass
            else:
                raise AssertionError("Immutable audit trigger did not reject mutation")

    # Exercise the real application with the migrated schema, not only metadata.create_all().
    scenario = '''
from datetime import UTC, datetime
from sqlmodel import Session
from app.db.session import engine
from app.schemas.work import WorkCompletionWrite, WorkItemWrite
from app.services.work import WorkService
with Session(engine) as session:
    service = WorkService(session)
    item = service.create(WorkItemWrite(item_type="task", title="Neuer Termin", recurrence_interval=2,
                                       recurrence_unit="weeks", recurrence_basis="scheduled",
                                       due_at=datetime(2026, 12, 11, 12, tzinfo=UTC)))
    item = service.complete(item.id, WorkCompletionWrite(occurred_at=datetime(2026, 12, 12, 12, tzinfo=UTC)))
    assert item.status.value == "open" and item.due_at == datetime(2026, 12, 25, 12, tzinfo=UTC)
    assert service.history(item.id).stats.count == 1
'''
    subprocess.run([sys.executable, "-c", scenario], cwd=ROOT / "backend", env=env, check=True)
    with closing(sqlite3.connect(database)) as db, db:
        audit_count = db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        assert audit_count >= 4
        assert db.execute("SELECT COUNT(*) FROM work_item_events").fetchone()[0] == 2
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []

    migrate("0064", "downgrade")
    migrate("head")
    with closing(sqlite3.connect(database)) as db, db:
        assert db.execute(
            "SELECT recurrence_interval, recurrence_unit FROM work_items WHERE title='Jahresplan'"
        ).fetchone() == (1, "years")
        assert db.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0] == audit_count
        assert db.execute("SELECT COUNT(*) FROM work_item_events").fetchone()[0] == 2
        assert db.execute("SELECT note FROM work_item_events WHERE id=?", ("b" * 32,)).fetchone() == ("Bestandshistorie",)
        assert db.execute("SELECT recurrence_mode FROM work_items WHERE title='Neuer Termin'").fetchone() == ("none",)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []

print("Migration 0065: recurrence data, no audit backfill, immutability and reupgrade verified.")
