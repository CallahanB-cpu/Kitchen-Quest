"""Unit tests for Kitchen Quest PySide6 gameplay widgets."""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import unittest

try:
    import PySide6
    from PySide6.QtWidgets import QApplication
    from PySide6.QtTest import QTest
    from frontend.kitchen_ui import (
        KitchenHubWidget,
        ResultsDialog,
    )
except ImportError:
    QApplication = None

from gameplay.models import AttemptResult


@unittest.skipIf(QApplication is None, "Install PySide6 to run UI checks")
class KitchenUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_hub_widget_initialization(self):
        hub = KitchenHubWidget(username="test_chef", user_id=1)
        QTest.qWait(20)
        self.assertEqual(hub.name_lbl.text(), "Chef <b>test_chef</b>")
        self.assertGreaterEqual(hub.cards_layout.count(), 4)

    def test_results_dialog(self):
        res = AttemptResult(
            challenge_id=1,
            accuracy_score=94.5,
            stars=3,
            xp_earned=125,
            time_taken_seconds=32.0,
            passed=True,
            feedback=["Outstanding execution!"],
            category_scores={"Technique": 95.0, "Cooking": 92.0},
            new_total_xp=125,
            new_level=2,
            rank_title="Commis Chef",
            leveled_up=True,
        )
        dialog = ResultsDialog(res)
        self.assertEqual(dialog.windowTitle(), "Dish Evaluation")


if __name__ == "__main__":
    unittest.main()

