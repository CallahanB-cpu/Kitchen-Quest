"""Exercise responsive loading, safe shutdown, saved scores, and save retries."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from threading import Event
import time
import unittest
from unittest.mock import Mock, patch

from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from frontend.api_client import ApiError, Profile, Session
from frontend.kitchen_ui import KitchenHubWidget
from frontend.login_ui import UserWindow
from gameplay.models import AttemptResult, PlayerActionRecord, ActionType, Station
from gameplay.recipes import get_challenge_by_id


class GameplayRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.client = Mock()
        self.client.get_progress.return_value = {}
        self.client.get_challenges.return_value = []
        self.session = Session(Profile(7, "chef", "user"), "token")

    def wait(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(predicate(), "Request did not settle")

    def window(self):
        window = UserWindow(self.session, self.client)
        window.show()
        self.addCleanup(window.close)
        QTest.qWait(20)
        self.wait(lambda: not window.hub.tasks.busy)
        return window

    def test_loading_leaves_event_loop_responsive_and_close_waits(self):
        started, release = Event(), Event()
        self.client.get_progress.side_effect = lambda *_: (started.set(), release.wait(3), {})[-1]
        page = UserWindow(self.session, self.client)
        self.addCleanup(page.close)
        page.show()
        heartbeat = []
        QTimer.singleShot(20, lambda: heartbeat.append(True))
        try:
            self.wait(lambda: started.is_set() and bool(heartbeat))
            self.assertTrue(page.hub.tasks.busy)
            page.close()
            self.assertTrue(page.isVisible())
            self.assertIsNotNone(page.session)
        finally:
            release.set()
            self.wait(lambda: not page.hub.tasks.busy)
        self.assertFalse(page.isVisible())
        self.assertIsNone(page.session)

    def test_failed_save_can_retry_identical_evidence_and_show_only_server_result(self):
        page = self.window()
        local = AttemptResult(1, 55, 1, 55, 20, True, [], {}, 55, 1, "Prep Cook", False)
        remote = AttemptResult(1, 96, 3, 126, 20, True, [], {}, 276, 3, "Chef de Partie", True)
        actions = [PlayerActionRecord(19, Station.PLATING, ActionType.SERVE, ["Tomato"])]
        self.client.submit_attempt.side_effect = [ApiError("Connection lost"), remote.to_dict()]
        with patch("frontend.login_ui.ResultsDialog") as dialog:
            page._on_cooking_done(1, local, actions)
            self.wait(lambda: not page.tasks.busy)
            self.assertIsNotNone(page._pending_attempt)
            self.assertTrue(page.retry_save.isVisible())
            dialog.assert_not_called()
            page.retry_save.click()
            self.wait(lambda: dialog.called and not page.tasks.busy and not page.hub.tasks.busy)
            self.assertEqual(dialog.call_args.args[0].new_total_xp, 276)
            self.assertEqual(dialog.call_args.args[0].stars, 3)
            self.assertIsNone(page._pending_attempt)
        self.assertEqual(self.client.submit_attempt.call_args_list[0], self.client.submit_attempt.call_args_list[1])

    def test_close_during_save_waits_and_does_not_open_results_afterward(self):
        page = self.window()
        started, release = Event(), Event()
        result = AttemptResult(1, 95, 3, 125, 20, True, [], {}, 125, 2, "Commis Chef", True)
        self.client.submit_attempt.side_effect = lambda **_: (started.set(), release.wait(3), result.to_dict())[-1]
        with patch("frontend.login_ui.ResultsDialog") as dialog:
            page._on_cooking_done(1, result, [])
            try:
                self.wait(started.is_set)
                page.close()
                self.assertTrue(page.isVisible())
            finally:
                release.set()
                self.wait(lambda: not page.tasks.busy)
            self.assertFalse(page.isVisible())
            dialog.assert_not_called()

    def test_search_difficulty_preview_and_locked_recipe_controls(self):
        data = [get_challenge_by_id(i).to_dict() for i in (1, 2, 4)]
        data[-1].update(unlocked=False, required_level=3)
        self.client.get_challenges.return_value = data
        page = self.window()
        hub = page.hub
        hub.recipe_search.setText("apple")
        self.assertEqual(hub.recipe_count.text(), "Showing 1 of 3 recipes")
        hub.recipe_search.clear()
        hub.difficulty_filter.setCurrentText("Advanced")
        self.assertEqual(hub.recipe_count.text(), "Showing 1 of 3 recipes")
        from PySide6.QtWidgets import QPushButton
        locked = next(b for b in hub.findChildren(QPushButton) if b.text() == "Unlock at level 3")
        self.assertFalse(locked.isEnabled())
        with patch("frontend.kitchen_ui.QDialog.exec") as preview:
            hub._preview_recipe(data[0])
            preview.assert_called_once()
        self.assertIn("Recipes with stars", hub.dashboard_lbl.text())
        self.assertIn("Achievements:", hub.achievement_lbl.text())
