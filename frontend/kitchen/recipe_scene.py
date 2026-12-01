"""Interactive worktop for recipes backed by the gameplay simulator."""

from dataclasses import dataclass
from math import cos, sin
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QTransform
from PySide6.QtWidgets import QGraphicsScene

from gameplay.models import ActionType, HeatLevel, IngredientItem, IngredientState, Station

from .background import paint_station_room
from .equipment import (BOARD_SURFACE, BOWL_BOUNDS, PAN_SURFACE, PLATE_BOUNDS,
                        POT_WATER, bowl_surface, paint_chef_knife)
from .gestures import BowlMotion
from .ingredients import INGREDIENT_ART, draw_ingredient
from .scene import STATION_LABELS, StationItem
from .theme import P, font

ROOMS = {
    'cutting': Station.PREP, 'mixing': Station.MIXING, 'boiling': Station.STOVE,
    'sizzling': Station.STOVE, 'plating': Station.PLATING,
}
TECHNIQUES = {
    'cutting': (ActionType.SLICE, ActionType.CHOP, ActionType.DICE, ActionType.MINCE),
    'mixing': (ActionType.STIR, ActionType.WHISK, ActionType.COMBINE),
    'boiling': (ActionType.BOIL, ActionType.SIMMER),
    'sizzling': (ActionType.SAUTE, ActionType.SIMMER, ActionType.FRY),
    'plating': (),
}
EQUIPMENT_TRANSFORM = QTransform().translate(375, 225).scale(2.2, 2.2)
SURFACES = {
    key: EQUIPMENT_TRANSFORM.mapRect(rect)
    for key, rect in {
        'cutting': BOARD_SURFACE, 'mixing': bowl_surface(BOWL_BOUNDS),
        'boiling': POT_WATER, 'sizzling': PAN_SURFACE,
        'plating': bowl_surface(PLATE_BOUNDS, plate=True),
    }.items()
}
WATER = SURFACES['boiling']
CUT_AREA = SURFACES['cutting'].adjusted(60, 27, -95, -29)
MIX_RING = SURFACES['mixing'].adjusted(60, 19, -60, -19)
SEASON_AREA = QRectF(766, 516, 180, 46)
PANTRY_DROP = QRectF(35, 520, 273, 48)
ROWS_PER_PAGE = 8
LOWER_SPEED = 120  # Scene units per second
MOVE_ALLOWANCE = 24  # Tolerate pointer events arriving in batches
GOLDEN = (0.55, 0.80)

PREP_COUNTS = {
    ActionType.SLICE: 3, ActionType.CHOP: 4, ActionType.DICE: 6, ActionType.MINCE: 7,
}
FOOD_ART = {
    'tomato': ('#E76C58', '#AC3D30', 'produce'),
    'apple': ('#9DBA5B', '#577442', 'produce'),
    'garlic': ('#F2E3CA', '#AA8F70', 'clove'),
    'eggs': ('#F3DDAD', '#BA9573', 'clove'),
    'pasta': ('#E8B650', '#B8802F', 'strands'),
    'fresh basil': ('#75AB61', '#467A4E', 'leaf'),
    'mixed greens': ('#77AB54', '#477847', 'leaf'),
    'chives': ('#81A95B', '#4B8346', 'strands'),
    'lemon': ('#F5D66E', '#C49D31', 'produce'),
    'olive oil': ('#B9A348', '#776A27', 'bottle'),
    'salt': ('#ECEBE2', '#9D9B96', 'grains'),
    'butter': ('#FFE189', '#CAA34C', 'block'),
    'cheddar cheese': ('#EDA951', '#B47D33', 'block'),
    'parmesan': ('#F3D28C', '#BE9453', 'block'),
}


@dataclass
class IngredientDrag:
    item: IngredientItem
    point: QPointF
    timestamp: float
    budget: float = MOVE_ALLOWANCE
    lowered: float = 0.0
    too_fast: bool = False


