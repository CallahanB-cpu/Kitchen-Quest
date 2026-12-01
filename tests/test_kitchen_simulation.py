"""Headless tests for the 2D kitchen simulation.

Run from the repository root with:
    .venv\\Scripts\\python.exe -m unittest discover -s tests -v

The Qt offscreen platform keeps the tests headless; no window is displayed.
"""

import os
from math import cos, sin, tau
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QPointF, Qt, QTimer, qInstallMessageHandler
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from frontend.kitchen.pantry_dialog import PantryDialog
from frontend.kitchen.stations.boiling import DROP_ZONE, FOOD_TRAY
from frontend.kitchen.stations.mixing import RING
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
    def test_hub_exposes_four_item_buttons(self):
        items = self.window.scene.station_items
        self.assertEqual(set(items), {'cutting', 'mixing', 'boiling', 'sizzling'})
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

    def test_pantry_button_opens_the_ingredient_picker(self):
        dialogs = []

        def choose():
            dialog = QApplication.activeModalWidget()
            if dialog is not None:
                dialogs.append(dialog.windowTitle())
                dialog.options['cucumber'].click()
                dialog.close()

        QTimer.singleShot(0, choose)
        self.window.pantry_button.click()
        self.assertEqual(dialogs, ['Pantry'])
        self.assertEqual(self.window.pantry.choice('cutting'), 'cucumber')

    def test_pantry_choices_update_hub_and_stations(self):
        cutting = self.window.open_station('cutting', focus=False).scene
        cutting.chop(cutting.cut_target)
        dialog = PantryDialog(self.window.pantry, self.window)
        for ingredient in ('cucumber', 'celery', 'onion', 'sesame oil'):
            dialog.options[ingredient].click()
        self.assertIn('0 of 4', dialog.match_label.text())
        self.assertEqual(dialog.options['potato'].text(), 'Potato (3 portions) \u00b7 Pantry')
        self.assertEqual(dialog.options['celery'].text(), 'Celery (3 portions) \u00b7 Pot')
        for station, ingredient in (('cutting', 'cucumber'), ('boiling', 'celery'),
                                    ('sizzling', 'onion'), ('mixing', 'sesame oil')):
            item = self.window.scene.station_items[station]
            self.assertEqual(item.ingredient_key, ingredient)
            page = self.window.open_station(station, focus=False)
            self.assertEqual(page.scene.ingredient_key, ingredient)
            if station == 'boiling':
                page.scene.set_heat(2)
                page.scene.advance(3)
                self.lower_portion(page)
            elif station == 'sizzling':
                page.scene.add_ingredient()
            self.assertFalse(page.grab().isNull())
        self.assertEqual(cutting.slices, 0)
        for _ in range(5):
            cutting.chop(cutting.cut_target)
        self.assertTrue(cutting.done)
        self.assertNotIn('cutting', self.window.completed_keys)
        self.assertEqual(self.window.xp_value, 0)
        dialog.options['carrot'].click()
        self.assertIn('1 of 4', dialog.match_label.text())
        self.assertFalse(cutting.done)
        for _ in range(5):
            cutting.chop(cutting.cut_target)
        self.assertIn('cutting', self.window.completed_keys)
        dialog.options['cucumber'].click()
        self.assertNotIn('cutting', self.window.completed_keys)
        self.assertEqual(self.window.xp_value, 0)

    # -- cutting ----------------------------------------------------------
    def test_cutting_station_completes_after_five_slices(self):
        page = self.window.open_station('cutting')
        scene = page.scene
        self.assertIn('0 / 5', page.status.text())
        self.assertEqual(page.view.cursor().shape(), Qt.CursorShape.BlankCursor)
        for _ in range(5):
            scene.chop(scene.cut_target)
        APP.processEvents()

        self.assertTrue(scene.done)
        self.assertEqual(scene.slices, 5)
        self.assertIn('cutting', self.window.completed_keys)
        self.assertEqual(self.window.xp_value, STATIONS['cutting']['xp'])
        self.assertEqual(self.window.progress.value(), 1)
        self.assertTrue(self.window.scene.station_items['cutting'].done)
        self.assertIn('Complete', page.status.text())
        self.assertEqual(page.view.viewport().cursor().shape(), Qt.CursorShape.ArrowCursor)
        page.grab()
        again = page.view.mapFromScene(scene.button_rects()['again'].center())
        QTest.mouseClick(page.view.viewport(), Qt.MouseButton.LeftButton, pos=again)
        self.assertFalse(scene.done)
        self.assertEqual(page.view.viewport().cursor().shape(), Qt.CursorShape.BlankCursor)

    def test_cutting_requires_alignment_and_a_fresh_click(self):
        page = self.window.open_station('cutting', focus=False)
        scene = page.scene
        view = page.view
        miss = view.mapFromScene(scene.cut_target + QPointF(-30, 0))
        hit = view.mapFromScene(scene.cut_target)
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=miss)
        QTest.mouseMove(view.viewport(), hit)
        QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=hit)
        self.assertEqual(scene.slices, 0)
        self.assertIn('fingertips', scene._toast)

        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=hit)
        self.assertEqual(scene.slices, 1)
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=hit)
        self.assertEqual(scene.slices, 1)
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                         pos=view.mapFromScene(scene.cut_target))
        self.assertEqual(scene.slices, 2)

    def lower_portion(self, page, slowly=True):
        view = page.view
        start = FOOD_TRAY.center()
        end = DROP_ZONE.center()
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(start))
        if slowly:
            for step in range(1, 13):
                page.scene.advance(0.1)
                point = start + (end - start) * (step / 12)
                QTest.mouseMove(view.viewport(), view.mapFromScene(point))
        QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(end))

    def test_boiling_rejects_early_and_fast_drops(self):
        page = self.window.open_station('boiling', focus=False)
        scene = page.scene
        self.lower_portion(page, slowly=False)
        self.assertEqual(scene.ingredients, 0)
        self.assertIn('rolling boil', scene._toast)

        high = page.view.mapFromScene(scene.scene_buttons()['high'].center())
        QTest.mouseClick(page.view.viewport(), Qt.MouseButton.LeftButton, pos=high)
        self.assertEqual(scene.heat, 2)
        scene.advance(3)
        self.lower_portion(page, slowly=False)
        self.assertEqual(scene.ingredients, 0)
        self.assertIn('Splash!', scene._toast)
        self.assertTrue(scene.splashes)

        scene.advance(1)
        self.lower_portion(page)
        self.assertEqual(scene.ingredients, 1)
        self.assertIn('No splash', scene._toast)
        self.assertEqual(scene.splashes, [])

    def test_boiling_requires_all_portions_and_shutting_off_heat(self):
        page = self.window.open_station('boiling', focus=False)
        scene = page.scene
        scene.set_heat(2)
        scene.advance(3)
        self.lower_portion(page)
        scene.advance(30)
        self.assertFalse(scene.done)
        self.assertLessEqual(scene.cook, 0.92)

        scene.set_heat(0)
        scene.advance(1)
        self.lower_portion(page)
        self.assertEqual(scene.ingredients, 1)
        scene.set_heat(2)
        scene.advance(2)
        for _ in range(2):
            self.lower_portion(page)
        scene.advance(10)

        self.assertFalse(scene.done)
        self.assertAlmostEqual(scene.cook, 1.0)
        self.assertIn('Turn heat off', page.status.text())
        self.assertEqual(self.window.xp_value, 0)
        off = page.view.mapFromScene(scene.scene_buttons()['off'].center())
        QTest.mouseClick(page.view.viewport(), Qt.MouseButton.LeftButton, pos=off)
        self.assertEqual(scene.heat, 0)
        self.assertTrue(scene.done)
        self.assertEqual(self.window.xp_value, STATIONS['boiling']['xp'])
        self.assertTrue(self.window.scene.station_items['boiling'].done)
        self.assertIn('Complete', page.status.text())

    # -- sizzling ---------------------------------------------------------
    def test_sizzling_three_golden_flips_complete(self):
        page = self.window.open_station('sizzling')
        scene = page.scene
        scene.add_ingredient()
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
        scene.add_ingredient()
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
            cutting.scene.chop(cutting.scene.cut_target)

        boiling = self.window.open_station('boiling')
        boiling.scene.set_heat(2)
        boiling.scene.advance(3)
        for _ in range(3):
            self.lower_portion(boiling)
        boiling.scene.advance(30)
        boiling.scene.on_button('off')

        sizzling = self.window.open_station('sizzling')
        sizzling.scene.add_ingredient()
        for _ in range(3):
            sizzling.scene.phase = 0.65
            sizzling.scene.pause = 0.0
            sizzling.scene.flip()

        mixing = self.window.open_station('mixing', focus=False)
        view = mixing.view
        center = RING.center()
        start = QPointF(RING.right(), center.y())
        QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(start))
        for step in range(1, 51):
            angle = step * tau / 24
            point = center + QPointF(RING.width() * .5 * cos(angle), RING.height() * .5 * sin(angle))
            QTest.mouseMove(view.viewport(), view.mapFromScene(point))
        QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=view.mapFromScene(start))
        self.assertTrue(mixing.scene.done)

        APP.processEvents()
        self.assertEqual(self.window.completed_keys,
                         {'cutting', 'mixing', 'boiling', 'sizzling'})
        self.assertEqual(self.window.xp_value, TOTAL_XP)
        self.assertEqual(self.window.progress.value(), 4)
        self.assertIn('Quest complete', self.window.lesson.text())

        # Replay the cutting station: completion must not award XP twice.
        cutting.scene.on_button('again')
        self.assertFalse(cutting.scene.done)
        for _ in range(5):
            cutting.scene.chop(cutting.scene.cut_target)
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
        for key in ('cutting', 'mixing', 'boiling', 'sizzling'):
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
