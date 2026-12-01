"""Painted kitchen for server-scored recipe challenges."""

import time

from PySide6.QtCore import QPointF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPolygonF
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFrame, QHBoxLayout,
                               QLabel, QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from gameplay.engine import KitchenSimulator
from gameplay.models import ActionType, HeatLevel, Station

from .recipe_scene import ROOMS, ROWS_PER_PAGE, TECHNIQUES, RecipeScene
from .scene import KitchenScene, KitchenView, STATION_LABELS, SceneView

ROOM_HINTS = {
    'cutting': 'Drag food to the board and choose a cut. Click each guide with the knife tip. Keep fingertips clear.',
    'mixing': 'Drag ingredients into the bowl. Hold and trace the ring to stir or whisk. Keep the bowl steady.',
    'boiling': 'Heat water first. Lower ingredients slowly, then turn the heat off when cooked.',
    'sizzling': 'Set the heat, drag food into the pan, then hold and release in the gold zone.',
    'plating': 'Drag the food onto the plate. Drop seasonings on the seasoning area.',
}
ACTION_LABELS = {ActionType.SAUTE: 'Saut\u00e9'}


RECIPE_STYLE = """
QWidget { font-family: "Segoe UI", Arial, sans-serif; }
QWidget#recipeKitchen { background: #FFF9F0; }
QFrame#recipeGuide {
    background: #FFFDF8; border: 1px solid #CDBEAB; border-radius: 12px;
}
QLabel { color: #28332F; font-size: 14px; }
QLabel#recipeTitle { font-size: 18px; font-weight: 700; }
QLabel#stepTitle { color: #244A40; font-size: 16px; font-weight: 700; }
QLabel#controlLabel { color: #394640; font-weight: 700; }
QLabel#recipeFeedback {
    background: #FFF0CA; border: 1px solid #D7BB6A; border-radius: 8px;
    color: #453410; padding: 8px;
}
QPushButton, QComboBox {
    background: #FFFFFF; color: #25332E; border: 1px solid #897E6F;
    border-radius: 7px; padding: 6px 9px; font-size: 13px; font-weight: 600;
}
QPushButton:hover, QComboBox:hover { background: #F6E9D7; }
QPushButton:focus, QComboBox:focus { border: 2px solid #2D6859; }
QPushButton:checked, QPushButton#recipePrimary {
    background: #286252; color: #FFFFFF; border-color: #286252;
}
QPushButton:checked:hover, QPushButton#recipePrimary:hover { background: #1C5042; }
QPushButton:disabled { background: #EAE5DC; color: #5F5B53; border-color: #C1B9AD; }
QComboBox { padding-right: 26px; }
QComboBox::drop-down {
    subcontrol-origin: padding; subcontrol-position: top right;
    width: 23px; border-left: 1px solid #CDBEAB;
}
QComboBox QAbstractItemView {
    background: #FFFFFF; color: #25332E;
    selection-background-color: #286252; selection-color: #FFFFFF;
}
"""