def paint_food(p, item, center, scale=1.0):
    key = item.name.casefold()
    if key in INGREDIENT_ART:
        draw_ingredient(p, center, key, size=scale)
        return
    fill, edge, shape = FOOD_ART.get(key, ('#D29B65', '#825A44', 'produce'))
    p.save()
    p.translate(center)
    p.scale(scale, scale)
    p.setPen(QPen(QColor(edge), 1.6))
    p.setBrush(QColor(fill))
    if shape == 'strands':
        for x in range(-16, 17, 8):
            p.drawRoundedRect(QRectF(x, -16, 5, 31), 2, 2)
    elif shape in ('block', 'bottle'):
        p.drawRoundedRect(QRectF(-16, -12, 32, 24), 4, 4)
        if shape == 'bottle':
            p.drawRoundedRect(QRectF(-6, -20, 12, 9), 2, 2)
    elif shape in ('leaf', 'grains'):
        for x, y in ((-10, 4), (0, -5), (11, 4)):
            p.drawEllipse(QPointF(x, y), 7, 9)
    else:
        p.drawEllipse(QPointF(), 19 if shape == 'produce' else 13, 14)
        if shape == 'produce':
            p.setPen(QPen(QColor('#537349'), 2))
            p.drawLine(QPointF(), QPointF(0, -17))
    p.restore()


