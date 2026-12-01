"""Run actual Alembic upgrades on fresh and previous-release SQLite schemas."""
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parents[1]


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.url = "sqlite:///" + (Path(self.temp.name) / "migration.db").as_posix()

    def migrate(self, direction, revision):
        env = {**os.environ, "DATABASE_URL": self.url, "PYTHONPATH": str(ROOT / "backend")}
        result = subprocess.run([sys.executable, "-m", "alembic", "-c", str(ROOT / "backend/alembic.ini"), direction, revision],
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fresh_database_upgrades_to_head(self):
        self.migrate("upgrade", "head")
        engine = create_engine(self.url)
        try:
            with engine.connect() as db:
                self.assertEqual(db.scalar(text("SELECT version_num FROM alembic_version")), "c82a45f019e3")
            columns = {c["name"] for c in inspect(engine).get_columns("attempts")}
            self.assertTrue({"request_hash", "result_json"} <= columns)
        finally:
            engine.dispose()

    def test_previous_release_data_survives_upgrade_and_downgrade(self):
        self.migrate("upgrade", "b7d2e4f19a60")
        engine = create_engine(self.url)
        try:
            with engine.begin() as db:
                db.execute(text("INSERT INTO users (id, username, password_hash, role) VALUES (1, 'saved_chef', 'hash', 'user')"))
                db.execute(text("INSERT INTO user_progress (user_id, total_xp, current_level, rank_title) VALUES (1, 100, 2, 'Commis Chef')"))
        finally:
            engine.dispose()

        self.migrate("upgrade", "head")
        self.migrate("downgrade", "b7d2e4f19a60")
        self.migrate("upgrade", "head")
        engine = create_engine(self.url)
        try:
            with engine.connect() as db:
                self.assertEqual(db.scalar(text("SELECT total_xp FROM user_progress WHERE user_id=1")), 100)
                self.assertEqual(db.scalar(text("SELECT username FROM users WHERE id=1")), "saved_chef")
        finally:
            engine.dispose()

    def test_legacy_unversioned_database_can_be_adopted_without_data_loss(self):
        self.migrate("upgrade", "b7d2e4f19a60")
        engine = create_engine(self.url)
        try:
            with engine.begin() as db:
                db.execute(text("INSERT INTO users (id, username, password_hash, role) VALUES (1, 'legacy_chef', 'hash', 'user')"))
                db.execute(text("DROP TABLE alembic_version"))
        finally:
            engine.dispose()
        self.migrate("upgrade", "head")
        engine = create_engine(self.url)
        try:
            with engine.connect() as db:
                self.assertEqual(db.scalar(text("SELECT username FROM users WHERE id=1")), "legacy_chef")
        finally:
            engine.dispose()
