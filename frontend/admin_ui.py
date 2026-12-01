"""Administrator forms for recipe and playable challenge content."""
from copy import deepcopy
import math
from uuid import uuid4

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
    QFormLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QScrollArea, QSpinBox, QTabWidget, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget)

from gameplay.recipes import get_challenge_by_id
if __package__:
    from .async_requests import RequestRunner
else:
    from async_requests import RequestRunner


TECHNIQUES = {
    "slice": "prep", "chop": "prep", "dice": "prep", "mince": "prep",
    "whisk": "mixing", "stir": "mixing", "combine": "mixing",
    "boil": "stove", "simmer": "stove", "saute": "stove", "fry": "stove",
    "serve": "plating", "add_to_plate": "plating", "season_salt": "plating",
    "season_pepper": "plating", "season_herbs": "plating", "garnish": "plating",
}


def integer(value, maximum=1000):
    widget = QSpinBox()
    widget.setRange(1, maximum)
    widget.setValue(value or 1)
    return widget


def decimal(value, maximum=3600):
    widget = QDoubleSpinBox()
    widget.setRange(0, maximum)
    widget.setValue(value)
    return widget


class ContentEditor(QDialog):
    def __init__(self, kind, data=None, recipes=(), parent=None):
        super().__init__(parent)
        self.kind = kind
        self.original = deepcopy(data or {})
        initial = deepcopy(data or (get_challenge_by_id(1).to_dict() if kind == "challenges" else {}))
        self.payload = None
        self.setWindowTitle(("Edit " if data else "Create ") + ("challenge" if kind == "challenges" else "recipe"))
        self.resize(1000, 740)
        layout = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        content = QVBoxLayout(body)
        form = QFormLayout()
        self.title = QLineEdit(initial.get("title", "") if data else "")
        self.title.setMaxLength(200)
        self.description = QTextEdit(initial.get("description") or "")
        self.description.setMaximumHeight(80)
        self.servings = integer(initial.get("servings", 1))
        form.addRow("Title", self.title)
        form.addRow("Description", self.description)
        form.addRow("Servings", self.servings)
        if kind == "challenges":
            self.difficulty = QComboBox()
            self.difficulty.addItems(["Beginner", "Intermediate", "Advanced"])
            self.difficulty.setCurrentText(initial.get("difficulty", "Beginner"))
            self.xp = integer(initial.get("base_xp", 100))
            self.time_limit = integer(initial.get("time_limit_seconds", 120), 3600)
            self.tip = QLineEdit(initial.get("chef_tip") or "")
            self.linked_recipe = QComboBox()
            self.linked_recipe.addItem("No linked recipe", None)
            for recipe in recipes:
                self.linked_recipe.addItem(recipe["title"], recipe["id"])
            self.linked_recipe.setCurrentIndex(max(0, self.linked_recipe.findData(initial.get("recipe_id"))))
            form.addRow("Difficulty", self.difficulty)
            form.addRow("Base XP", self.xp)
            form.addRow("Time limit (seconds)", self.time_limit)
            form.addRow("Chef tip", self.tip)
            form.addRow("Linked recipe", self.linked_recipe)
        else:
            self.instructions = QTextEdit(initial.get("instructions") or "")
            form.addRow("Instructions", self.instructions)
        content.addLayout(form)
        content.addWidget(QLabel("Ingredients"))
        self.ingredients = QTableWidget(0, 3)
        self.ingredients.setHorizontalHeaderLabels(["Name", "Quantity", "Unit"])
        self.ingredients.horizontalHeader().setStretchLastSection(True)
        self.ingredients.setMinimumHeight(180)
        for item in initial.get("ingredients", []):
            self.add_ingredient(item)
        content.addWidget(self.ingredients)
        content.addLayout(self.row_controls(self.ingredients, self.add_ingredient, "ingredient"))
        if kind == "challenges":
            guidance = QLabel("Steps run in row order. Finish with Serve. List target ingredients separated by commas.")
            guidance.setWordWrap(True)
            content.addWidget(guidance)
            self.steps = QTableWidget(0, 9)
            self.steps.setHorizontalHeaderLabels(["Title", "Instruction", "Technique", "Ingredients", "Heat", "Seconds", "Tolerance", "Knife cuts", "Hint"])
            self.steps.setMinimumHeight(230)
            for step in initial.get("steps", []):
                self.add_step(step)
            content.addWidget(self.steps)
            content.addLayout(self.row_controls(self.steps, self.add_step, "step"))
        self.error = QLabel()
        self.error.setWordWrap(True)
        content.addWidget(self.error)
        scroll.setWidget(body)
        layout.addWidget(scroll)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def row_controls(self, table, add, label):
        row = QHBoxLayout()
        plus = QPushButton(f"Add {label}")
        plus.clicked.connect(lambda: add())
        minus = QPushButton(f"Remove selected {label}")
        minus.clicked.connect(lambda: table.removeRow(table.currentRow()) if table.currentRow() >= 0 else None)
        row.addWidget(plus)
        row.addWidget(minus)
        row.addStretch()
        return row

    def add_ingredient(self, data=None):
        data = data or {}
        row = self.ingredients.rowCount()
        self.ingredients.insertRow(row)
        values = [data.get("name", data.get("ingredient", {}).get("name", "")), data.get("quantity") or 1, data.get("unit") or "pcs"]
        for column, value in enumerate(values):
            self.ingredients.setItem(row, column, QTableWidgetItem(str(value)))
        self.ingredients.item(row, 0).setData(Qt.ItemDataRole.UserRole, data.get("id", str(uuid4())))

    def add_step(self, data=None):
        data = data or {}
        row = self.steps.rowCount()
        self.steps.insertRow(row)
        for column, value in ((0, data.get("title", "")), (1, data.get("instruction", "")),
                              (3, ", ".join(data.get("target_ingredients", []))), (8, data.get("hint", ""))):
            self.steps.setItem(row, column, QTableWidgetItem(value))
        technique = QComboBox()
        for action in TECHNIQUES:
            technique.addItem(action.replace("_", " ").title(), action)
        technique.setCurrentIndex(max(0, technique.findData(data.get("required_action", "chop"))))
        self.steps.setCellWidget(row, 2, technique)
        heat = QComboBox()
        heat.addItems(["Not needed", "low", "medium", "high"])
        heat.setCurrentText(data.get("target_heat") or "Not needed")
        self.steps.setCellWidget(row, 4, heat)
        self.steps.setCellWidget(row, 5, decimal(data.get("target_duration", 0)))
        self.steps.setCellWidget(row, 6, decimal(data.get("duration_tolerance", 3)))
        self.steps.setCellWidget(row, 7, integer(data.get("required_clicks", 3), 100))

    def save(self):
        try:
            title = self.title.text().strip()
            if not title:
                raise ValueError("Enter a title.")
            ingredients = []
            for row in range(self.ingredients.rowCount()):
                name, amount, unit = [self.ingredients.item(row, c).text().strip() for c in range(3)]
                amount = float(amount)
                if not name or len(name) > 100 or not unit or len(unit) > 30 or not math.isfinite(amount) or not 0 < amount <= 99999999.99:
                    raise ValueError("Each ingredient needs a name (up to 100 characters), positive quantity, and unit (up to 30 characters).")
                if self.kind == "recipes" and round(amount, 2) != amount:
                    raise ValueError("Recipe quantities support up to two decimal places.")
                item = dict(name=name, quantity=amount, unit=unit)
                if self.kind == "challenges":
                    item["id"] = self.ingredients.item(row, 0).data(Qt.ItemDataRole.UserRole)
                ingredients.append(item)
            if len({i["name"].casefold() for i in ingredients}) != len(ingredients):
                raise ValueError("Use each ingredient name once.")
            result = dict(title=title, description=self.description.toPlainText().strip(), servings=self.servings.value(), ingredients=ingredients)
            if self.kind == "recipes":
                result["instructions"] = self.instructions.toPlainText().strip()
            else:
                steps = []
                names = {i["name"].casefold() for i in ingredients}
                for row in range(self.steps.rowCount()):
                    action = self.steps.cellWidget(row, 2).currentData()
                    targets = [n.strip() for n in self.steps.item(row, 3).text().split(",") if n.strip()]
                    step_title, instruction = [self.steps.item(row, c).text().strip() for c in (0, 1)]
                    heat = self.steps.cellWidget(row, 4).currentText()
                    duration = self.steps.cellWidget(row, 5).value()
                    if not step_title or not instruction or not targets or any(n.casefold() not in names for n in targets):
                        raise ValueError(f"Step {row + 1} needs a title, instruction, and ingredients from this recipe.")
                    if TECHNIQUES[action] == "stove" and (heat == "Not needed" or duration <= 0):
                        raise ValueError(f"Step {row + 1} needs heat and a positive cooking time.")
                    steps.append(dict(step_number=row + 1, title=step_title, instruction=instruction,
                                      station=TECHNIQUES[action], required_action=action, target_ingredients=targets,
                                      target_heat=None if heat == "Not needed" else heat, target_duration=duration,
                                      duration_tolerance=self.steps.cellWidget(row, 6).value(),
                                      required_clicks=self.steps.cellWidget(row, 7).value(), hint=self.steps.item(row, 8).text().strip()))
                if not ingredients or not steps or steps[-1]["required_action"] != "serve":
                    raise ValueError("Add ingredients and steps, ending with Serve.")
                result.update(steps=steps, difficulty=self.difficulty.currentText(), base_xp=self.xp.value(),
                              time_limit_seconds=self.time_limit.value(), chef_tip=self.tip.text().strip(),
                              recipe_id=self.linked_recipe.currentData())
            self.payload = result
            self.accept()
        except ValueError as exc:
            self.error.setText(str(exc))