class RecipeScene(QGraphicsScene):
    changed = Signal(str)

    def __init__(self, sim, parent=None):
        super().__init__(0, 0, 1000, 640, parent)
        self.sim = sim
        self.key = 'cutting'
        self.technique = ActionType.CHOP
        self.page = 0
        self._ingredient_order = {item.id: index for index, item in enumerate(sim.pantry_items)}
        self.pointer = QPointF(-50, -50)
        self.selected = None
        self.drag = None
        self.tool = None
        self.cut_count = 0
        self.motion = BowlMotion(MIX_RING, 2)
        self.dwell = 0.0
        self.water = 0.0
        self.splash = 0.0
        self.animation = 0.0
        self.active = False
        self._last = time.monotonic()
        self.timer = QTimer(self)
        self.timer.setInterval(25)
        self.timer.timeout.connect(self.tick)
        self.equipment = {key: StationItem(key, QPointF())
                          for key in ROOMS}

    @property
    def step(self):
        steps = self.sim.challenge.steps
        index = self.sim.current_step_index
        return steps[index] if index < len(steps) else None

    @property
    def station(self):
        return ROOMS[self.key]

    @property
    def surface(self):
        return SURFACES[self.key]

    def surface_path(self):
        path = QPainterPath()
        if self.key == 'cutting':
            path.addRoundedRect(self.surface, 24, 24)
        else:
            path.addEllipse(self.surface)
        return path

    @property
    def technique_step(self):
        step = self.step
        return step if step and step.station == self.station and step.required_action == self.technique else None

    @property
    def duration(self):
        step = self.technique_step
        return step.target_duration if step and step.target_duration > 0 else 4.0

    @property
    def cut_goal(self):
        count = PREP_COUNTS[self.technique]
        step = self.technique_step
        return max(count, step.required_clicks) if step else count

    @property
    def cut_guide(self):
        return self.guide_at(self.cut_count)

    def guide_at(self, count):
        if self.technique == ActionType.DICE and count >= self.cut_goal // 2:
            y = CUT_AREA.top() + CUT_AREA.height() * (count - self.cut_goal // 2 + 1) / (
                self.cut_goal - self.cut_goal // 2 + 1)
            return QPointF(CUT_AREA.left(), y), QPointF(CUT_AREA.right(), y)
        pass_size = self.cut_goal // 2 if self.technique == ActionType.DICE else self.cut_goal
        x = CUT_AREA.left() + CUT_AREA.width() * (count + 1) / (pass_size + 1)
        return QPointF(x, CUT_AREA.top()), QPointF(x, CUT_AREA.bottom())

    def inventory(self):
        items = [item for station in Station for item in self.sim.get_items_at_station(station)]
        return sorted(items, key=lambda item: self._ingredient_order[item.id])

    def rows(self):
        start = self.page * ROWS_PER_PAGE
        items = self.inventory()[start:start + ROWS_PER_PAGE]
        return [(item, QRectF(35, 119 + 48 * i, 273, 43)) for i, item in enumerate(items)]

    def _notify(self, text):
        self.changed.emit(text)
        self.update()

    def enter(self, key):
        self.pointer = QPointF(-50, -50)
        self.key = key
        self.sim.current_station = self.station
        self.selected = next(iter(self.sim.get_items_at_station(self.station)), None)
        actions = TECHNIQUES[key]
        step = self.step
        action = step.required_action if step and step.required_action in actions else next(iter(actions), None)
        self.set_technique(action)

    def set_technique(self, action):
        self.technique = action
        self.drag = self.tool = None
        self.cut_count = 0
        self.dwell = 0.0
        self.active = False
        self.motion = BowlMotion(MIX_RING, 2 if action == ActionType.WHISK else 1)
        self.update()

    def cancel_gesture(self):
        self.drag = self.tool = None
        self.motion.angle = None
        self.active = False
        self.update()

    def set_heat(self, heat):
        if heat == self.sim.stove_heat:
            return
        if (heat == HeatLevel.OFF and self.technique == ActionType.BOIL
                and self.water >= 1 and self.dwell >= self.duration and self.sim.stove_pan):
            self._record_cooking()
        self.sim.set_stove_heat(heat)
        self.active = False
        self.dwell = 0.0
        self._notify(f'Burner {heat.value}.')

    def tick(self):
        now = time.monotonic()
        dt = min(now - self._last, .1)
        self._last = now
        self.advance(dt)

    def advance(self, dt):
        self.animation += dt
        self.splash = max(0.0, self.splash - dt)
        heat = self.sim.stove_heat
        rates = {HeatLevel.OFF: -.45, HeatLevel.LOW: .12, HeatLevel.MEDIUM: .22, HeatLevel.HIGH: .38}
        water_heat = heat if self.technique == ActionType.BOIL else HeatLevel.OFF
        self.water = min(1.0, max(0.0, self.water + rates[water_heat] * dt))
        if self.technique == ActionType.BOIL and self.water >= 1 and heat != HeatLevel.OFF:
            if self.sim.stove_pan and self._targets_ready():
                self.dwell += dt
            else:
                self.dwell = 0.0
        elif self.active:
            self.dwell += dt
        self.update()

    def _targets_ready(self):
        step = self.technique_step
        if step is None:
            return True
        names = {item.name.casefold() for item in self.sim.get_items_at_station(self.station)}
        return all(name.casefold() in names for name in step.target_ingredients)

    def _record_cooking(self):
        previous = self.dwell
        self.sim.perform_stove_action(self.technique, previous)
        self.dwell = 0.0
        self._notify(f'{self.technique.value.capitalize()} complete.')

    def _drop(self, drag):
        item, point = drag.item, drag.point
        if PANTRY_DROP.contains(point):
            if self.sim.move_ingredient(item.id, Station.PANTRY):
                if self.selected == item:
                    self.selected = None
                    self.cut_count = 0
                self._notify(f'{item.name} returned to the pantry.')
            return
        if self.key == 'plating' and SEASON_AREA.contains(point):
            if item.name.casefold() not in self.sim.seasonings_added:
                self.sim.add_seasoning(item.name)
                self._notify(f'{item.name} added as seasoning.')
            return
        if not self.surface_path().contains(point):
            return
        if self.technique == ActionType.BOIL and item.current_station != Station.STOVE:
            if self.water < 1 or self.sim.stove_heat == HeatLevel.OFF:
                self._notify('Wait for a rolling boil before lowering food.')
                return
            if drag.too_fast:
                self.splash = .85
                self._notify('Splash! Lower the ingredient more slowly.')
                return
            if drag.lowered < 65:
                self._notify('Lift the ingredient above the pot, then lower it into the water.')
                return
        moved = self.sim.move_ingredient(item.id, self.station)
        if self.key == 'cutting' and self.selected != item:
            self.selected = item
            self.cut_count = 0
        if moved:
            self._notify(f'{item.name} moved to the {STATION_LABELS[self.key].lower()}.')

    def _knife_hit(self, point):
        if not self.selected or self.selected.current_station != Station.PREP:
            return False
        a, b = self.cut_guide
        if a.x() == b.x():
            return abs(point.x() - a.x()) <= 12 and a.y() <= point.y() <= b.y()
        return abs(point.y() - a.y()) <= 10 and a.x() <= point.x() <= b.x()

    def _cut(self, point):
        if not self._knife_hit(point):
            self._notify('Line up with the dashed guide. Keep fingertips clear of the blade.')
            return
        self.cut_count += 1
        if self.cut_count >= self.cut_goal:
            self.sim.perform_prep(self.technique, self.selected.id)
            self.cut_count = 0
            self._notify(f'{self.selected.name} is {self.selected.state.value}.')
        else:
            self._notify(f'Clean cut. {self.cut_count} of {self.cut_goal}.')

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        point = event.scenePos()
        for item, rect in self.rows():
            if rect.contains(point):
                self.drag = IngredientDrag(item, point, time.monotonic())
                self.update()
                event.accept()
                return
        if self.key == 'cutting' and CUT_AREA.adjusted(-12, -10, 12, 10).contains(point):
            self._cut(point)
        elif self.key == 'mixing' and self.technique != ActionType.COMBINE and self.surface_path().contains(point):
            if not self.sim.mixing_bowl or not self._targets_ready():
                self._notify('Add the recipe ingredients to the bowl first.')
            elif self.motion.follow(point):
                self.tool = point
        elif self.technique in (ActionType.SAUTE, ActionType.SIMMER, ActionType.FRY) and self.surface_path().contains(point):
            if self.sim.stove_heat == HeatLevel.OFF or not self.sim.stove_pan or not self._targets_ready():
                self._notify('Set the heat and add the ingredients for this step first.')
            else:
                self.active = True
                self.dwell = 0.0
                self._notify('Hold over the cookware. Release when the marker reaches the gold zone.')
        self.update()
        event.accept()

    def _move_drag(self, point):
        drag = self.drag
        now = time.monotonic()
        if self.technique == ActionType.BOIL:
            # Meter the final approach. Players can move freely above the pot.
            top = WATER.top()
            before = min(top, max(top - 83, drag.point.y()))
            after = min(top, max(top - 83, point.y()))
            distance = max(0.0, after - before)
            drag.budget = min(MOVE_ALLOWANCE, drag.budget + LOWER_SPEED * (now - drag.timestamp))
            drag.budget -= distance
            drag.lowered = max(0.0, drag.lowered + after - before)
            if drag.budget < 0:
                drag.too_fast = True
        drag.point = point
        drag.timestamp = now

    def mouseMoveEvent(self, event):
        point = event.scenePos()
        self.pointer = point
        if self.drag:
            self._move_drag(point)
        elif self.tool is not None:
            self.tool = point
            self.motion.follow(point)
            if self.motion.progress >= 1:
                self.sim.perform_mix(self.technique)
                self.motion = BowlMotion(MIX_RING, 2 if self.technique == ActionType.WHISK else 1)
                self.tool = None
                self._notify('Mixed evenly.')
        self.update()

    def mouseReleaseEvent(self, event):
        point = event.scenePos()
        if self.drag:
            self._move_drag(point)
            drag, self.drag = self.drag, None
            item = drag.item
            if self.key == 'cutting' and item.current_station == Station.PREP and any(
                    other == item and rect.contains(point) for other, rect in self.rows()):
                self.selected = item
                self.cut_count = 0
            else:
                self._drop(drag)
        elif self.active:
            self.active = False
            phase = self.dwell / (self.duration / .7)
            if GOLDEN[0] <= phase <= GOLDEN[1] and self.surface_path().contains(point):
                self._record_cooking()
            else:
                self.dwell = 0.0
                self._notify('Try again and release in the gold zone.')
        self.tool = None
        self.motion.angle = None
        self.update()

    def drawBackground(self, p, rect):
        stove = self.station == Station.STOVE
        cooktop = QRectF(self.surface.center().x() - 215, 441, 430, 65) if stove else None
        paint_station_room(p, P['mint'], stove=stove, cooktop=cooktop)

    def drawForeground(self, p, rect):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_inventory(p)
        p.save()
        p.setWorldTransform(EQUIPMENT_TRANSFORM, True)
        self.equipment[self.key].paint_equipment(
            p, at_station=True, heated=self.sim.stove_heat != HeatLevel.OFF)
        p.restore()
        self.paint_station(p)
        if self.drag:
            paint_food(p, self.drag.item, self.drag.point, 1.25)

    def paint_inventory(self, p):
        self.panel(p, QRectF(22, 78, 300, 504), '#FFF9F0')
        p.setFont(font(13, True))
        p.setPen(QColor(P['ink']))
        p.drawText(QRectF(35, 89, 275, 27), 'Ingredient counter')
        for item, rect in self.rows():
            self.panel(p, rect, '#FDE8B7' if item == self.selected else '#FFFFFF')
            paint_food(p, item, QPointF(rect.left() + 27, rect.center().y()), .74)
            p.setPen(QColor(P['ink']))
            p.setFont(font(11, True))
            label = f'{item.name} ({item.quantity:g} {item.unit})'
            text_rect = rect.adjusted(49, 2, -7, -19)
            p.drawText(text_rect, p.fontMetrics().elidedText(
                label, Qt.TextElideMode.ElideRight, int(text_rect.width())))
            location = 'Pantry' if item.current_station == Station.PANTRY else item.current_station.value.title()
            p.setFont(font(10))
            p.drawText(rect.adjusted(49, 21, -3, -2), f'{location}  /  {item.state.value}')
        self.panel(p, PANTRY_DROP, '#F3E5D2', 'Return ingredients to pantry')

    def paint_station(self, p):
        items = self.sim.get_items_at_station(self.station)
        if self.key == 'cutting' and self.selected and self.selected.current_station == Station.PREP:
            self.paint_chopping(p)
            a, b = self.cut_guide
            p.setPen(QPen(QColor('#644527'), 8, Qt.PenStyle.DashLine))
            p.drawLine(a, b)
            p.setPen(QPen(QColor('#FFF6BC'), 5, Qt.PenStyle.DashLine))
            p.drawLine(a, b)
            if not self.drag and CUT_AREA.adjusted(-45, -45, 45, 45).contains(self.pointer):
                self.paint_knife(p)
        elif items:
            p.save()
            p.setClipPath(self.surface_path(), Qt.ClipOperation.IntersectClip)
            center = self.surface.center()
            for index, item in enumerate(items):
                angle = index * 2.4
                radius = min(.36, .10 + .055 * index)
                point = center + QPointF(cos(angle) * self.surface.width() * radius,
                                         sin(angle) * self.surface.height() * radius)
                size = .70 if self.key == 'boiling' else .92
                paint_food(p, item, point, size)
            p.restore()
        if self.key == 'mixing' and self.technique != ActionType.COMBINE:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor('#FFF9F0'), 3, Qt.PenStyle.DashLine))
            p.drawEllipse(MIX_RING)
            spoon = self.tool or QPointF(MIX_RING.right(), MIX_RING.center().y())
            p.setPen(QPen(QColor('#D19256'), 10, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(spoon, spoon + QPointF(52, -75))
            self.panel(p, QRectF(500, 511, 250, 40), '#FFF9F0', f'Mixed {self.motion.progress:.0%}')
        elif self.technique == ActionType.BOIL:
            pct = self.dwell / self.duration
            text = f'Water heating {self.water:.0%}'
            if self.water >= 1:
                text = 'Rolling boil. Lower food slowly.' if not self.dwell else (
                    'Turn the heat off.' if pct >= 1 else f'Cooking {pct:.0%}')
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.setPen(QPen(QColor('#CDECF1'), 3, Qt.PenStyle.DashLine))
                p.drawEllipse(WATER.adjusted(3, 3, -3, -3))
                p.save()
                p.setClipPath(self.surface_path(), Qt.ClipOperation.IntersectClip)
                p.setPen(QPen(QColor('#D8F1F5'), 1.2))
                for index in range(8):
                    phase = (self.animation * .95 + index * .37) % 1.0
                    x = WATER.center().x() + 100 * cos(index * 2.4)
                    y = WATER.center().y() + 18 * sin(index * 2.4)
                    p.drawEllipse(QPointF(x, y), 2 + phase * 6, 1 + phase * 3)
                p.restore()
            if self.splash:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor('#D0EFF8'))
                for i in range(9):
                    x = WATER.center().x() + (i - 4) * 20
                    y = WATER.center().y() - (i % 3 + 1) * 26 * (1 - self.splash)
                    p.drawEllipse(QPointF(x, y), 6, 8)
            self.panel(p, QRectF(460, 485, 335, 40), '#FFF9F0', text)
        elif self.station == Station.STOVE:
            self.paint_gauge(p)
        elif self.key == 'plating':
            self.panel(p, SEASON_AREA, '#FFF9F0', 'Drop seasoning here')

    def paint_chopping(self, p):
        item = self.selected
        key = item.name.casefold()
        if key in INGREDIENT_ART:
            fill, edge = INGREDIENT_ART[key]['color'], INGREDIENT_ART[key]['edge']
        else:
            fill, edge, _ = FOOD_ART.get(key, ('#D29B65', '#825A44', 'produce'))
        p.setPen(QPen(QColor(edge), 1.6))
        p.setBrush(QColor(fill))
        if self.cut_count or item.state == IngredientState.RAW:
            produce = CUT_AREA.adjusted(-3, 5, 3, -5)
            p.drawRoundedRect(produce, 22, 22)
            p.setPen(QPen(QColor(255, 255, 255, 96), 3))
            p.drawLine(produce.topLeft() + QPointF(20, 9),
                       produce.topRight() + QPointF(-20, 9))
            p.setPen(QPen(QColor(edge), 3))
            for index in range(self.cut_count):
                p.drawLine(*self.guide_at(index))
            return
        count = PREP_COUNTS[self.technique]
        for i in range(count + 1):
            x = CUT_AREA.center().x() + (i - count / 2) * min(34, 245 / max(1, count))
            y = CUT_AREA.center().y()
            if self.technique in (ActionType.DICE, ActionType.MINCE):
                size = 17 if self.technique == ActionType.DICE else 9
                for dy in (-16, 2):
                    p.drawRoundedRect(QRectF(x, y + dy, size, size), 2, 2)
            else:
                p.drawEllipse(QPointF(x, y), 14, 21 if self.technique == ActionType.SLICE else 14)

    def paint_knife(self, p):
        paint_chef_knife(p, self.pointer, scale=.87)
        p.setPen(QPen(QColor('#FFFFFF'), 1.5))
        p.setBrush(QColor('#287765' if self._knife_hit(self.pointer) else P['ink']))
        p.drawEllipse(self.pointer, 5, 5)

    def paint_gauge(self, p):
        rect = QRectF(460, 516, 335, 24)
        self.panel(p, rect, '#DFE9E6')
        left, right = GOLDEN
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(P['yellow']))
        p.drawRect(QRectF(rect.x() + left * rect.width(), rect.y(), (right - left) * rect.width(), rect.height()))
        x = rect.x() + min(1.0, self.dwell / (self.duration / .7)) * rect.width()
        p.setPen(QPen(QColor(P['ink']), 4))
        p.drawLine(QPointF(x, rect.top() - 4), QPointF(x, rect.bottom() + 4))

    @staticmethod
    def panel(p, rect, color, label=None):
        p.setPen(QPen(QColor('#D6C4AC'), 1.5))
        p.setBrush(QColor(color))
        p.drawRoundedRect(rect, 10, 10)
        if label:
            p.setPen(QColor(P['ink']))
            p.setFont(font(9, True))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)