class StationComboBox(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#25332E'))
        x, y = self.width() - 13, self.height() / 2
        p.drawPolygon(QPolygonF([QPointF(x - 4, y - 2), QPointF(x + 4, y - 2), QPointF(x, y + 3)]))


class RecipeKitchen(QWidget):
    cooking_finished = Signal(object)
    back_to_hub_requested = Signal()

    def __init__(self, challenge, parent=None):
        super().__init__(parent)
        self.setObjectName('recipeKitchen')
        self.setStyleSheet(RECIPE_STYLE)
        self.sim = KitchenSimulator(challenge)
        self.worktop = RecipeScene(self.sim, self)
        self.worktop.changed.connect(self._on_action)
        self._step_index = self.sim.current_step_index

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        top = QHBoxLayout()
        exit_button = QPushButton('Back to lessons')
        exit_button.clicked.connect(self._exit)
        top.addWidget(exit_button)
        self.title = QLabel(challenge.title)
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setWordWrap(True)
        self.title.setObjectName('recipeTitle')
        top.addWidget(self.title, 1)
        self.clock = QLabel()
        top.addWidget(self.clock)
        top.addWidget(QLabel(f'{challenge.base_xp} base XP'))
        layout.addLayout(top)

        nav = QHBoxLayout()
        nav_group = QButtonGroup(self)
        self.room_buttons = {}
        for key, label in [('home', 'Kitchen'), *[(key, STATION_LABELS[key]) for key in ROOMS]]:
            button = QPushButton(label)
            button.setCheckable(True)
            nav_group.addButton(button)
            self.room_buttons[key] = button
            if key == 'home':
                button.clicked.connect(self.open_kitchen)
            else:
                button.clicked.connect(lambda _, room=key: self.open_station(room))
            nav.addWidget(button)
        nav.addStretch()
        layout.addLayout(nav)

        work_area = QHBoxLayout()
        work_area.setSpacing(10)
        self.views = QStackedWidget()
        self.hub_scene = KitchenScene(tuple(ROOMS), show_ingredients=False)
        self.hub_scene.station_clicked.connect(self.open_station)
        self.hub_view = KitchenView(self.hub_scene)
        self.station_view = SceneView(self.worktop)
        self.views.addWidget(self.hub_view)
        self.views.addWidget(self.station_view)
        work_area.addWidget(self.views, 1)

        self.guide = QFrame()
        self.guide.setObjectName('recipeGuide')
        self.guide.setFixedWidth(248)
        guide = QVBoxLayout(self.guide)
        guide.setContentsMargins(13, 13, 13, 13)
        guide.setSpacing(8)
        self.step_title = QLabel()
        self.step_title.setObjectName('stepTitle')
        self.step_title.setTextFormat(Qt.TextFormat.PlainText)
        self.step_title.setWordWrap(True)
        guide.addWidget(self.step_title)
        self.instruction = QLabel()
        self.instruction.setTextFormat(Qt.TextFormat.PlainText)
        self.instruction.setWordWrap(True)
        guide.addWidget(self.instruction)
        self.next_step = QPushButton('Go to next step')
        self.next_step.setObjectName('recipePrimary')
        self.next_step.clicked.connect(self._go_to_step)
        guide.addWidget(self.next_step)

        self.controls = QWidget()
        control_layout = QVBoxLayout(self.controls)
        control_layout.setContentsMargins(0, 8, 0, 0)
        control_layout.setSpacing(6)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        control_layout.addWidget(self.hint)
        self.technique = StationComboBox()
        self.technique.setAccessibleName('Technique')
        self.technique.currentIndexChanged.connect(self._set_technique)
        self.technique_label = QLabel('Technique')
        self.technique_label.setObjectName('controlLabel')
        self.technique_label.setBuddy(self.technique)
        control_layout.addWidget(self.technique_label)
        control_layout.addWidget(self.technique)
        self.heat = StationComboBox()
        self.heat.setAccessibleName('Burner heat')
        for level in HeatLevel:
            self.heat.addItem(f'{level.value.title()} heat', level.value)
        self.heat.currentIndexChanged.connect(self._set_heat)
        self.heat_label = QLabel('Burner heat')
        self.heat_label.setObjectName('controlLabel')
        self.heat_label.setBuddy(self.heat)
        control_layout.addWidget(self.heat_label)
        control_layout.addWidget(self.heat)
        self.serve = QPushButton('Serve dish')
        self.serve.setObjectName('recipePrimary')
        self.serve.clicked.connect(self._serve)
        control_layout.addWidget(self.serve)
        pages = QHBoxLayout()
        self.previous = QPushButton('Previous')
        self.previous.setAccessibleName('Previous ingredients')
        self.previous.clicked.connect(lambda: self._page(-1))
        pages.addWidget(self.previous)
        self.more = QPushButton('More')
        self.more.setAccessibleName('More ingredients')
        self.more.clicked.connect(lambda: self._page(1))
        pages.addWidget(self.more)
        control_layout.addLayout(pages)
        self.feedback = QLabel()
        self.feedback.setObjectName('recipeFeedback')
        self.feedback.setWordWrap(True)
        control_layout.addWidget(self.feedback)
        guide.addWidget(self.controls)
        guide.addStretch()
        work_area.addWidget(self.guide)
        layout.addLayout(work_area, 1)

        self.worktop.timer.start()
        self.clock_timer = QTimer(self)
        self.clock_timer.setInterval(150)
        self.clock_timer.timeout.connect(self._update_clock)
        self.clock_timer.start()
        self._update_clock()
        self.open_kitchen()

    def _update_clock(self):
        elapsed = max(0, time.time() - self.sim.start_time)
        limit = self.sim.challenge.time_limit_seconds
        self.clock.setText(f'Time {elapsed:.1f}s / {limit}s')
        self.clock.setStyleSheet('color: #B9473A; font-weight: bold;' if elapsed > limit else '')

    def _update_step(self):
        step = self.worktop.step
        if step:
            self.step_title.setText(f'Step {step.step_number}  {step.title}')
            self.instruction.setText(step.instruction)
        else:
            self.step_title.setText('Ready to serve')
            self.instruction.setText('Plate the dish and serve when you are ready.')
        self.next_step.setEnabled(not self.sim.is_finished)

    def _go_to_step(self):
        step = self.worktop.step
        if not step or step.station == Station.PLATING:
            room = 'plating'
        elif step.station == Station.STOVE:
            room = 'boiling' if step.required_action == ActionType.BOIL else 'sizzling'
        elif step.station == Station.MIXING:
            room = 'mixing'
        else:
            room = 'cutting'
        self.open_station(room)

    def open_kitchen(self):
        self.worktop.cancel_gesture()
        self.views.setCurrentWidget(self.hub_view)
        self.room_buttons['home'].setChecked(True)
        self.controls.hide()
        self._update_step()

    def open_station(self, key):
        self.worktop.enter(key)
        self.room_buttons[key].setChecked(True)
        self._sync_picker()
        self.heat.blockSignals(True)
        self.heat.setCurrentIndex(self.heat.findData(self.sim.stove_heat.value))
        self.heat.blockSignals(False)
        on_stove = self.worktop.station == Station.STOVE
        self.heat.setVisible(on_stove)
        self.heat_label.setVisible(on_stove)
        self.serve.setVisible(key == 'plating')
        self.hint.setText(ROOM_HINTS[key])
        self._show_feedback('')
        self.views.setCurrentWidget(self.station_view)
        self.controls.show()
        self._page(0)
        self._update_step()

    def _sync_picker(self):
        options = TECHNIQUES[self.worktop.key]
        self.technique.blockSignals(True)
        self.technique.clear()
        for action in options:
            self.technique.addItem(ACTION_LABELS.get(action, action.value.capitalize()), action.value)
        if self.worktop.technique is not None:
            self.technique.setCurrentIndex(self.technique.findData(self.worktop.technique.value))
        self.technique.blockSignals(False)
        self.technique.setVisible(bool(options))
        self.technique_label.setVisible(bool(options))

    def _set_technique(self, index):
        if index >= 0:
            self.worktop.set_technique(ActionType(self.technique.itemData(index)))

    def _set_heat(self, index):
        if index >= 0:
            self.worktop.set_heat(HeatLevel(self.heat.itemData(index)))

    def _page(self, change):
        last = max(0, (len(self.worktop.inventory()) - 1) // ROWS_PER_PAGE)
        self.worktop.page = max(0, min(last, self.worktop.page + change))
        self.previous.setVisible(last > 0)
        self.more.setVisible(last > 0)
        self.previous.setEnabled(self.worktop.page > 0)
        self.more.setEnabled(self.worktop.page < last)
        self.worktop.update()

    def _show_feedback(self, message):
        self.feedback.setText(message)
        self.feedback.setVisible(bool(message))

    def _on_action(self, message):
        self._show_feedback(message)
        if self._step_index != self.sim.current_step_index:
            self._step_index = self.sim.current_step_index
            step = self.worktop.step
            if step and step.required_action in TECHNIQUES[self.worktop.key]:
                self.worktop.set_technique(step.required_action)
                self._sync_picker()
        self._update_step()

    def stop(self):
        self.worktop.timer.stop()
        self.clock_timer.stop()

    def _serve(self):
        if self.sim.is_finished:
            return
        if self.sim.stove_heat != HeatLevel.OFF:
            self._show_feedback('Turn off the stove before serving.')
            return
        if not self.sim.plate:
            self._show_feedback('Drag food onto the plate before serving.')
            return
        self.stop()
        self.cooking_finished.emit(self.sim.finish_and_serve())

    def _exit(self):
        self.stop()
        self.back_to_hub_requested.emit()

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)
