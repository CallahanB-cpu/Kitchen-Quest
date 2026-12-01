"""Explicitly enabled PostgreSQL checks, each using its own disposable schema."""
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import unittest

from sqlalchemy import create_engine, func, select
from sqlalchemy.engine import make_url
from sqlalchemy.schema import CreateSchema, DropSchema

from tests import test_backend_api as api_tests
from tests import test_migrations as migration_tests

TEST_URL = os.environ.get("KITCHEN_QUEST_TEST_DATABASE_URL")


def isolated_schema(test):
    url = make_url(TEST_URL)
    if url.get_backend_name() != "postgresql":
        raise ValueError("KITCHEN_QUEST_TEST_DATABASE_URL must point to a PostgreSQL test database")
    base = create_engine(url)
    schema = "kitchen_quest_test_" + uuid4().hex
    with base.begin() as db:
        db.execute(CreateSchema(schema))
    def cleanup():
        try:
            with base.begin() as db:
                db.execute(DropSchema(schema, cascade=True))
        finally:
            base.dispose()
    test.addCleanup(cleanup)
    return url.update_query_dict({"options": "-csearch_path=" + schema})


@unittest.skipUnless(TEST_URL, "Set KITCHEN_QUEST_TEST_DATABASE_URL to run PostgreSQL acceptance checks")
class PostgresApiTests(api_tests.BackendApiTests):
    def make_engine(self):
        url = isolated_schema(self)
        self.url = url.render_as_string(hide_password=False)
        migration_tests.MigrationTests.migrate(self, "upgrade", "head")
        return create_engine(url)

    def test_concurrent_retries_award_xp_only_once(self):
        payload = api_tests.complete_attempt()
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(lambda _: self.submit(payload), range(2)))
        self.assertTrue(all(response.status_code == 200 for response in responses), [r.text for r in responses])
        self.assertEqual(responses[0].json(), responses[1].json())
        with self.sessions() as db:
            self.assertEqual(db.scalar(select(func.count(api_tests.models.Attempt.id))), 1)
        self.assertEqual(self.client.get("/api/progress", headers=self.headers).json()["total_xp"], responses[0].json()["xp_earned"])

    def test_concurrent_distinct_attempts_preserve_both_rewards(self):
        first, second = api_tests.complete_attempt(), api_tests.complete_attempt()
        second["time_taken_seconds"] += 1
        with ThreadPoolExecutor(max_workers=2) as pool:
            responses = list(pool.map(self.submit, (first, second)))
        self.assertTrue(all(response.status_code == 200 for response in responses), [r.text for r in responses])
        progress = self.client.get("/api/progress", headers=self.headers).json()
        self.assertEqual(progress["total_xp"], sum(r.json()["xp_earned"] for r in responses))
        self.assertEqual(progress["challenges"][0]["attempts_count"], 2)
        self.assertEqual(progress["total_stars"], 3)


@unittest.skipUnless(TEST_URL, "Set KITCHEN_QUEST_TEST_DATABASE_URL to run PostgreSQL migration checks")
class PostgresMigrationTests(migration_tests.MigrationTests):
    def setUp(self):
        self.url = isolated_schema(self).render_as_string(hide_password=False)
