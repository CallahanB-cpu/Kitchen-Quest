"""Mix sauce by dragging the spoon around the bowl."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPen

from ..gestures import BowlMotion
from ..ingredients import draw_ingredient
from ..scene import paint_bowl
from ..theme import P
from .base import StationScene

BOWL = QRectF(310, 300, 380, 220)
RING = QRectF(370, 322, 260, 92)


class MixingScene(StationScene):
    def __init__(self, key='mixing'):
        super().__init__(key)
        self.scene_reset()

    def scene_reset(self):
        self.motion = BowlMotion(RING, turns=2)
        self.spoon = None
        self.progress.emit(self.progress_text())

    def progress_text(self):
        return f'Sauce mixed {self.motion.progress:.0%}'

    def on_press(self, pos, event):
        if (event.button() == Qt.MouseButton.LeftButton and
                not self.done and self.motion.follow(pos)):
            self.spoon = pos
            return True
        return False

    def on_move(self, pos, event):
        if self.spoon is None or self.done:
            return
        self.spoon = QPointF(pos)
        self.motion.follow(pos)
        self.progress.emit(self.progress_text())
        if self.motion.progress >= 1:
            self.spoon = None
            self.set_complete()

    def on_release(self, pos, event):
        self.spoon = None
        self.motion.angle = None

    def stop(self):
        super().stop()
        self.spoon = None
        self.motion.angle = None

    def paint_scene(self, p):
        paint_bowl(p, BOWL)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.ingredient['color']))
        p.drawEllipse(RING.adjusted(-19, -12, 19, 12))
        p.setPen(QPen(QColor('#FFF9F0'), 3, Qt.PenStyle.DashLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(RING)
        spoon = self.spoon or QPointF(RING.right(), RING.center().y())
        p.setPen(QPen(QColor('#E0A36D'), 12, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        p.drawLine(spoon, spoon + QPointF(53, -85))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#E0A36D'))
        p.drawEllipse(spoon, 13, 8)
        draw_ingredient(p, QPointF(740, 370), self.ingredient_key, size=1.4)
        self.paint_pill(p, 388, 205, self.progress_text(), P['blue_dark'], 224)
