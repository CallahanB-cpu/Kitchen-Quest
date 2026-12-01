"""Choose ingredients for the kitchen's recipe challenge."""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QDialog, QDialogButtonBox, QGroupBox,
                               QHBoxLayout, QLabel, QRadioButton, QVBoxLayout)

from ..ingredient_counter import inventory_label
from .ingredients import (PANTRY, RECIPE_NAME, STATION_ORDER, draw_ingredient,
                          pantry_options, station_recipe_name)
from .scene import STATION_LABELS


class PantryDialog(QDialog):
    def __init__(self, pantry, parent=None):
        super().__init__(parent)
        self.pantry = pantry
        self.setWindowTitle('Pantry')
        self.setMinimumWidth(620)
        self.setStyleSheet('QDialog { background: #FFF9F0; }')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)
        heading = QLabel(RECIPE_NAME)
        heading.setStyleSheet('font-size: 20px; font-weight: bold; color: #B9473A;')
        layout.addWidget(heading)
        layout.addWidget(QLabel('Select an ingredient to move it to its station. '
                                'Its previous ingredient returns to the pantry.'))

        self.options = {}
        for station in STATION_ORDER:
            required = station_recipe_name(station).lower()
            box = QGroupBox(f'{STATION_LABELS[station]} needs {required}')
            row = QHBoxLayout(box)
            group = QButtonGroup(box)
            for key in pantry_options(station):
                button = QRadioButton()
                button.setAccessibleName(PANTRY[key]['name'])
                pixmap = QPixmap(68, 56)
                pixmap.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pixmap)
                draw_ingredient(painter, QPointF(34, 28), key, size=0.73)
                painter.end()
                button.setIcon(QIcon(pixmap))
                button.setIconSize(pixmap.size())
                group.addButton(button)
                self.options[key] = button
                button.clicked.connect(lambda checked, s=station, k=key: pantry.choose(s, k))
                row.addWidget(button)
            layout.addWidget(box)

        self.match_label = QLabel()
        layout.addWidget(self.match_label)
        controls = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        controls.rejected.connect(self.reject)
        layout.addWidget(controls)
        pantry.changed.connect(self.refresh)
        self.refresh()

    def refresh(self):
        for station in STATION_ORDER:
            selected = self.pantry.choice(station)
            for key in pantry_options(station):
                button = self.options[key]
                assigned = key == selected
                button.setChecked(assigned)
                quantity, unit = (3, 'portions') if station == 'boiling' else (1, 'piece')
                location = STATION_LABELS[station] if assigned else 'Pantry'
                button.setText(inventory_label(PANTRY[key]['name'], quantity, unit, location))
        self.match_label.setText(f'{self.pantry.match_count()} of {len(STATION_ORDER)} '
                                 'ingredients match the recipe.')
