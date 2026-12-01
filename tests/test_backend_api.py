"""HTTP regression checks against a fresh database for every test."""
from copy import deepcopy
import json
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app import main, models
from backend.app.database import Base, get_db
from backend.app.security import create_access_token, hash_password
from gameplay.recipes import get_challenge_by_id


def complete_attempt(challenge_id=1):
    challenge = get_challenge_by_id(challenge_id)
    elapsed = 0.0
    actions = []
    for step in challenge.steps:
        elapsed += 1 + step.target_duration
        parameters = {}
        if step.target_heat:
            parameters.update(heat=step.target_heat.value, duration=step.target_duration)
        actions.append(dict(timestamp=elapsed, station=step.station.value,
                            action_type=step.required_action.value,
                            ingredient_names=step.target_ingredients, parameters=parameters))
    return dict(actions=actions, time_taken_seconds=elapsed + 1)


class BackendApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password_hash = hash_password("test-password-123")

    def make_engine(self):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        @event.listens_for(engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
        return engine

    def setUp(self):
        self.engine = self.make_engine()
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(bind=self.engine)
        def override_db():
            with self.sessions() as db:
                yield db
        main.app.dependency_overrides[get_db] = override_db
        with self.sessions() as db:
            user = models.User(username="chef", password_hash=self.password_hash, role=models.Role.user)
            admin = models.User(username="admin", password_hash=self.password_hash, role=models.Role.admin)
            db.add_all([user, admin])
            db.commit()
            self.user_id, self.admin_id = user.id, admin.id
        self.headers = {"Authorization": "Bearer " + create_access_token(self.user_id)}
        self.admin_headers = {"Authorization": "Bearer " + create_access_token(self.admin_id)}
        self.client = TestClient(main.app)
        self.client.get("/api/challenges", headers=self.headers).raise_for_status()

    def tearDown(self):
        self.client.close()
        main.app.dependency_overrides.clear()
        self.engine.dispose()

    def submit(self, payload=None, challenge_id=1):
        return self.client.post(f"/api/challenges/{challenge_id}/attempts", headers=self.headers,
                                json=payload if payload is not None else complete_attempt(challenge_id))

    def test_authentication_and_registration_normalize_before_validation(self):
        self.assertEqual(self.client.get("/api/progress").status_code, 401)
        self.assertEqual(self.client.get("/api/progress", headers={"Authorization": "Bearer broken"}).status_code, 401)
        for username in ("   ", " a ", "x" * 51):
            with self.subTest(username=username):
                self.assertEqual(self.client.post("/api/auth/register", json=dict(username=username, password="test-password-123")).status_code, 422)
        response = self.client.post("/api/auth/register", json=dict(username="  NewChef  ", password="test-password-123", role="admin"))
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["username"], "newchef")
        self.assertEqual(response.json()["role"], "user")
        self.assertEqual(self.client.post("/api/auth/register", json=dict(username="NEWCHEF", password="test-password-123")).status_code, 409)
        login = self.client.post("/api/auth/login", data=dict(username=" NewChef ", password="test-password-123"))
        self.assertEqual(login.status_code, 200)
        profile = self.client.get("/api/auth/me", headers={"Authorization": "Bearer " + login.json()["access_token"]})
        self.assertEqual(profile.json()["username"], "newchef")

    def test_invalid_attempts_are_rejected_without_rewards(self):
        for change in ({"actions": []}, {"time_taken_seconds": 0}, {"time_taken_seconds": -1},
                       {"actions": [{"station": "nowhere", "action_type": "chop"}]},
                       {"actions": [{"station": "prep", "action_type": "invented"}]}):
            payload = complete_attempt()
            payload.update(change)
            with self.subTest(change=change):
                self.assertEqual(self.submit(payload).status_code, 422)
        for modifier in (lambda p: p["actions"][0].update(timestamp=-1),
                         lambda p: p["actions"][0].update(timestamp=999),
                         lambda p: p["actions"][0].update(ingredient_names=["Unknown food"]),
                         lambda p: p["actions"][2]["parameters"].update(duration=-1),
                         lambda p: p["actions"][2]["parameters"].update(duration=10000)):
            payload = complete_attempt()
            modifier(payload)
            self.assertEqual(self.submit(payload).status_code, 422)
        for value in ("NaN", "Infinity", "-Infinity"):
            # Build the raw JSON explicitly so the HTTP library does not reject it first.
            payload = complete_attempt()
            payload["time_taken_seconds"] = float(value)
            response = self.client.post("/api/challenges/1/attempts", headers={**self.headers, "Content-Type": "application/json"}, content=json.dumps(payload))
            self.assertEqual(response.status_code, 422)
        self.assertEqual(self.client.get("/api/progress", headers=self.headers).json()["total_xp"], 0)

    def test_empty_ingredient_and_missing_duration_logs_cannot_pass(self):
        for modifier in (lambda p: [a.update(ingredient_names=[]) for a in p["actions"]],
                         lambda p: [a["parameters"].pop("duration", None) for a in p["actions"]],
                         lambda p: [a["parameters"].update(heat="off") for a in p["actions"] if "duration" in a["parameters"]],
                         lambda p: p["actions"].pop(0),
                         lambda p: p["actions"].pop(),
                         lambda p: p["actions"][0].update(station="mixing")):
            payload = complete_attempt()
            modifier(payload)
            result = self.submit(payload)
            self.assertEqual(result.status_code, 200, result.text)
            self.assertFalse(result.json()["passed"])
            self.assertEqual(result.json()["stars"], 0)
            self.assertEqual(result.json()["xp_earned"], 0)

    def test_completed_attempt_is_saved_once_and_unlocks_content(self):
        before = self.client.get("/api/challenges", headers=self.headers).json()
        self.assertFalse(next(c for c in before if c["id"] == 3)["unlocked"])
        payload = complete_attempt()
        first = self.submit(payload)
        self.assertEqual(first.status_code, 200, first.text)
        self.assertEqual(first.json()["stars"], 3)
        self.assertTrue(first.json()["leveled_up"])
        retry = self.submit(payload)
        self.assertEqual(retry.json(), first.json())
        progress = self.client.get("/api/progress", headers=self.headers).json()
        self.assertEqual(progress["total_xp"], first.json()["xp_earned"])
        self.assertEqual(progress["total_stars"], 3)
        self.assertEqual(progress["challenges"][0]["attempts_count"], 1)
        self.assertIn(3, progress["unlocked_challenge_ids"])
        self.assertIn("whisk", progress["unlocked_skills"])
        self.assertNotIn("boil", progress["unlocked_skills"])
        with self.sessions() as db:
            self.assertEqual(db.scalar(select(func.count(models.Attempt.id))), 1)
        # A new session can read exactly the saved progress.
        self.assertEqual(self.client.get("/api/progress", headers=self.headers).json(), progress)

    def test_locked_challenge_is_previewable_but_cannot_award_xp(self):
        self.assertEqual(self.submit(challenge_id=4).status_code, 403)
        preview = self.client.get("/api/challenges/4", headers=self.headers).json()
        self.assertFalse(preview["unlocked"])
        self.assertEqual(preview["required_level"], 3)
        with self.sessions() as db:
            row = models.UserProgress(user_id=self.user_id, total_xp=250, current_level=3, rank_title="Chef de Partie")
            db.merge(row)
            db.commit()
        result = self.submit(challenge_id=4)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertTrue(result.json()["passed"])
        self.assertIn("boil", self.client.get("/api/progress", headers=self.headers).json()["unlocked_skills"])

    def test_recipe_crud_roles_validation_and_linked_challenge(self):
        recipe = dict(title="Test soup", servings=2, description="Soup", instructions="Cook", ingredients=[dict(name="Salt", quantity=1, unit="tsp")])
        self.assertEqual(self.client.post("/api/recipes", headers=self.headers, json=recipe).status_code, 403)
        for invalid in ({"title": "  "}, {"title": "x" * 201}, {"servings": -1},
                        {"ingredients": [dict(name=" ", quantity=1, unit="g")]},
                        {"ingredients": [dict(name="Salt", quantity=-1, unit="g")]},
                        {"ingredients": [dict(name="Salt", quantity=0.001, unit="g")]},
                        {"ingredients": [dict(name="Salt", quantity=1, unit="x" * 31)]}):
            payload = {**recipe, **invalid}
            self.assertEqual(self.client.post("/api/recipes", headers=self.admin_headers, json=payload).status_code, 422)
        created = self.client.post("/api/recipes", headers=self.admin_headers, json=recipe)
        self.assertEqual(created.status_code, 201, created.text)
        recipe_id = created.json()["id"]
        challenge = get_challenge_by_id(1).to_dict()
        challenge.update(title="Linked challenge", recipe_id=recipe_id)
        created_challenge = self.client.post("/api/challenges", headers=self.admin_headers, json=challenge)
        self.assertEqual(created_challenge.status_code, 201, created_challenge.text)
        recipe.update(title="Edited soup", ingredients=[dict(name="Salt", quantity=2, unit="tsp")])
        edited = self.client.put(f"/api/recipes/{recipe_id}", headers=self.admin_headers, json=recipe)
        self.assertEqual(edited.status_code, 200, edited.text)
        self.assertEqual(edited.json()["ingredients"][0]["quantity"], 2)
        self.assertEqual(self.client.delete(f"/api/recipes/{recipe_id}", headers=self.headers).status_code, 403)
        self.assertEqual(self.client.delete(f"/api/recipes/{recipe_id}", headers=self.admin_headers).status_code, 204)
        remaining = self.client.get(f"/api/challenges/{created_challenge.json()['id']}", headers=self.headers)
        self.assertIsNone(remaining.json()["recipe_id"])

    def test_challenge_crud_rejects_invalid_content_and_non_admin_writes(self):
        payload = get_challenge_by_id(1).to_dict()
        payload["title"] = "New lesson"
        for method, path, data in (("post", "/api/challenges", payload),
                                   ("put", "/api/challenges/1", {"title": "Changed"}),
                                   ("delete", "/api/challenges/1", None)):
            kwargs = {"headers": self.headers}
            if data is not None:
                kwargs["json"] = data
            self.assertEqual(getattr(self.client, method)(path, **kwargs).status_code, 403)
        invalid = deepcopy(payload)
        invalid["steps"][0]["target_ingredients"] = ["Missing food"]
        self.assertEqual(self.client.post("/api/challenges", headers=self.admin_headers, json=invalid).status_code, 422)
        invalid = deepcopy(payload)
        invalid["ingredients"][0]["quantity"] = -1
        self.assertEqual(self.client.post("/api/challenges", headers=self.admin_headers, json=invalid).status_code, 422)
        created = self.client.post("/api/challenges", headers=self.admin_headers, json=payload)
        self.assertEqual(created.status_code, 201, created.text)
        challenge_id = created.json()["id"]
        self.assertGreater(challenge_id, 4)
        self.assertEqual(self.client.post("/api/challenges", headers=self.admin_headers, json=payload).status_code, 409)
        updated = self.client.put(f"/api/challenges/{challenge_id}", headers=self.admin_headers, json={"title": "Updated lesson", "servings": 3})
        self.assertEqual(updated.status_code, 200, updated.text)
        self.assertEqual(updated.json()["servings"], 3)
        self.assertEqual(self.client.delete(f"/api/challenges/{challenge_id}", headers=self.admin_headers).status_code, 204)
        self.assertEqual(self.client.get(f"/api/challenges/{challenge_id}", headers=self.headers).status_code, 404)

    def test_deleting_all_challenges_does_not_reseed_deleted_content(self):
        challenges = self.client.get("/api/challenges", headers=self.headers).json()
        for challenge in challenges:
            response = self.client.delete(f"/api/challenges/{challenge['id']}", headers=self.admin_headers)
            self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/api/challenges", headers=self.headers).json(), [])
        self.assertEqual(self.client.get("/api/progress", headers=self.headers).json()["unlocked_challenge_ids"], [])
