"""Cutting station: drag the knife across a carrot to make even slices."""

import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from ..theme import P, font, vgrad
from .base import StationScene

NEEDED_SLICES = 5
CARROT = QRectF(328, 450, 318, 58)
BOARD = QRectF(196, 392, 604, 222)


class CuttingScene(StationScene):
    def __init__(self, key='cutting'):
        super().__init__(key)
        self.hide_cursor = True
        self._knife = QPointF(780, 350)
        self._knife_down = 0.0
        self._pressed = False
        self._last_chop_x = None
        self.slices = 0
        self.particles = []
        self._slice_positions = []

    # -- state ------------------------------------------------------------
    def scene_reset(self):
        self.slices = 0
        self.particles.clear()
        self._slice_positions.clear()
        self._knife = QPointF(780, 350)
        self._last_chop_x = None
        self.progress.emit(f'0 / {NEEDED_SLICES} slices')

    def progress_text(self):
        return f'{self.slices} / {NEEDED_SLICES} slices'

    # -- interaction ------------------------------------------------------
    def _over_carrot(self, pos):
        return CARROT.adjusted(-26, -34, 26, 34).contains(pos)

    def chop(self):
        if self.done or self.slices >= NEEDED_SLICES:
            return
        self.slices += 1
        self._knife_down = 0.16
        cut_x = CARROT.right() - CARROT.width() * (self.slices - 1) / NEEDED_SLICES
        for _ in range(7):
            self.particles.append({
                'x': cut_x + random.uniform(-10, 10),
                'y': CARROT.center().y() + random.uniform(-16, 16),
                'vx': random.uniform(25, 95),
                'vy': random.uniform(-95, -25),
                'life': 0.55,
                'max': 0.55,
                'r': random.uniform(2.5, 5.0),
                'color': random.choice(('#F28C45', '#FFB066', '#E07432')),
            })
        self._slice_positions.append((cut_x, CARROT.center().y()))
        self.progress.emit(self.progress_text())
        if self.slices >= NEEDED_SLICES:
            self.toast('Perfect dice! Every piece is even.', P['coral_dark'], 3.0)
            self.set_complete()
        else:
            self.toast(random.choice(('Nice cut!', 'Clean slice!', 'Even piece!')),
                       P['coral_dark'], 1.1)

    def on_press(self, pos, event):
        if self.done:
            return
        self._knife = QPointF(pos)
        self._pressed = True
        self._last_chop_x = pos.x()
        if self._over_carrot(pos):
            self.chop()

    def on_move(self, pos, event):
        self._knife = QPointF(pos)
        if self.done or not self._pressed:
            return
        if (self._over_carrot(pos)
                and self._last_chop_x is not None
                and abs(pos.x() - self._last_chop_x) > 40):
            self._last_chop_x = pos.x()
            self.chop()

    def on_release(self, pos, event):
        self._pressed = False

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
        self.paint_carrot(p)
        self.paint_slices(p)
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
            x = CARROT.left() + i * CARROT.width() / NEEDED_SLICES
            p.drawLine(x, BOARD.top() + 12, x, BOARD.top() + 22)

    def paint_carrot(self, p):
        if self.slices >= NEEDED_SLICES:
            return
        width = CARROT.width() * (1 - self.slices / NEEDED_SLICES)
        body = QRectF(CARROT.left(), CARROT.top(), width, CARROT.height())
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 30))
        p.drawEllipse(QRectF(body.left() + 6, body.bottom() - 6, body.width(), 18))

        p.setBrush(vgrad(body.top(), body.bottom(), '#FFA45B', '#E07432'))
        p.drawRoundedRect(body, 26, 26)
        p.setBrush(QColor(255, 255, 255, 55))
        p.drawRoundedRect(QRectF(body.left() + 14, body.top() + 8,
                                max(0, body.width() - 34), 12), 6, 6)
        # next cut guide
        p.setPen(QPen(QColor(255, 255, 255, 150), 2, Qt.PenStyle.DashLine))
        p.drawLine(QPointF(body.right() - 1, body.top() - 6),
                   QPointF(body.right() - 1, body.bottom() + 6))
        p.setPen(Qt.PenStyle.NoPen)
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
        for i, (x, y) in enumerate(self._slice_positions):
            cx = BOARD.right() - 120 + (i % 2) * 34
            cy = BOARD.top() + 52 + (i // 2) * 42
            p.setPen(QPen(QColor('#C9692A'), 1.5))
            p.setBrush(QColor('#F4963F'))
            p.drawEllipse(QPointF(cx, cy), 19, 15)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor('#FFC27A'))
            p.drawEllipse(QPointF(cx, cy), 12, 9)
            p.setBrush(QColor('#E07432'))
            p.drawEllipse(QPointF(cx, cy), 5, 4)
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
            f'CARROT  ·  {self.slices} / {NEEDED_SLICES} SLICES',
            P['coral'] if not self.done else '#59A97E', 300)
        if self.slices == 0:
            p.setPen(QColor(P['ink']))
            p.setFont(font(11, True))
            p.drawText(QRectF(300, 260, 400, 30),
                       Qt.AlignmentFlag.AlignCenter,
                       'Drag the knife across the carrot')
