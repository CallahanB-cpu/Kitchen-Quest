"""Offscreen UI checks with a fake API client; no account or database writes."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import Mock, patch
from math import cos, sin, tau

try:
    import PySide6
except ModuleNotFoundError:
    QApplication = None
else:
    from PySide6.QtCore import QPointF, QSettings, Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QApplication, QLabel, QPushButton
    from frontend.login_ui import LoginWindow, UserWindow

from frontend.api_client import ApiError, Profile, Session


@unittest.skipIf(QApplication is None, "Install PySide6 to run UI checks")
class LoginUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.settings = QSettings(str(Path(self.temp.name) / "test.ini"), QSettings.Format.IniFormat)
        self.settings_patch = patch("frontend.login_ui.QSettings", return_value=self.settings)
        self.settings_patch.start()
        self.client = Mock()
        self.session = Session(Profile(7, "qa_user", "user"), "test-token")
        self.client.login.return_value = self.session
        self.client.register.return_value = self.session.profile
        self.client.get_progress.return_value = {}
        self.client.get_challenges.return_value = []
        self.client.get_recipes.return_value = []
        self.window = LoginWindow(self.client)

    def tearDown(self):
        self.window.close()
        self.app.processEvents()
        self.settings_patch.stop()
        self.settings.clear()
        self.settings.sync()
        self.temp.cleanup()

    def finish_request(self):
        deadline = time.monotonic() + 5
        while self.window._worker is not None and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertIsNone(self.window._worker, "Authentication worker did not finish")

    def enter_credentials(self):
        self.window.username.setText("qa_user")
        self.window.password.setText("QApass123!")

    def wait_until(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(predicate(), "UI request did not finish")

    def test_empty_fields_do_not_call_backend(self):
        self.window.username.clear()
        self.window._on_login()
        self.client.login.assert_not_called()
        self.assertIn("both username and password", self.window.error_label.text())

    def test_success_emits_verified_session_and_remembers_only_username(self):
        results = []
        self.window.login_succeeded.connect(results.append)
        self.enter_credentials()
        self.window.remember.setChecked(True)
        self.window._on_login()
        self.assertFalse(self.window.login_btn.isEnabled())
        self.finish_request()
        self.assertEqual(results, [self.session])
        self.assertEqual(self.window.password.text(), "")
        self.assertEqual(self.settings.allKeys(), ["user/username"])
        self.assertEqual(self.settings.value("user/username"), "qa_user")

    def test_failure_restores_form_and_does_not_open_main(self):
        results = []
        self.window.login_succeeded.connect(results.append)
        self.client.login.side_effect = ApiError("Incorrect username or password.")
        self.enter_credentials()
        self.window._on_login()
        self.finish_request()
        self.assertEqual(results, [])
        self.assertIn("Incorrect", self.window.error_label.text())
        self.assertTrue(self.window.login_btn.isEnabled())

    def test_login_screen_connects_through_http_client(self):
        from frontend.tests.test_api_client import backend, TOKEN, USER
        with backend([(200, TOKEN), (200, USER)]) as (client, requests):
            self.window.client = client
            results = []
            self.window.login_succeeded.connect(results.append)
            self.enter_credentials()
            self.window._on_login()
            self.finish_request()
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].profile.username, "qa_user")
            self.assertEqual([r[1] for r in requests], ["/api/auth/login", "/api/auth/me"])

    def test_registration_returns_to_login_without_creating_a_session(self):
        results = []
        self.window.login_succeeded.connect(results.append)
        self.window._on_signup()
        self.enter_credentials()
        self.window._on_login()
        self.finish_request()
        self.client.register.assert_called_once_with("qa_user", "QApass123!")
        self.client.login.assert_not_called()
        self.assertEqual(results, [])
        self.assertFalse(self.window._registering)
        self.assertEqual(self.window.password.text(), "")
        self.assertIn("Account created", self.window.error_label.text())

    def test_registration_limits_and_return_to_sign_in(self):
        self.window._on_signup()
        self.window.username.setText("ab")
        self.window.password.setText("short")
        self.window._on_login()
        self.client.register.assert_not_called()
        self.assertIn("3-50", self.window.error_label.text())
        self.window._on_signup()
        self.assertFalse(self.window._registering)
        self.assertEqual(self.window.login_btn.text(), "Sign in")

    def test_close_during_request_waits_safely_and_suppresses_login(self):
        release = Event()
        self.client.login.side_effect = lambda *_: (release.wait(3), self.session)[1]
        results = []
        self.window.login_succeeded.connect(results.append)
        self.enter_credentials()
        self.window.show()
        self.window._on_login()
        try:
            self.window.close()
            self.assertTrue(self.window._closing)
            self.assertIsNotNone(self.window._worker)
        finally:
            release.set()
            self.finish_request()
        self.assertEqual(results, [])
        self.assertFalse(self.window.isVisible())

    def test_cook_recipe_uses_painted_actions_and_saves_score(self):
        from gameplay.models import ActionType, Station
        from gameplay.recipes import get_challenge_by_id
        from frontend.kitchen.recipe import RecipeKitchen
        from frontend.kitchen.recipe_scene import MIX_RING

        data = get_challenge_by_id(2).to_dict()
        self.client.get_progress.return_value = {}
        self.client.get_challenges.return_value = [data]
        self.client.get_challenge.return_value = data
        page = UserWindow(self.session, self.client)
        page.show()
        self.addCleanup(page.close)
        self.wait_until(lambda: page.hub.cards_layout.count() == 1 and not page.hub.tasks.busy)
        cook = next(button for button in page.hub.findChildren(QPushButton)
                    if button.text().startswith("Cook Recipe"))
        cook.click()
        self.wait_until(lambda: page.stack.currentWidget() is not page.hub)
        recipe = page.stack.currentWidget()
        self.assertIsInstance(recipe, RecipeKitchen)
        self.assertIn(str(data["time_limit_seconds"]), recipe.clock.text())
        self.assertIn("base XP", next(label.text() for label in recipe.findChildren(QLabel)
                                     if "base XP" in label.text()))
        self.app.processEvents()
        self.assertEqual(set(recipe.hub_scene.station_items),
                         {"cutting", "mixing", "boiling", "sizzling", "plating"})
        cutting = recipe.hub_scene.station_items["cutting"]
        target = recipe.hub_view.mapFromScene(cutting.sceneBoundingRect().center())
        QTest.mouseClick(recipe.hub_view.viewport(), Qt.MouseButton.LeftButton, pos=target)
        self.assertIs(recipe.views.currentWidget(), recipe.station_view)
        view = recipe.station_view
        scene = recipe.worktop
        self.assertGreater(recipe.guide.geometry().left(), recipe.views.geometry().right())
        self.assertTrue(recipe.guide.isAncestorOf(recipe.technique))
        self.assertTrue(recipe.guide.isAncestorOf(recipe.feedback))
        self.assertEqual(recipe.instruction.palette().color(QPalette.ColorRole.WindowText).name(),
                         "#28332f")
        self.assertTrue(recipe.room_buttons["cutting"].isChecked())

        def drag(name, target):
            rect = next(rect for item, rect in scene.rows() if item.name == name)
            QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.mapFromScene(rect.center()))
            QTest.mouseMove(view.viewport(), view.mapFromScene(target))
            QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton,
                               pos=view.mapFromScene(target))

        drag("Apple", scene.surface.center())
        self.assertEqual(recipe.sim.prep_board[0].name, "Apple")
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.mapFromScene(scene.cut_guide[0] + QPointF(25, 16)))
        self.assertEqual(recipe.sim.action_history, [])
        for _ in range(scene.cut_goal):
            first, last = scene.cut_guide
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.mapFromScene((first + last) / 2))
        self.assertEqual(recipe.sim.action_history[-1].action_type, ActionType.SLICE)

        recipe.open_station("mixing")
        self.assertEqual(scene.technique, ActionType.WHISK)
        for name in ("Olive Oil", "Lemon", "Salt"):
            drag(name, scene.surface.center())
        start = QPointF(MIX_RING.right(), MIX_RING.center().y())
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(start))
        for step in range(1, 51):
            angle = step * tau / 24
            point = MIX_RING.center() + QPointF(MIX_RING.width() * .5 * cos(angle),
                                              MIX_RING.height() * .5 * sin(angle))
            QTest.mouseMove(view.viewport(), view.mapFromScene(point))
        QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(start))
        self.assertEqual(recipe.sim.action_history[-1].action_type, ActionType.WHISK)
        self.assertEqual(recipe.worktop.step.station, Station.PLATING)

        recipe.open_station("plating")
        for name in ("Apple", "Mixed Greens", "Olive Oil", "Lemon", "Salt"):
            drag(name, scene.surface.center())
        from gameplay.models import AttemptResult
        saved = AttemptResult(data["id"], 95, 3, 115, 10, True, ["Saved result"], {}, 400, 3, "Chef de Partie", True)
        self.client.submit_attempt.return_value = saved.to_dict()
        with patch("frontend.login_ui.ResultsDialog") as results:
            recipe.serve.click()
            self.wait_until(lambda: results.called and page.stack.currentWidget() is page.hub)
        result = results.call_args.args[0]
        self.assertGreater(result.xp_earned, 0)
        self.assertGreater(result.time_taken_seconds, 0)
        self.assertEqual(result.new_total_xp, 400)
        payload = self.client.submit_attempt.call_args.kwargs
        self.assertEqual(payload["challenge_id"], data["id"])
        self.assertEqual(payload["actions_data"][-1]["action_type"], "serve")
        self.assertEqual(payload["token"], self.session.access_token)
        self.assertIs(page.stack.currentWidget(), page.hub)
        self.wait_until(lambda: not page.hub.tasks.busy)

    def test_recipe_dice_and_stove_need_successful_gestures(self):
        from gameplay.models import ActionType, HeatLevel, Station
        from gameplay.recipes import get_challenge_by_id
        from frontend.kitchen.recipe import RecipeKitchen
        from frontend.kitchen.recipe_scene import WATER

        recipe = RecipeKitchen(get_challenge_by_id(4))
        self.addCleanup(recipe.close)
        recipe.resize(1080, 740)
        recipe.show()
        scene, view = recipe.worktop, recipe.station_view
        scene.timer.stop()
        recipe.open_station("cutting")
        self.app.processEvents()

        def press_item(name):
            rect = next(rect for item, rect in scene.rows() if item.name == name)
            QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.mapFromScene(rect.center()))

        def release(point):
            QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton,
                               pos=view.mapFromScene(point))

        press_item("Tomato")
        release(scene.surface.center())
        directions = []
        for _ in range(scene.cut_goal):
            start, end = scene.cut_guide
            directions.append(start.x() == end.x())
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.mapFromScene((start + end) / 2))
        self.assertIn(True, directions)
        self.assertIn(False, directions)
        self.assertEqual(recipe.sim.action_history[-1].action_type, ActionType.DICE)
        self.assertEqual(scene.step.station, Station.PREP)
        press_item("Garlic")
        release(scene.surface.center())
        for _ in range(scene.cut_goal):
            start, end = scene.cut_guide
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.mapFromScene((start + end) / 2))
        self.assertEqual(scene.step.station, Station.STOVE)

        recipe.open_station("boiling")
        scene.set_heat(HeatLevel.HIGH)
        spot = WATER.center()
        press_item("Pasta")
        release(spot)
        self.assertFalse(recipe.sim.stove_pan)
        scene.advance(3)
        press_item("Pasta")
        release(spot)
        self.assertGreater(scene.splash, 0)
        self.assertFalse(recipe.sim.stove_pan)

        for ingredient in ("Pasta", "Salt"):
            press_item(ingredient)
            start = QPointF(spot.x(), WATER.top() - 90)
            QTest.mouseMove(view.viewport(), view.mapFromScene(start))
            for step in range(1, 13):
                scene.drag.timestamp -= .1
                point = start + (spot - start) * (step / 12)
                QTest.mouseMove(view.viewport(), view.mapFromScene(point))
            release(spot)
        self.assertEqual({item.name for item in recipe.sim.stove_pan}, {"Pasta", "Salt"})
        scene.advance(scene.duration)
        self.assertFalse(any(a.action_type == ActionType.BOIL for a in recipe.sim.action_history))
        scene.set_heat(HeatLevel.OFF)
        boil = recipe.sim.action_history[-2]
        self.assertEqual(boil.action_type, ActionType.BOIL)
        self.assertEqual(boil.parameters["heat"], "high")

        recipe.open_station("sizzling")
        self.assertEqual(scene.technique, ActionType.SIMMER)
        scene.set_heat(HeatLevel.MEDIUM)
        for name in ("Olive Oil", "Garlic", "Tomato"):
            press_item(name)
            release(scene.surface.center())
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.mapFromScene(scene.surface.center()))
        release(scene.surface.center())
        self.assertFalse(any(a.action_type == ActionType.SIMMER for a in recipe.sim.action_history))
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.mapFromScene(scene.surface.center()))
        scene.advance(scene.duration)
        release(scene.surface.center())
        self.assertEqual(recipe.sim.action_history[-1].action_type, ActionType.SIMMER)
        self.assertEqual(scene.step.station, Station.MIXING)

    def test_sign_out_drops_session_and_emits_signal(self):
        page = UserWindow(self.session, self.client)
        events = []
        page.signed_out.connect(lambda: events.append(True))
        page._sign_out()
        self.assertIsNone(page.session)
        self.assertEqual(events, [True])


if __name__ == "__main__":
    unittest.main()
