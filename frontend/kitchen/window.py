"""The Kitchen Quest simulation window: hub kitchen + three station screens."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow,
                               QProgressBar, QPushButton, QStackedWidget,
                               QVBoxLayout, QWidget)

from .ingredients import Pantry, RECIPE_NAME, STATION_ORDER, recipe_summary
from .pantry_dialog import PantryDialog
from .scene import KitchenScene, KitchenView, STATION_LABELS
from .stations import SCENE_CLASSES, StationScreen
from .theme import STATIONS

TOTAL_XP = sum(station['xp'] for station in STATIONS.values())

HUD_STYLE = """
QFrame#hud { background: #FFFFFF; border-bottom: 1px solid #E8DED1; }
QLabel#brand { color: #F06F5B; font-size: 19px; font-weight: 800;
               letter-spacing: 1px; }
QLabel#lesson { color: #708089; font-size: 10px; }
QPushButton#stepChip {
    border: 0; border-radius: 15px; padding: 7px 13px;
    font-size: 10px; font-weight: 700;
}
QPushButton#stepChip[state="todo"] { background: #FFF1D4; color: #7A6352; }
QPushButton#stepChip[state="done"] { background: #DDF0E5; color: #2E7D52; }
QPushButton#stepChip:hover { border: 1px solid #F06F5B; }
QLabel#xpLabel { color: #F06F5B; font-size: 11px; font-weight: 700; }
QProgressBar { border: 0; background: #F1E7DA; border-radius: 5px;
               max-height: 10px; min-height: 10px; }
