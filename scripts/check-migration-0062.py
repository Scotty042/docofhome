"""Exercise 0061 -> 0062 -> 0061 -> 0062 and preserve module selections."""
import os
import sqlite3
import subprocess
import sys
import tempfile
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='docofhome-0062-') as directory:
    env = {**os.environ, 'JARVIS_DATA_DIR': directory}
    def migrate(target: str, direction: str = 'upgrade') -> None:
        subprocess.run([sys.executable, '-m', 'alembic', direction, target],
                       cwd=ROOT / 'backend', env=env, check=True, capture_output=True)
    migrate('0061')
    database = Path(directory) / 'database/jarvis.sqlite3'
    # Seed the historical schema directly; the current ORM's audit columns only
    # exist after 0065 and must not be used before the upgrade under test.
    with closing(sqlite3.connect(database)) as db, db:
        db.execute(
            "INSERT INTO application_settings (id, installation_name, language, timezone, theme, "
            "enabled_modules_json, main_menu_modules_json, online_product_image_search_enabled, "
            "product_image_source_wikimedia_enabled, product_image_source_duckduckgo_enabled, "
            "created_at, updated_at) VALUES (1, 'Test', 'de', 'Europe/Berlin', 'dark', "
            "?, ?, 0, 1, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
            ('["assets"]', '["assets"]'),
        )
    migrate('0062')
    with closing(sqlite3.connect(database)) as db, db:
        assert db.execute('SELECT version_num FROM alembic_version').fetchone()[0] == '0062'
        values = db.execute('SELECT enabled_modules_json, main_menu_modules_json FROM application_settings').fetchone()
        import json
        assert all(json.loads(v) == ['assets', 'time_tracking'] for v in values)
        db.execute("INSERT INTO work_intervals VALUES ('a','123','K','',1,NULL,1,0)")
        try:
            db.execute("INSERT INTO work_intervals VALUES ('b','456','K','',2,NULL,1,0)")
        except sqlite3.IntegrityError:
            pass
        else:
            raise AssertionError('Two running intervals were accepted')
    migrate('0061', 'downgrade')
    with closing(sqlite3.connect(database)) as db, db:
        assert json.loads(db.execute('SELECT enabled_modules_json FROM application_settings').fetchone()[0]) == ['assets']
    migrate('0062')
print('Migration 0062: upgrade, downgrade, module decisions and single timer verified.')
