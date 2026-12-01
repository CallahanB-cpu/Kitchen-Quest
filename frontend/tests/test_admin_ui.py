"""Exercise admin routing, content forms, and asynchronous create/edit/delete."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from copy import deepcopy
import time
import unittest
from unittest.mock import Mock, patch

from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox, QTableWidgetItem

from frontend.admin_ui import AdminHubWidget, ContentEditor
from frontend.api_client import Profile, Session
from frontend.login_ui import UserWindow
from gameplay.recipes import get_challenge_by_id


class AdminUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def wait(self, predicate):
        deadline = time.monotonic() + 5
        while not predicate() and time.monotonic() < deadline:
            QTest.qWait(10)
        self.assertTrue(predicate())

    def test_admin_opens_management_and_can_create_edit_delete_both_content_types(self):
        client = Mock()
        challenges, recipes = [], []
        client.get_challenges.side_effect = lambda *_: deepcopy(challenges)
        client.get_recipes.side_effect = lambda *_: deepcopy(recipes)
        page = UserWindow(Session(Profile(1, "head_chef", "admin"), "token"), client)
        self.addCleanup(page.close)
        page.show()
        QTest.qWait(20)
        self.wait(lambda: not page.hub.tasks.busy)
        self.assertIsInstance(page.hub, AdminHubWidget)
        self.assertEqual(page.hub.tabs.count(), 2)
        for kind, records in (("challenges", challenges), ("recipes", recipes)):
            noun = "challenge" if kind == "challenges" else "recipe"
            payload = {"title": "New content"}
            def create(data, token):
                records.append({"id": 9, **data})
                return records[-1]
            def update(record_id, data, token):
                records[0] = {"id": record_id, **data}
                return records[0]
            getattr(client, "create_" + noun).side_effect = create
            getattr(client, "update_" + noun).side_effect = update
            getattr(client, "delete_" + noun).side_effect = lambda *_: records.clear()
            editor = Mock(payload=payload)
            editor.exec.return_value = QDialog.DialogCode.Accepted
            with patch("frontend.admin_ui.ContentEditor", return_value=editor):
                page.hub.edit(kind)
                self.wait(lambda: not page.hub.tasks.busy)
                self.assertEqual(page.hub.lists[kind].count(), 1)
                getattr(client, "create_" + noun).assert_called_once_with(payload, "token")
                page.hub.lists[kind].setCurrentRow(0)
                editor.payload = {"title": "Updated content"}
                page.hub.edit(kind, True)
                self.wait(lambda: not page.hub.tasks.busy)
                self.assertEqual(page.hub.lists[kind].item(0).text(), "Updated content")
            page.hub.lists[kind].setCurrentRow(0)
            with patch("frontend.admin_ui.QMessageBox.question", return_value=QMessageBox.StandardButton.Yes):
                page.hub.delete(kind)
                self.wait(lambda: not page.hub.tasks.busy)
                self.assertEqual(page.hub.lists[kind].count(), 0)

    def test_challenge_form_produces_playable_steps_and_preserves_linked_recipe(self):
        source = get_challenge_by_id(1).to_dict()
        source["recipe_id"] = 12
        editor = ContentEditor("challenges", source, [{"id": 12, "title": "Soup"}])
        self.addCleanup(editor.close)
        editor.title.setText("Edited lesson")
        editor.save()
        self.assertEqual(editor.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(editor.payload["recipe_id"], 12)
        self.assertEqual(editor.payload["steps"][-1]["required_action"], "serve")
        self.assertEqual(editor.payload["steps"][2]["target_duration"], 4)
        self.assertEqual(editor.payload["steps"][2]["target_heat"], "medium")

    def test_recipe_form_rejects_negative_quantities_before_sending(self):
        editor = ContentEditor("recipes")
        self.addCleanup(editor.close)
        editor.title.setText("Soup")
        editor.add_ingredient({"name": "Salt", "quantity": 1, "unit": "tsp"})
        editor.ingredients.item(0, 1).setText("-1")
        editor.save()
        self.assertIsNone(editor.payload)
        self.assertIn("positive quantity", editor.error.text())
        editor.ingredients.item(0, 1).setText("2")
        editor.save()
        self.assertEqual(editor.payload["ingredients"][0]["quantity"], 2)
