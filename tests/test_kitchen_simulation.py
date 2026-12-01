"""Headless tests for the 2D kitchen simulation.

Run from the repository root with:
    .venv\\Scripts\\python.exe -m unittest discover -s tests -v

The Qt offscreen platform keeps the tests headless; no window is displayed.
"""

import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QPointF, Qt, qInstallMessageHandler
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from frontend.kitchen.theme import STATIONS
from frontend.kitchen.window import TOTAL_XP, KitchenWindow

APP = QApplication.instance() or QApplication([])

QT_MESSAGES = []
qInstallMessageHandler(lambda mode, context, message: QT_MESSAGES.append(message))


class KitchenSimulationTests(unittest.TestCase):
    def setUp(self):
        self.window = KitchenWindow()
        self.window.resize(1280, 840)
        self.window.show()
        APP.processEvents()

    def tearDown(self):
        self.window.close()
        self.window.deleteLater()
        APP.processEvents()
        self.window = None

    # -- hub --------------------------------------------------------------
    def test_hub_exposes_three_item_buttons(self):
        items = self.window.scene.station_items
        self.assertEqual(set(items), {'cutting', 'boiling', 'sizzling'})
        for key, item in items.items():
            self.assertFalse(item.done, key)
            self.assertEqual(item.key, key)
        self.assertEqual(self.window.stack.count(), 1)
        self.assertEqual(self.window.xp_value, 0)

    def test_hovering_and_clicking_station_item_opens_its_screen(self):
        item = self.window.scene.station_items['cutting']
        view = self.window.view
        position = view.mapFromScene(item.sceneBoundingRect().center())

        QTest.mouseMove(view.viewport(), position)
        APP.processEvents()
        self.assertTrue(item._hover, 'station item should highlight on hover')

        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=position)
        APP.processEvents()
        page = self.window.station_page('cutting')
        self.assertIsNotNone(page)
        self.assertIs(self.window.stack.currentWidget(), page)
        self.assertEqual(page.key, 'cutting')

    def test_back_button_returns_to_kitchen(self):
        self.window.open_station('boiling')
        page = self.window.station_page('boiling')
        page.back_btn.click()
        APP.processEvents()
        self.assertIs(self.window.stack.currentWidget(), self.window.view)

    # -- cutting ----------------------------------------------------------
    def test_cutting_station_completes_after_five_slices(self):
        page = self.window.open_station('cutting')
        scene = page.scene
        self.assertIn('0 / 5', page.status.text())
        for _ in range(5):
            scene.chop()
        APP.processEvents()

        self.assertTrue(scene.done)
        self.assertEqual(scene.slices, 5)
        self.assertIn('cutting', self.window.completed_keys)
        self.assertEqual(self.window.xp_value, STATIONS['cutting']['xp'])
        self.assertEqual(self.window.progress.value(), 1)
        self.assertTrue(self.window.scene.station_items['cutting'].done)
        self.assertIn('Complete', page.status.text())

    def test_cutting_click_on_carrot_makes_a_slice(self):
        page = self.window.open_station('cutting')
        scene = page.scene
        from frontend.kitchen.stations.cutting import CARROT
        view = page.view
        point = view.mapFromScene(CARROT.center())
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=point)
        APP.processEvents()
        self.assertEqual(scene.slices, 1)
        self.assertFalse(scene.done)

    def test_cutting_drag_across_carrot_makes_several_slices(self):
        page = self.window.open_station('cutting')
        scene = page.scene
        from frontend.kitchen.stations.cutting import CARROT
        view = page.view
        start = QPointF(view.mapFromScene(QPointF(CARROT.left() + 10, CARROT.center().y())))
        end = QPointF(view.mapFromScene(QPointF(CARROT.right() - 10, CARROT.center().y())))
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=start.toPoint())
        for fraction in (0.25, 0.5, 0.75, 1.0):
            point = start + (end - start) * fraction
            QTest.mouseMove(view.viewport(), point.toPoint())
            APP.processEvents()
        QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=end.toPoint())
        APP.processEvents()
        self.assertGreaterEqual(scene.slices, 2)
        self.assertLessEqual(scene.slices, 5)

    def test_boiling_painted_buttons_are_clickable(self):
        page = self.window.open_station('boiling')
        scene = page.scene
        view = page.view
        add = view.mapFromScene(scene.scene_buttons()['add'].center())
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=add)
        APP.processEvents()
        self.assertEqual(scene.ingredients, 1)
        high = view.mapFromScene(scene.scene_buttons()['high'].center())
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=high)
        APP.processEvents()
        self.assertEqual(scene.heat, 2)

    # -- boiling ----------------------------------------------------------
    def test_boiling_requires_all_vegetables_and_heat(self):
        page = self.window.open_station('boiling')
        scene = page.scene
        for _ in range(3):
            scene.add_vegetable(announce=False)
        scene.set_heat(2)
        self.assertEqual(scene.ingredients, 3)
        self.assertEqual(scene.heat, 2)

        for _ in range(40):
            scene.advance(0.5)
        APP.processEvents()

        self.assertTrue(scene.done, 'pot should finish after enough cooking time')
        self.assertAlmostEqual(scene.cook, 1.0)
        self.assertEqual(self.window.xp_value, STATIONS['boiling']['xp'])
        self.assertTrue(self.window.scene.station_items['boiling'].done)
        self.assertIn('Complete', page.status.text())

    def test_boiling_cannot_finish_without_all_vegetables(self):
        page = self.window.open_station('boiling')
        scene = page.scene
        scene.add_vegetable(announce=False)
        scene.set_heat(2)
        for _ in range(60):
            scene.advance(0.5)
        self.assertFalse(scene.done)
        self.assertLessEqual(scene.cook, 0.92)

    def test_heat_buttons_and_add_button_work(self):
        page = self.window.open_station('boiling')
        scene = page.scene
        scene.on_button('high')
        self.assertEqual(scene.heat, 2)
        scene.on_button('add')
        self.assertEqual(scene.ingredients, 1)
        scene.on_button('off')
        self.assertEqual(scene.heat, 0)

    # -- sizzling ---------------------------------------------------------
    def test_sizzling_three_golden_flips_complete(self):
        page = self.window.open_station('sizzling')
        scene = page.scene
        scene.add_mushrooms()
        for _ in range(3):
            scene.phase = 0.65
            scene.pause = 0.0
            scene.flip()
        APP.processEvents()

        self.assertTrue(scene.done)
        self.assertEqual(scene.flips, 3)
        self.assertEqual(self.window.xp_value, STATIONS['sizzling']['xp'])
        self.assertTrue(self.window.scene.station_items['sizzling'].done)
        self.assertIn('Complete', page.status.text())

    def test_sizzling_miss_does_not_count(self):
        page = self.window.open_station('sizzling')
        scene = page.scene
        scene.add_mushrooms()
        scene.phase = 0.2
        scene.pause = 0.0
        scene.flip()
        self.assertEqual(scene.flips, 0)
        self.assertGreaterEqual(scene.burnt, 1)
        self.assertFalse(scene.done)

    # -- whole quest ------------------------------------------------------
    def test_all_stations_award_full_xp_and_replay_does_not_double_count(self):
        cutting = self.window.open_station('cutting')
        for _ in range(5):
            cutting.scene.chop()

        boiling = self.window.open_station('boiling')
        for _ in range(3):
            boiling.scene.add_vegetable(announce=False)
        boiling.scene.set_heat(2)
        boiling.scene.advance(30)

        sizzling = self.window.open_station('sizzling')
        sizzling.scene.add_mushrooms()
        for _ in range(3):
            sizzling.scene.phase = 0.65
            sizzling.scene.pause = 0.0
            sizzling.scene.flip()

        APP.processEvents()
        self.assertEqual(self.window.completed_keys,
                         {'cutting', 'boiling', 'sizzling'})
        self.assertEqual(self.window.xp_value, TOTAL_XP)
        self.assertEqual(self.window.progress.value(), 3)
        self.assertIn('Quest complete', self.window.lesson.text())

        # Replay the cutting station: completion must not award XP twice.
        cutting.scene.on_button('again')
        self.assertFalse(cutting.scene.done)
        for _ in range(5):
            cutting.scene.chop()
        APP.processEvents()
        self.assertEqual(self.window.xp_value, TOTAL_XP)

    def test_escape_returns_to_kitchen(self):
        page = self.window.open_station('cutting')
        page.setFocus()
        QTest.keyClick(page, Qt.Key.Key_Escape)
        APP.processEvents()
        self.assertIs(self.window.stack.currentWidget(), self.window.view)

    def test_every_screen_renders_without_painting_errors(self):
        QT_MESSAGES.clear()
        self.assertFalse(self.window.grab().isNull())
        for key in ('cutting', 'boiling', 'sizzling'):
            page = self.window.open_station(key)
            APP.processEvents()
            self.assertFalse(page.grab().isNull(), key)
        self.window.back_to_kitchen()
        APP.processEvents()
        self.assertFalse(self.window.grab().isNull())
        painting_errors = [m for m in QT_MESSAGES
                           if 'Error calling Python override' in m or 'Traceback' in m]
        self.assertEqual(painting_errors, [])


if __name__ == '__main__':
    unittest.main()
