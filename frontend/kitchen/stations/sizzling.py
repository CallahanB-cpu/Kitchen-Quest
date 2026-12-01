"""Sizzling station: time the flips while the pan is in the golden window."""

import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen, QPolygonF

from ..theme import P, draw_check, font, mix, vgrad
from .base import StationScene

NEEDED_FLIPS = 3
GOLDEN = (0.55, 0.80)
GAUGE = QRectF(232, 192, 440, 28)
PAN_CENTER = QPointF(368, 426)


class SizzlingScene(StationScene):
    stove = True

    def __init__(self, key='sizzling'):
        super().__init__(key)
        self.added = False
        self.flips = 0
        self.burnt = 0
        self.phase = 0.14
        self.direction = 1
        self.pause = 0.0
        self.flip_t = 0.0
        self.sizzles = []
        self.sparkles = []
        self._spawn = 0.0
        self.scene_reset()

    # -- state ------------------------------------------------------------
    def scene_reset(self):
        self.added = False
        self.flips = 0
        self.burnt = 0
        self.phase = 0.14
        self.direction = 1
        self.pause = 0.0
        self.flip_t = 0.0
        self.sizzles.clear()
        self.sparkles.clear()
        self._spawn = 0.0
        self.progress.emit(self.progress_text())

    def progress_text(self):
        return f'{self.flips} / {NEEDED_FLIPS} golden flips' + (
            f'  ·  {self.burnt} charred' if self.burnt else '')

    @property
    def in_golden(self):
        return GOLDEN[0] <= self.phase <= GOLDEN[1]

    # -- controls ---------------------------------------------------------
    def scene_buttons(self):
        return {
            'add': QRectF(742, 300, 196, 60),
            'flip': QRectF(742, 376, 196, 60),
        }

    def on_button(self, name):
        if name == 'add':
            self.add_mushrooms()
        elif name == 'flip':
            self.flip()
        else:
            super().on_button(name)

    def add_mushrooms(self):
        if self.done or self.added:
            return
        self.added = True
        self.phase = 0.14
        self.direction = 1
        self.toast('Watch for the golden zone. Keep the pan handle turned inward.', P['coral_dark'], 2.2)
        self.progress.emit(self.progress_text())

    def flip(self):
        if self.done or not self.added:
            self.toast('Add the mushrooms to the pan first.', P['coral_dark'], 1.6)
            return
        if self.pause > 0:
            return
        self.flip_t = 0.5
        self.pause = 0.55
        if self.in_golden:
            self.flips += 1
            self.toast('Perfect flip! Golden edges.', P['coral_dark'], 1.8)
            for _ in range(18):
                self.sparkles.append({
                    'x': PAN_CENTER.x() + random.uniform(-120, 120),
                    'y': PAN_CENTER.y() - 20,
                    'vx': random.uniform(-80, 80),
                    'vy': random.uniform(-170, -40),
                    'life': 0.8, 'max': 0.8,
                    'color': random.choice(('#F8C65C', '#FFE7A8', '#F06F5B')),
                })
            if self.flips >= NEEDED_FLIPS:
                self.toast('Golden edges achieved! Dinner is ready.', P['coral_dark'], 3.0)
                self.set_complete()
        else:
            self.burnt = min(4, self.burnt + 1)
            self.toast('Not golden yet — wait for the yellow zone.', P['coral_dark'], 1.8)
        self.phase = 0.10
        self.direction = 1
        if not self.done:
            self.progress.emit(self.progress_text())

    # -- simulation -------------------------------------------------------
    def advance(self, dt):
        super().advance(dt)
        self.flip_t = max(0.0, self.flip_t - dt)
        if self.pause > 0:
            self.pause = max(0.0, self.pause - dt)
        elif self.added and not self.done:
            self.phase += self.direction * 0.29 * dt
            if self.phase >= 1.0:
                self.phase = 1.0
                self.burnt = min(4, self.burnt + 1)
                self.toast('That side charred — flip sooner!', P['coral_dark'], 1.7)
                self.progress.emit(self.progress_text())
                self.direction = -1
                self.pause = 0.35
            elif self.phase <= 0.0:
                self.phase = 0.0
                self.direction = 1
                self.pause = 0.25

        if self.added and not self.done:
            self._spawn -= dt
            while self._spawn <= 0:
                self._spawn += 0.055
                self.sizzles.append({
                    'x': PAN_CENTER.x() + random.uniform(-150, 150),
                    'y': PAN_CENTER.y() + random.uniform(-50, 50),
                    'vx': random.uniform(-14, 14),
                    'vy': random.uniform(-58, -22),
                    'life': random.uniform(0.35, 0.7),
                    'max': 0.7,
                    'r': random.uniform(1.4, 3.0),
                })
        for s in self.sizzles:
            s['life'] -= dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
        self.sizzles = [s for s in self.sizzles if s['life'] > 0]
        for s in self.sparkles:
            s['life'] -= dt
            s['x'] += s['vx'] * dt
            s['y'] += s['vy'] * dt
            s['vy'] += 260 * dt
        self.sparkles = [s for s in self.sparkles if s['life'] > 0]

    # -- painting ---------------------------------------------------------
    def paint_scene(self, p):
        self.paint_pan(p)
        self.paint_gauge(p)
        self.paint_controls(p)
        self.paint_particles(p)

    def paint_pan(self, p):
        # burner glow
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 50))
        p.drawEllipse(QRectF(140, 486, 470, 46))
        p.setBrush(QColor(240, 111, 91, 80 if self.added else 40))
        p.drawEllipse(QRectF(170, 478, 400, 40))

        # handle
        p.setBrush(QColor('#37474F'))
        p.drawRoundedRect(QRectF(526, 398, 190, 22), 11, 11)
        p.setBrush(vgrad(396, 420, '#FADB8A', '#E4B040'))
        p.drawRoundedRect(QRectF(650, 394, 70, 30), 15, 15)
        p.setPen(QPen(QColor('#C79228'), 1.5))
        p.drawLine(QPointF(664, 400), QPointF(664, 418))
        p.drawLine(QPointF(706, 400), QPointF(706, 418))
        p.setPen(Qt.PenStyle.NoPen)

        # pan body
        p.setPen(QPen(QColor('#1D272C'), 2))
        p.setBrush(vgrad(336, 516, '#5B6E77', '#2B373D'))
        p.drawEllipse(QRectF(158, 334, 420, 190))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(vgrad(352, 506, '#6E838D', '#37474F'))
        p.drawEllipse(QRectF(176, 352, 384, 154))

        # oil sheen
        p.setBrush(QColor(248, 198, 92, 26))
        p.drawEllipse(QRectF(210, 378, 300, 96))

        if self.added:
            lift = math.sin((1 - self.flip_t / 0.5) * math.pi) * 74 if self.flip_t else 0
            p.save()
            p.translate(0, -lift)
            doneness = min(1.0, self.flips / NEEDED_FLIPS)
            char = min(1.0, self.burnt / 4)
            base = mix('#E6C6A4', '#C98A45', doneness)
            base = mix(base.name(), '#5A4636', char * 0.8)
            caps = (
                (286, 424, 38, -14), (350, 440, 42, 8), (420, 422, 40, -8),
                (468, 448, 34, 6), (332, 394, 33, 18), (404, 386, 32, -16),
            )
            for x, y, r, rot in caps:
                p.save()
                p.translate(x, y)
                p.rotate(rot)
                p.setPen(QPen(base.darker(135), 1.6))
                p.setBrush(base)
                p.drawEllipse(QPointF(0, 0), r, r * 0.60)
                p.setBrush(base.darker(120))
                p.drawRoundedRect(QRectF(-6, r * 0.20, 12, r * 0.62), 4, 4)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 48))
                p.drawEllipse(QPointF(-r * 0.3, -r * 0.18), r * 0.3, r * 0.14)
                p.restore()
            p.setBrush(QColor(248, 198, 92, 190))
            p.drawEllipse(QPointF(368, 430), 16, 9)
            p.restore()

        # rim highlight
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 70), 3))
        p.drawArc(QRectF(164, 340, 408, 178), 25 * 16, 130 * 16)

    def paint_gauge(self, p):
        card = QRectF(204, 142, 496, 116)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawRoundedRect(card.adjusted(2, 4, 2, 6), 18, 18)
        p.setBrush(QColor(255, 255, 255, 238))
        p.drawRoundedRect(card, 18, 18)

        p.setPen(QColor(P['muted']))
        p.setFont(font(9, True))
        p.drawText(QRectF(230, 152, 100, 18), Qt.AlignmentFlag.AlignLeft,
                   'DONENESS')
        p.setFont(font(8, True))
        p.drawText(QRectF(330, 152, 230, 18), Qt.AlignmentFlag.AlignCenter,
                   'FLIP IN THE GOLDEN WINDOW')
        p.setFont(font(9, True))
        p.drawText(QRectF(560, 152, 116, 18), Qt.AlignmentFlag.AlignRight,
                   '3 FLIPS')

        clip = QPainterPath()
        clip.addRoundedRect(GAUGE, 14, 14)
        p.save()
        p.setClipPath(clip)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#83BBD0'))
        p.drawRect(QRectF(GAUGE.left(), GAUGE.top(),
                          GAUGE.width() * 0.55, GAUGE.height()))
        p.setBrush(QColor(P['yellow']))
        p.drawRect(QRectF(GAUGE.left() + GAUGE.width() * 0.55, GAUGE.top(),
                          GAUGE.width() * 0.25, GAUGE.height()))
        p.setBrush(QColor(P['coral']))
        p.drawRect(QRectF(GAUGE.left() + GAUGE.width() * 0.80, GAUGE.top(),
                          GAUGE.width() * 0.20, GAUGE.height()))
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawRect(QRectF(GAUGE.left(), GAUGE.top(), GAUGE.width(), 7))
        p.restore()

        p.setFont(font(8, True))
        p.setPen(QColor(P['muted']))
        p.drawText(QRectF(GAUGE.left(), GAUGE.bottom() + 3, 170, 16),
                   Qt.AlignmentFlag.AlignLeft, 'RAW')
        p.drawText(QRectF(GAUGE.center().x() - 80, GAUGE.bottom() + 3, 160, 16),
                   Qt.AlignmentFlag.AlignCenter, 'GOLDEN')
        p.drawText(QRectF(GAUGE.right() - 100, GAUGE.bottom() + 3, 100, 16),
                   Qt.AlignmentFlag.AlignRight, 'TOO HOT')

        x = GAUGE.left() + GAUGE.width() * self.phase
        marker = QPolygonF([
            QPointF(x, GAUGE.top() - 8), QPointF(x - 8, GAUGE.top() - 20),
            QPointF(x + 8, GAUGE.top() - 20),
        ])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(P['ink']))
        p.drawPolygon(marker)
        p.setPen(QPen(QColor(255, 255, 255, 235), 2))
        p.drawLine(QPointF(x, GAUGE.top()), QPointF(x, GAUGE.bottom()))

    def paint_controls(self, p):
        card = QRectF(720, 136, 240, 370)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawRoundedRect(card.adjusted(2, 4, 2, 6), 20, 20)
        p.setBrush(QColor(255, 255, 255, 238))
        p.drawRoundedRect(card, 20, 20)

        p.setPen(QColor(P['muted']))
        p.setFont(font(9, True))
        p.drawText(QRectF(744, 154, 200, 18),
                   Qt.AlignmentFlag.AlignLeft, 'PAN CONTROLS')

        self.paint_button(p, self.scene_buttons()['add'], 'Add mushrooms',
                          P['yellow'], hovered=self.is_hover('add'),
                          enabled=not self.added and not self.done, icon='mushroom')
        self.paint_button(p, self.scene_buttons()['flip'], 'FLIP',
                          self.cfg['accent'], hovered=self.is_hover('flip'),
                          enabled=self.added and not self.done,
                          sub='time it in the yellow')

        # flip pips
        for i in range(NEEDED_FLIPS):
            c = QPointF(766 + i * 44, 466)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(P['yellow']) if i < self.flips else QColor('#E8DED1'))
            p.drawEllipse(c, 13, 13)
            if i < self.flips:
                draw_check(p, QRectF(c.x() - 9, c.y() - 9, 18, 18),
                           QColor('#7A5A16'), 2.2)
        p.setPen(QColor(P['muted']))
        p.setFont(font(8))
        p.drawText(QRectF(744, 484, 200, 18), Qt.AlignmentFlag.AlignCenter,
                   'golden flips make the dish')

    def paint_particles(self, p):
        p.setPen(Qt.PenStyle.NoPen)
        for s in self.sizzles:
            alpha = int(220 * max(0.0, s['life'] / s['max']))
            p.setBrush(QColor(255, 255, 255, alpha))
            p.drawEllipse(QPointF(s['x'], s['y']), s['r'], s['r'])
        for s in self.sparkles:
            alpha = int(235 * max(0.0, s['life'] / s['max']))
            p.setBrush(QColor(s['color']))
            p.setOpacity(alpha / 255)
            p.drawEllipse(QPointF(s['x'], s['y']), 3.2, 3.2)
        p.setOpacity(1.0)
