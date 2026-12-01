"""Cutting station: align the knife tip with the guide to make even slices."""

import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from ..theme import P, font, vgrad
from .base import StationScene

NEEDED_SLICES = 5
CUT_TOLERANCE = 9
PRODUCE = QRectF(328, 450, 318, 58)
BOARD = QRectF(196, 392, 604, 222)


class CuttingScene(StationScene):
    def __init__(self, key='cutting'):
        super().__init__(key)
        self.hide_cursor = True
        self._knife = QPointF(780, 350)
        self._knife_down = 0.0
        self.slices = 0
        self.particles = []

    # -- state ------------------------------------------------------------
    def scene_reset(self):
        self.slices = 0
        self.particles.clear()
        self._knife_down = 0.0
        self._knife = QPointF(780, 350)
        self.progress.emit(f'0 / {NEEDED_SLICES} slices')

    def progress_text(self):
        return f'{self.slices} / {NEEDED_SLICES} slices'

    # -- interaction ------------------------------------------------------
    @property
    def cut_target(self):
        spacing = PRODUCE.width() / (NEEDED_SLICES + 1)
        return QPointF(PRODUCE.right() - spacing * (self.slices + 1),
                       PRODUCE.center().y())

    def is_aligned(self, pos):
        return (abs(pos.x() - self.cut_target.x()) <= CUT_TOLERANCE
                and PRODUCE.top() <= pos.y() <= PRODUCE.bottom())

    def chop(self, pos):
        if self.done:
            return
        if not self.is_aligned(pos):
            self.toast('Missed the guide. Keep fingertips clear of the blade.',
                       P['coral_dark'])
            return
        cut_x = self.cut_target.x()
        self.slices += 1
        self._knife_down = 0.16
        for _ in range(7):
            self.particles.append({
                'x': cut_x + random.uniform(-10, 10),
                'y': PRODUCE.center().y() + random.uniform(-16, 16),
                'vx': random.uniform(25, 95),
                'vy': random.uniform(-95, -25),
                'life': 0.55,
                'max': 0.55,
                'r': random.uniform(2.5, 5.0),
                'color': random.choice((self.ingredient['color'], self.ingredient['edge'])),
            })
        self.progress.emit(self.progress_text())
        if self.slices >= NEEDED_SLICES:
            self.toast('Five clean cuts!', P['coral_dark'], 3.0)
            self.set_complete()
        else:
            self.toast(random.choice(('Nice cut!', 'Clean slice!', 'Even piece!')),
                       P['coral_dark'], 1.1)

    def on_press(self, pos, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._knife = QPointF(pos)
            self.chop(pos)

    def on_move(self, pos, event):
        self._knife = QPointF(pos)
        self.update()

    # -- frame ------------------------------------------------------------
    def advance(self, dt):
        super().advance(dt)
        self._knife_down = max(0.0, self._knife_down - dt)
        for particle in self.particles:
            particle['life'] -= dt
            particle['x'] += particle['vx'] * dt
            particle['y'] += particle['vy'] * dt
            particle['vy'] += 220 * dt
        self.particles = [q for q in self.particles if q['life'] > 0]

    # -- painting ---------------------------------------------------------
    def paint_scene(self, p):
        self.paint_worktop(p)
        self.paint_board(p)
        self.paint_produce(p)
        self.paint_slices(p)
        if not self.done:
            self.paint_knife(p)
        self.paint_particles(p)
        self.paint_score(p)

    def paint_worktop(self, p):
        # chopping mat / folded towel under the board
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 32))
        p.drawRoundedRect(BOARD.adjusted(10, 16, 12, 14), 30, 30)
        p.setBrush(QColor('#E9D9BF'))
        p.drawRoundedRect(BOARD.adjusted(-16, 10, 16, 18), 26, 26)
        p.setBrush(QColor(255, 255, 255, 60))
        p.drawRoundedRect(BOARD.adjusted(-8, 15, 8, 24), 22, 22)

    def paint_board(self, p):
        p.setPen(QPen(QColor('#A9713C'), 3))
        p.setBrush(vgrad(BOARD.top(), BOARD.bottom(), '#F2D3A3', '#C99454'))
        p.drawRoundedRect(BOARD, 24, 24)
        p.setPen(QPen(QColor(120, 78, 40, 55), 1.5))
        for i in range(6):
            y = BOARD.top() + 30 + i * 30
            p.drawLine(BOARD.left() + 30, y, BOARD.right() - 30, y)
        # handle hole
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#8B5A2E'))
        p.drawEllipse(QPointF(BOARD.right() - 42, BOARD.center().y()), 18, 18)
        p.setBrush(QColor('#E8C99A'))
        p.drawEllipse(QPointF(BOARD.right() - 42, BOARD.center().y()), 12, 12)
        # ruler marks for a playful prep feel
        p.setPen(QPen(QColor(120, 78, 40, 110), 1.5))
        for i in range(6):
            x = PRODUCE.left() + i * PRODUCE.width() / NEEDED_SLICES
            p.drawLine(x, BOARD.top() + 12, x, BOARD.top() + 22)

    def paint_produce(self, p):
        if self.slices >= NEEDED_SLICES:
            return
        width = PRODUCE.width() * (1 - self.slices / (NEEDED_SLICES + 1))
        body = QRectF(PRODUCE.left(), PRODUCE.top(), width, PRODUCE.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawEllipse(QRectF(body.left() + 6, body.bottom() - 6, body.width(), 18))

        color = QColor(self.ingredient['color'])
        edge = self.ingredient['edge']
        p.setBrush(vgrad(body.top(), body.bottom(), color.lighter(116).name(), edge))
        p.drawRoundedRect(body, 26, 26)
        p.setBrush(QColor(255, 255, 255, 55))
        p.drawRoundedRect(QRectF(body.left() + 14, body.top() + 8,
                                max(0, body.width() - 34), 12), 6, 6)
        if self.ingredient_key == 'cucumber':
            p.setBrush(QColor(edge))
            for offset in range(12, int(body.width()) - 4, 13):
                y = body.center().y() + (offset % 3 - 1) * 12
                p.drawEllipse(QPointF(body.left() + offset, y), 2, 2)
        else:
            self.paint_carrot_leaves(p, body)

        x = self.cut_target.x()
        guide = QRectF(x - CUT_TOLERANCE, body.top(), 2 * CUT_TOLERANCE, body.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 232, 125, 200))
        p.drawRoundedRect(guide, 3, 3)
        line = QColor('#2E7D52' if self.is_aligned(self._knife) else '#594320')
        p.setPen(QPen(line, 2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(x, body.top() - 8), QPointF(x, body.bottom() + 8))

    def paint_carrot_leaves(self, p, body):
        # leaves on the uncut end
        for dy, ang in ((-8, -24), (0, 0), (8, 24)):
            p.save()
            p.translate(body.left() + 6, body.center().y())
            p.rotate(ang)
            leaf = QPainterPath()
            leaf.moveTo(0, 0)
            leaf.quadTo(-18, -10 + dy, -34, -2 + dy)
            leaf.quadTo(-18, 6 + dy, 0, 4)
            p.setBrush(QColor('#6FBF7C'))
            p.drawPath(leaf)
            p.restore()

    def paint_slices(self, p):
        # A tidy pile of rounds lifted off to the right side of the board.
        color = QColor(self.ingredient['color'])
        cucumber = self.ingredient_key == 'cucumber'
        flesh = QColor('#D7E8AE') if cucumber else QColor('#FFC27A')
        for i in range(self.slices):
            cx = BOARD.right() - 120 + (i % 2) * 34
            cy = BOARD.top() + 52 + (i // 2) * 42
            p.setPen(QPen(QColor(self.ingredient['edge']), 1.5))
            p.setBrush(color)
            p.drawEllipse(QPointF(cx, cy), 19, 15)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(flesh)
            p.drawEllipse(QPointF(cx, cy), 12, 9)
            p.setBrush(QColor('#F6F5D4') if cucumber else color.darker(110))
            for dx in (-5, 0, 5) if cucumber else (0,):
                p.drawEllipse(QPointF(cx + dx, cy), 2.5 if cucumber else 5, 4)
        if self.slices:
            p.setPen(QColor('#5B4636'))
            p.setFont(font(8, True))
            p.drawText(QRectF(BOARD.right() - 185, BOARD.bottom() - 46, 170, 22),
                       Qt.AlignmentFlag.AlignRight, f'{self.slices} slice(s) ready')

    def paint_knife(self, p):
        pos = self._knife + QPointF(0, 7 if self._knife_down > 0 else 0)
        # shadow
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 40))
        p.drawEllipse(QRectF(pos.x() - 86, pos.y() + 30, 74, 12))

        p.save()
        p.translate(pos)
        p.rotate(-32)
        blade = QPainterPath()
        blade.moveTo(0, 0)
        blade.cubicTo(-34, -10, -72, -16, -96, -10)
        blade.quadTo(-100, 6, -92, 14)
        blade.cubicTo(-64, 16, -30, 10, 0, 4)
        blade.closeSubpath()
        p.setPen(QPen(QColor('#7F8F96'), 1.6))
        p.setBrush(vgrad(-14, 16, '#FBFDFE', '#AEBBC2'))
        p.drawPath(blade)
        p.setPen(QPen(QColor(255, 255, 255, 200), 2))
        p.drawLine(-14, -1, -82, -7)
        p.setPen(QPen(QColor('#6D7B82'), 1.6))
        p.setBrush(QColor('#9AA7AD'))
        p.drawRect(QRectF(-104, -12, 8, 26))
        p.setPen(QPen(QColor('#B9473A'), 2))
        p.setBrush(vgrad(-12, 14, '#F58675', '#D95A47'))
        p.drawRoundedRect(QRectF(-152, -14, 48, 30), 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFE9D6'))
        for x in (-140, -128, -116):
            p.drawEllipse(QPointF(x, 1), 2.4, 2.4)
        p.restore()
        p.setPen(QPen(QColor('white'), 1.5))
        p.setBrush(QColor('#2E7D52' if not self.done and self.is_aligned(self._knife)
                          else P['ink']))
        p.drawEllipse(self._knife, 4, 4)

    def paint_particles(self, p):
        p.setPen(Qt.PenStyle.NoPen)
        for q in self.particles:
            alpha = int(255 * max(0.0, q['life'] / q['max']))
            p.setBrush(QColor(q['color']))
            p.setOpacity(alpha / 255)
            p.drawEllipse(QPointF(q['x'], q['y']), q['r'], q['r'])
        p.setOpacity(1.0)

    def paint_score(self, p):
        p.setFont(font(11, True))
        self.paint_pill(
            p, 40, 154,
            f"{self.ingredient['name'].upper()}  ·  {self.slices} / {NEEDED_SLICES} SLICES",
            P['coral'] if not self.done else '#59A97E', 300)
        if self.slices == 0:
            p.setPen(QColor(P['ink']))
            p.setFont(font(11, True))
            p.drawText(QRectF(300, 260, 400, 30),
                       Qt.AlignmentFlag.AlignCenter,
                       'Line up the knife tip with the guide and click')
