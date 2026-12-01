"""Boiling station: add vegetables, control the heat and simmer the pot."""

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from ..theme import P, font, vgrad
from .base import StationScene

HEAT_NAMES = ('Off', 'Medium', 'High')
HEAT_RATE = (0.0, 0.055, 0.12)
WATER_RATE = (-0.24, 0.16, 0.34)
NEEDED_VEG = 3

POT_RIM = QRectF(272, 300, 296, 78)
WATER = QRectF(286, 314, 268, 52)
POT_CENTER = QPointF(420, 420)

VEG = (
    {'name': 'Potato', 'color': '#E8C07A', 'edge': '#B98A45', 'pos': QPointF(370, 342), 'r': (23, 16)},
    {'name': 'Carrot', 'color': '#F28C45', 'edge': '#C9692A', 'pos': QPointF(424, 348), 'r': (20, 14)},
    {'name': 'Celery', 'color': '#8DCEB4', 'edge': '#5C9E82', 'pos': QPointF(474, 340), 'r': (19, 13)},
)


class BoilingScene(StationScene):
    stove = True

    def __init__(self, key='boiling'):
        super().__init__(key)
        self.elapsed = 0.0
        self.ingredients = 0
        self.heat = 0
        self.cook = 0.0
        self.water = 0.0
        self.bubbles = []
        self.splashes = []
        self._spawn = 0.0
        self.scene_reset()

    # -- state ------------------------------------------------------------
    def scene_reset(self):
        self.ingredients = 0
        self.heat = 0
        self.cook = 0.0
        self.water = 0.0
        self.bubbles.clear()
        self.splashes.clear()
        self._spawn = 0.0
        self.progress.emit(self.progress_text())

    @property
    def is_boiling(self):
        return self.heat > 0 and self.water >= 1.0

    @property
    def water_status(self):
        if self.is_boiling:
            return 'Rolling boil'
        if self.heat:
            return f'Water heating {min(99, int(self.water * 100))}%'
        return 'Heat off'

    def progress_text(self):
        return (f'Cook {int(self.cook * 100)}%  \u00b7  '
                f'{self.ingredients}/{NEEDED_VEG} portions  \u00b7  {self.water_status}')

    # -- controls ---------------------------------------------------------
    def scene_buttons(self):
        return {
            'add': QRectF(742, 420, 196, 60),
            'off': QRectF(742, 190, 196, 46),
            'med': QRectF(742, 246, 196, 46),
            'high': QRectF(742, 302, 196, 46),
        }

    def on_button(self, name):
        if name == 'add':
            self.add_vegetable()
        elif name in ('off', 'med', 'high'):
            self.set_heat({'off': 0, 'med': 1, 'high': 2}[name])
            self.toast(f'Heat set to {HEAT_NAMES[self.heat]}', P['blue_dark'], 1.4)
        else:
            super().on_button(name)

    def set_heat(self, level):
        self.heat = max(0, min(2, level))
        self.progress.emit(self.progress_text())

    def add_vegetable(self, announce=True):
        if self.done or self.ingredients >= NEEDED_VEG:
            return
        if not self.is_boiling:
            if announce:
                self.toast('Wait for a rolling boil before adding food.', P['blue_dark'])
            return
        veg = VEG[self.ingredients]
        self.ingredients += 1
        self.splashes.append({
            'x': veg['pos'].x(), 'y': WATER.center().y(),
            'vx': random.uniform(-45, 45), 'vy': random.uniform(-120, -60),
            'life': 0.6, 'max': 0.6,
        })
        if announce:
            self.toast(f"{veg['name']} added  ·  {self.ingredients}/{NEEDED_VEG}",
                       P['blue_dark'], 1.6)
        self.progress.emit(self.progress_text())

    # -- simulation -------------------------------------------------------
    def advance(self, dt):
        super().advance(dt)
        self.elapsed += dt

        previous_status = self.progress_text()
        was_boiling = self.is_boiling
        if not self.done:
            self.water = min(1.0, max(0.0, self.water + WATER_RATE[self.heat] * dt))
            if self.is_boiling and not was_boiling and self.ingredients < NEEDED_VEG:
                self.toast('Rolling boil! Lower food gently to avoid splashes.',
                           P['blue_dark'], 3.0)
            if self.ingredients and self.is_boiling:
                rate = HEAT_RATE[self.heat] * (0.4 + 0.6 * self.ingredients / NEEDED_VEG)
                self.cook = min(1.0, self.cook + rate * dt)
                if self.ingredients < NEEDED_VEG:
                    self.cook = min(self.cook, 0.92)

        if self.progress_text() != previous_status:
            self.progress.emit(self.progress_text())

        if not self.done and self.cook >= 1.0:
            self.toast('Comforting and hot! Lunch is ready.', P['coral_dark'], 3.0)
            self.set_complete()

        # New bubbles rise faster with more heat.
        if self.is_boiling:
            self._spawn -= dt
            interval = 0.16 if self.heat == 1 else 0.07
            while self._spawn <= 0:
                self._spawn += interval
                self.bubbles.append({
                    'x': random.uniform(WATER.left() + 24, WATER.right() - 24),
                    'y': random.uniform(WATER.center().y(), WATER.bottom() - 6),
                    'r': random.uniform(2.0, 5.0),
                    'speed': random.uniform(18, 42) * (1.0 if self.heat == 1 else 1.7),
                    'wob': random.uniform(0, 6.28),
                })
        for b in self.bubbles:
            b['y'] -= b['speed'] * dt
            b['x'] += math.sin(self.elapsed * 5 + b['wob']) * 10 * dt
        self.bubbles = [b for b in self.bubbles if b['y'] > WATER.top() + 3]

        for s in self.splashes:
            s['life'] -= dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
            s['vy'] += 320 * dt
        self.splashes = [s for s in self.splashes if s['life'] > 0]

    # -- painting ---------------------------------------------------------
    def paint_scene(self, p):
        self.paint_flames(p)
        self.paint_pot(p)
        self.paint_steam(p)
        self.paint_splashes(p)
        self.paint_cook_card(p)
        self.paint_controls(p)

    def paint_flames(self, p):
        if not self.heat:
            return
        p.setPen(Qt.PenStyle.NoPen)
        strength = 1.0 if self.heat == 2 else 0.6
        p.setBrush(QColor(240, 111, 91, int(70 * strength)))
        p.drawEllipse(QRectF(292, 500, 256, 54))
        for i in range(9):
            x = 305 + i * 29
            flick = math.sin(self.elapsed * 9 + i * 1.7) * 5
            h = (34 if self.heat == 2 else 22) + flick
            flame = QPainterPath()
            flame.moveTo(x - 11, 540)
            flame.quadTo(x - 8, 540 - h * 0.6, x, 540 - h)
            flame.quadTo(x + 10, 540 - h * 0.55, x + 11, 540)
            flame.closeSubpath()
            p.setBrush(QColor(248, 198, 92, int(220 * strength)))
            p.drawPath(flame)
            inner = QPainterPath()
            inner.moveTo(x - 5, 540)
            inner.quadTo(x - 4, 540 - h * 0.45, x, 540 - h * 0.68)
            inner.quadTo(x + 5, 540 - h * 0.4, x + 5, 540)
            inner.closeSubpath()
            p.setBrush(QColor(131, 187, 208, 220))
            p.drawPath(inner)

    def paint_pot(self, p):
        # shadow / heat glow
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 45))
        p.drawEllipse(QRectF(286, 508, 268, 34))
        if self.heat:
            p.setBrush(QColor(248, 198, 92, 70))
            p.drawEllipse(QRectF(276, 500, 288, 46))

        # side handles
        p.setBrush(QColor('#37474F'))
        p.drawRoundedRect(QRectF(244, 394, 44, 30), 10, 10)
        p.drawRoundedRect(QRectF(552, 394, 44, 30), 10, 10)

        # body
        body = QPainterPath()
        body.moveTo(280, 348)
        body.lineTo(280, 468)
        body.quadTo(280, 528, 420, 528)
        body.quadTo(560, 528, 560, 468)
        body.lineTo(560, 348)
        body.closeSubpath()
        p.setBrush(vgrad(340, 528, '#7FBCD1', '#3D758B'))
        p.setPen(QPen(QColor('#35677B'), 2))
        p.drawPath(body)

        # body highlight
        p.setPen(QPen(QColor(255, 255, 255, 70), 5, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawLine(QPointF(300, 370), QPointF(300, 486))

        # rim + water
        p.setPen(QPen(QColor('#5A9DB5'), 2))
        p.setBrush(vgrad(300, 378, '#9FD2E2', '#6DAEC6'))
        p.drawEllipse(POT_RIM)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(vgrad(314, 366, '#C4ECF6', '#8FCEE4'))
        p.drawEllipse(WATER)

        # ripple rings
        p.setPen(QPen(QColor(255, 255, 255, 95), 1.5))
        p.setBrush(Qt.BrushStyle.NoBrush)
        phase = (self.elapsed * 0.5) % 1.0
        p.drawEllipse(QRectF(WATER.center().x() - 80 * phase,
                             WATER.center().y() - 14 * phase,
                             160 * phase, 28 * phase))

        # vegetables bob in the water
        for i in range(self.ingredients):
            veg = VEG[i]
            bob = math.sin(self.elapsed * 2.6 + i * 1.4) * 3
            c = veg['pos'] + QPointF(0, bob)
            p.setPen(QPen(QColor(veg['edge']), 1.4))
            p.setBrush(QColor(veg['color']))
            p.drawEllipse(QPointF(c), veg['r'][0], veg['r'][1])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 90))
            p.drawEllipse(QPointF(c.x() - 5, c.y() - 4), 5, 3)

        # bubbles clipped to the water surface
        p.save()
        clip = QPainterPath()
        clip.addEllipse(WATER)
        p.setClipPath(clip)
        for b in self.bubbles:
            p.setPen(QPen(QColor(255, 255, 255, 150), 1))
            p.setBrush(QColor(255, 255, 255, 60))
            p.drawEllipse(QPointF(b['x'], b['y']), b['r'], b['r'])
        p.restore()

        # rim highlight on top
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 150), 3))
        p.drawArc(POT_RIM.adjusted(6, 5, -6, -5), 30 * 16, 120 * 16)

    def paint_steam(self, p):
        if not self.heat:
            return
        p.setBrush(Qt.BrushStyle.NoBrush)
        for i, x in enumerate((360, 420, 480)):
            wobble = math.sin(self.elapsed * 1.7 + i) * 7
            path = QPainterPath()
            path.moveTo(x, 300)
            path.cubicTo(x - 24 + wobble, 266, x + 24 + wobble, 232, x + wobble, 194)
            alpha = 130 if self.heat == 2 else 80
            p.setPen(QPen(QColor(255, 255, 255, alpha), 4,
                          Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawPath(path)

    def paint_splashes(self, p):
        p.setPen(Qt.PenStyle.NoPen)
        for s in self.splashes:
            alpha = int(230 * max(0.0, s['life'] / s['max']))
            p.setBrush(QColor(196, 236, 246, alpha))
            p.drawEllipse(QPointF(s['x'], s['y']), 4, 4)

    def paint_cook_card(self, p):
        card = QRectF(52, 136, 310, 108)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawRoundedRect(card.adjusted(2, 4, 2, 6), 18, 18)
        p.setBrush(QColor(255, 255, 255, 238))
        p.drawRoundedRect(card, 18, 18)

        p.setPen(QColor(P['muted']))
        p.setFont(font(9, True))
        p.drawText(QRectF(72, 148, 150, 18),
                   Qt.AlignmentFlag.AlignLeft, 'COOK METER')
        p.setPen(QColor(P['ink']))
        p.setFont(font(14, True))
        p.drawText(QRectF(250, 144, 90, 24), Qt.AlignmentFlag.AlignRight,
                   f'{int(self.cook * 100)}%')

        bar = QRectF(72, 172, 270, 16)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#E8DED1'))
        p.drawRoundedRect(bar, 8, 8)
        if self.cook > 0:
            p.setBrush(vgrad(bar.top(), bar.bottom(), '#A9D6E6', '#4C8CA4'))
            p.drawRoundedRect(QRectF(bar.left(), bar.top(),
                                     max(16, bar.width() * self.cook), bar.height()), 8, 8)

        p.setFont(font(8, True))
        p.setPen(QColor(P['muted']))
        p.drawText(QRectF(72, 196, 100, 18), Qt.AlignmentFlag.AlignLeft, 'VEGETABLES')
        for i in range(NEEDED_VEG):
            c = QPointF(200 + i * 24, 205)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(VEG[i]['color']) if i < self.ingredients
                       else QColor(255, 255, 255, 0))
            p.setPen(QPen(QColor('#C9BCA9'), 1.5))
            p.drawEllipse(c, 8, 8)
        p.setPen(QColor(P['muted']))
        p.setFont(font(8))
        p.drawText(QRectF(270, 196, 74, 18), Qt.AlignmentFlag.AlignRight,
                   f'{self.ingredients}/{NEEDED_VEG}')

    def paint_controls(self, p):
        card = QRectF(720, 136, 240, 370)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawRoundedRect(card.adjusted(2, 4, 2, 6), 20, 20)
        p.setBrush(QColor(255, 255, 255, 238))
        p.drawRoundedRect(card, 20, 20)

        p.setPen(QColor(P['muted']))
        p.setFont(font(9, True))
        p.drawText(QRectF(744, 154, 120, 18),
                   Qt.AlignmentFlag.AlignLeft, 'HEAT')

        labels = {'off': 'Off', 'med': 'Medium', 'high': 'High'}
        for name in ('off', 'med', 'high'):
            level = {'off': 0, 'med': 1, 'high': 2}[name]
            selected = self.heat == level
            color = self.cfg['accent'] if selected else '#F3E5D2'
            self.paint_button(p, self.scene_buttons()[name], labels[name], color,
                              hovered=self.is_hover(name), enabled=not self.done)

        add_enabled = self.is_boiling and self.ingredients < NEEDED_VEG and not self.done
        self.paint_button(p, self.scene_buttons()['add'], 'Add vegetable',
                          P['yellow'], hovered=self.is_hover('add'),
                          enabled=add_enabled, icon='potato',
                          sub=f'{self.ingredients} / {NEEDED_VEG} in the pot')

        p.setPen(QColor(P['muted']))
        p.setFont(font(8))
        p.drawText(QRectF(736, 484, 208, 18), Qt.AlignmentFlag.AlignCenter,
                   self.water_status)