class AdminHubWidget(QWidget):
    signout_requested = Signal()

    def __init__(self, username, api_client, token, parent=None):
        super().__init__(parent)
        self.client, self.token = api_client, token
        self.tasks = RequestRunner(self)
        self.tasks.busy_changed.connect(self._busy_changed)
        self.tasks.settled.connect(self._finish_close)
        self._closing = False
        self.catalog = {"recipes": [], "challenges": []}
        layout = QVBoxLayout(self)
        title = QLabel(f"Kitchen management — {username}")
        title.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(title)
        header = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh content")
        self.refresh_btn.clicked.connect(self.refresh_progress)
        header.addWidget(self.refresh_btn)
        signout = QPushButton("Sign out")
        signout.clicked.connect(self.signout_requested.emit)
        header.addWidget(signout)
        layout.addLayout(header)
        self.status_lbl = QLabel()
        self.status_lbl.setWordWrap(True)
        layout.addWidget(self.status_lbl)
        self.tabs = QTabWidget()
        self.lists = {}
        for kind in ("challenges", "recipes"):
            page = QWidget()
            body = QVBoxLayout(page)
            listing = QListWidget()
            self.lists[kind] = listing
            body.addWidget(listing)
            buttons = QHBoxLayout()
            for text, callback in (("Create", lambda _, k=kind: self.edit(k)),
                                   ("Edit selected", lambda _, k=kind: self.edit(k, True)),
                                   ("Delete selected", lambda _, k=kind: self.delete(k))):
                button = QPushButton(text)
                button.clicked.connect(callback)
                buttons.addWidget(button)
            body.addLayout(buttons)
            self.tabs.addTab(page, kind.title())
        layout.addWidget(self.tabs)
        QTimer.singleShot(0, self.refresh_progress)

    def _busy_changed(self, busy):
        self.tabs.setEnabled(not busy)
        self.refresh_btn.setEnabled(not busy)
        if busy:
            self.status_lbl.setText("Updating kitchen content...")

    def _failed(self, message):
        self.status_lbl.setText(message)

    def refresh_progress(self):
        if self._closing:
            return
        self.tasks.start(lambda: (self.client.get_challenges(self.token), self.client.get_recipes(self.token)),
                         self._loaded, self._failed)

    def _loaded(self, data):
        self.status_lbl.setText("")
        for kind, records in zip(("challenges", "recipes"), data):
            self.catalog[kind] = records
            self.lists[kind].clear()
            for record in records:
                item = QListWidgetItem(record["title"])
                item.setData(Qt.ItemDataRole.UserRole, record)
                self.lists[kind].addItem(item)

    def edit(self, kind, selected=False):
        item = self.lists[kind].currentItem() if selected else None
        if selected and item is None:
            self.status_lbl.setText("Select an item to edit.")
            return
        record = item.data(Qt.ItemDataRole.UserRole) if item else None
        editor = ContentEditor(kind, record, self.catalog["recipes"], self)
        if editor.exec() == QDialog.DialogCode.Accepted:
            # Keep the entered form available if the server rejects a save.
            self._save_editor(kind, record, editor)

    def _save_editor(self, kind, record, editor):
        noun = "challenge" if kind == "challenges" else "recipe"
        operation = getattr(self.client, ("update_" if record else "create_") + noun)
        def save():
            return operation(record["id"], editor.payload, self.token) if record else operation(editor.payload, self.token)
        def failed(message):
            self._failed(message)
            if not self._closing and QMessageBox.warning(self, "Content not saved", message,
                    QMessageBox.StandardButton.Retry | QMessageBox.StandardButton.Cancel) == QMessageBox.StandardButton.Retry:
                if editor.exec() == QDialog.DialogCode.Accepted:
                    self._save_editor(kind, record, editor)
        self.tasks.start(save, lambda _: self.refresh_progress(), failed)

    def delete(self, kind):
        item = self.lists[kind].currentItem()
        if item is None:
            self.status_lbl.setText("Select an item to delete.")
            return
        record = item.data(Qt.ItemDataRole.UserRole)
        message = f"Delete {record['title']}?"
        if kind == "challenges":
            message += " Its recorded attempts and best stars will also be removed. Earned XP is kept."
        if QMessageBox.question(self, "Delete content", message) != QMessageBox.StandardButton.Yes:
            return
        operation = self.client.delete_challenge if kind == "challenges" else self.client.delete_recipe
        self.tasks.start(lambda: operation(record["id"], self.token), lambda _: self.refresh_progress(), self._failed)

    def closeEvent(self, event):
        if self.tasks.busy:
            self._closing = True
            event.ignore()
        else:
            super().closeEvent(event)

    def _finish_close(self):
        if self._closing:
            self.close()