QProgressBar::chunk { background: #F06F5B; border-radius: 5px; }
QStackedWidget { background: #FFF9F0; }
"""


class KitchenWindow(QMainWindow):
    """Standalone 2D cooking simulation.

    The hub scene exposes three item-shaped station buttons; clicking one
    replaces the whole view with that station's interactive screen.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Kitchen Quest | 2D Kitchen Simulation')
        self.resize(1280, 840)
        self.setMinimumSize(960, 640)

        self.pantry = Pantry(parent=self)
        self.pantry.changed.connect(self._on_pantry_changed)
        self.completed_keys = set()
        self.xp_value = 0
        self._pages = {}
        self._current_station = None

        central = QWidget()
        central.setObjectName('simRoot')
        central.setStyleSheet('QWidget#simRoot{background:#FFF9F0}')
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_hud())

        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)

        self.scene = KitchenScene()
        self.view = KitchenView(self.scene)
        self.scene.station_clicked.connect(self.open_station)
        self.stack.addWidget(self.view)

        self._refresh_hud()

    # -- HUD --------------------------------------------------------------
    def _build_hud(self):
        hud = QFrame()
        hud.setObjectName('hud')
        hud.setFixedHeight(76)
        hud.setStyleSheet(HUD_STYLE)
        row = QHBoxLayout(hud)
        row.setContentsMargins(22, 10, 24, 10)
        row.setSpacing(12)

        brand_box = QVBoxLayout()
        brand_box.setSpacing(0)
        brand = QLabel('KITCHEN QUEST')
        brand.setObjectName('brand')
        self.lesson = QLabel(RECIPE_NAME)
        self.lesson.setObjectName('lesson')
        brand_box.addWidget(brand)
        brand_box.addWidget(self.lesson)
        row.addLayout(brand_box)
        row.addSpacing(20)

        self.chips = {}
        chips = QHBoxLayout()
        chips.setSpacing(7)
        for key in STATION_ORDER:
            chip = QPushButton()
            chip.setObjectName('stepChip')
            chip.setCursor(Qt.CursorShape.PointingHandCursor)
            chip.setProperty('state', 'todo')
            chip.clicked.connect(lambda _=False, k=key: self.open_station(k))
            self.chips[key] = chip
            chips.addWidget(chip)
        row.addLayout(chips)
        self.pantry_button = QPushButton('Pantry')
        self.pantry_button.setObjectName('stepChip')
        self.pantry_button.setProperty('state', 'todo')
        self.pantry_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pantry_button.clicked.connect(self.open_pantry)
        row.addWidget(self.pantry_button)
        row.addStretch()

        stats = QVBoxLayout()
        stats.setSpacing(3)
        self.xp_label = QLabel()
        self.xp_label.setObjectName('xpLabel')
        self.xp_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        stats.addWidget(self.xp_label)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(STATION_ORDER))
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(180)
        stats.addWidget(self.progress, alignment=Qt.AlignmentFlag.AlignRight)
        row.addLayout(stats)
        return hud

    def _refresh_hud(self):
        for index, key in enumerate(STATION_ORDER):
            done = key in self.completed_keys
            chip = self.chips[key]
            chip.setText(f"Done · {STATION_LABELS[key]}" if done
                         else f"{index + 1}  {STATION_LABELS[key]}")
            chip.setProperty('state', 'done' if done else 'todo')
            chip.style().unpolish(chip)
            chip.style().polish(chip)
        self.progress.setValue(len(self.completed_keys))
        self.xp_label.setText(
            f'{self.xp_value} / {TOTAL_XP} XP   ·   '
            f'{len(self.completed_keys)} / {len(STATION_ORDER)} stations')
        if len(self.completed_keys) == len(STATION_ORDER):
            self.lesson.setText('Lesson 1  ·  Quest complete — lunch is served!')
        elif self._current_station:
            self.lesson.setText(f"Lesson 1  ·  {STATIONS[self._current_station]['title']}")
        else:
            self.lesson.setText(f'{RECIPE_NAME}  ·  {recipe_summary()}')

    # -- navigation -------------------------------------------------------
    def open_pantry(self):
        page = self._pages.get(self._current_station)
        was_running = page is not None and page.scene.timer.isActive()
        if was_running:
            page.deactivate()
        dialog = PantryDialog(self.pantry, self)
        dialog.exec()
        dialog.deleteLater()
        if was_running:
            page.activate()

    def _on_pantry_changed(self):
        for key, item in self.scene.station_items.items():
            ingredient = self.pantry.choice(key)
            if item.ingredient_key == ingredient:
                continue
            item.set_ingredient(ingredient)
            page = self._pages.get(key)
            if page:
                page.scene.set_ingredient(ingredient)
            if key in self.completed_keys:
                self.completed_keys.remove(key)
                self.xp_value -= STATIONS[key]['xp']
                item.set_done(False)
        self._refresh_hud()

    def open_station(self, key, focus=True):
        if key not in STATIONS:
            return None
        page = self._pages.get(key)
        if page is None:
            page = StationScreen(key, SCENE_CLASSES[key])
            page.scene.set_ingredient(self.pantry.choice(key))
            page.completed.connect(self._on_station_completed)
            page.back_requested.connect(self.back_to_kitchen)
            self._pages[key] = page
            self.stack.addWidget(page)
        if self._current_station and self._current_station != key:
            self._pages[self._current_station].deactivate()
        self._current_station = key
        self.stack.setCurrentWidget(page)
        if focus:
            page.activate()
        else:
            page.scene.stop()
        self._refresh_hud()
        return page

    def back_to_kitchen(self):
        if self._current_station:
            self._pages[self._current_station].deactivate()
        self._current_station = None
        self.stack.setCurrentWidget(self.view)
        self.view.fit()
        self.view.setFocus()
        self._refresh_hud()

    def station_page(self, key):
        return self._pages.get(key)

    # -- progression ------------------------------------------------------
    def _on_station_completed(self, key):
        if not self.pantry.is_recipe_choice(key) or key in self.completed_keys:
            return
        self.completed_keys.add(key)
        self.xp_value += STATIONS[key]['xp']
        item = self.scene.station_items.get(key)
        if item:
            item.set_done(True)
        self._refresh_hud()

    def closeEvent(self, event):
        for page in self._pages.values():
            page.deactivate()
        super().closeEvent(event)
