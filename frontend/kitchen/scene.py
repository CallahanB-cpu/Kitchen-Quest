"""The kitchen hub: background scene and hoverable station items."""

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QGraphicsObject, QGraphicsScene, QGraphicsView)

from .background import paint_kitchen
from .ingredients import PANTRY, RECIPE_CHOICES, STATION_ORDER, draw_ingredient
from .theme import P, SCENE_H, SCENE_W, draw_check, font, vgrad

STATION_LABELS = {'cutting': 'Cutting board', 'boiling': 'Pot', 'sizzling': 'Pan',
                  'mixing': 'Mixing bowl', 'plating': 'Serving plate'}


class StationItem(QGraphicsObject):
    """A piece of kitchen equipment that acts as a station button.

    The item is not draggable: hovering paints a white highlight, clicking
    opens that station's dedicated screen.
    """

    clicked = Signal(str)

    W, H = 250, 160

    def __init__(self, key, pos, *, scale=1.0, show_ingredient=True, number=1):
        super().__init__()
        self.key = key
        self.ingredient_key = RECIPE_CHOICES.get(key) if show_ingredient else None
        self.base_scale = scale
        self.number = number
        self.setScale(scale)
        self.done = False
        self._hover = False
        self._pressed = False
        self._press = QPointF()
        self.setPos(pos)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setTransformOriginPoint(self.W / 2, self.H / 2)
        self.setZValue(2)
        self._sync_tooltip()

    @property
    def station_label(self):
        label = STATION_LABELS[self.key]
        if self.ingredient_key:
            label += f" \u00b7 {PANTRY[self.ingredient_key]['name']}"
        return label

    def _sync_tooltip(self):
        self.setToolTip(self.station_label)

    def set_ingredient(self, key):
        if key == self.ingredient_key:
            return
        self.ingredient_key = key
        self._sync_tooltip()
        self.update()

    # -- geometry ---------------------------------------------------------
    def boundingRect(self):
        return QRectF(-18, -18, self.W + 36, self.H + 42)

    def shape(self):
        path = QPainterPath()
        path.addRoundedRect(QRectF(0, 24, 244, 132), 16, 16)
        return path

    # -- events -----------------------------------------------------------
    def hoverEnterEvent(self, e):
        self._hover = True
        self.setScale(self.base_scale * 1.035)
        self.update()
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        self._hover = False
        self.setScale(self.base_scale)
        self.update()
        super().hoverLeaveEvent(e)

    def mousePressEvent(self, e):
        self._pressed = True
        self._press = e.scenePos()
        e.accept()
        self.update()

    def mouseReleaseEvent(self, e):
        was_pressed = self._pressed
        self._pressed = False
        e.accept()
        self.update()
        if was_pressed and (e.scenePos() - self._press).manhattanLength() < 10:
            self.clicked.emit(self.key)

    def set_done(self, done):
        if self.done != done:
            self.done = done
            self.update()

    # -- painting ---------------------------------------------------------
    def paint(self, p, option, widget=None):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # shadow resting on the counter
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 42))
        p.drawEllipse(QRectF(16, 132, 212, 22))

        if self._hover:
            # white halo + border = the "highlighted in white" interaction cue
            p.setPen(QPen(QColor(255, 255, 255, 80), 10))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(QRectF(0, 24, 244, 128), 20, 20)
            p.setPen(QPen(QColor(255, 255, 255, 235), 3))
            p.setBrush(QColor(255, 255, 255, 42))
            p.drawRoundedRect(QRectF(0, 24, 244, 128), 20, 20)

        self.paint_equipment(p)

        # step badge
        badge = QRectF(6, 6, 26, 26)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(P['coral'] if not self.done else '#59A97E'))
        p.drawEllipse(badge)
        if self.done:
            draw_check(p, badge.adjusted(6, 6, -6, -6), QColor('white'), 2.4)
        else:
            p.setPen(QColor('white'))
            p.setFont(font(11, True))
            p.drawText(badge, Qt.AlignmentFlag.AlignCenter,
                       str(self.number))

        # label pill (white when hovered)
        label = QRectF(20, 134, 210, 26)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 238) if self._hover
                   else QColor(38, 50, 56, 205))
        p.drawRoundedRect(label, 13, 13)
        p.setPen(QColor(P['ink']) if self._hover else QColor('white'))
        p.setFont(font(9, True))
        text = self.station_label
        if self.done:
            text += '  ·  done'
        p.drawText(label, Qt.AlignmentFlag.AlignCenter, text)

    def paint_equipment(self, painter, *, at_station=False, heated=False):
        getattr(self, f'_paint_{self.key}')(painter, at_station, heated)

    # ---- individual pieces of equipment --------------------------------
    def _paint_cutting(self, p, at_station, heated):
        # cutting board
        p.setPen(QPen(QColor('#A9713C'), 2))
        p.setBrush(vgrad(58, 124, '#F0CD9B', '#C99454'))
        p.drawRoundedRect(QRectF(12, 58, 200, 66), 12, 12)
        p.setPen(QPen(QColor(120, 78, 40, 80), 1.4))
        for y in (72, 88, 104):
            p.drawLine(26, y, 198, y)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#8B5A2E'))
        p.drawEllipse(QPointF(198, 91), 7, 7)
        p.setBrush(QColor('#F0CD9B'))
        p.drawEllipse(QPointF(198, 91), 4.5, 4.5)

        # the chosen pantry ingredient on the board
        if self.ingredient_key:
            draw_ingredient(p, QPointF(118, 91), self.ingredient_key, size=1.45)

        # knife resting on the board
        p.save()
        p.translate(150, 40)
        p.rotate(-16)
        blade = QPainterPath()
        blade.moveTo(0, 16)
        blade.lineTo(58, 16)
        blade.quadTo(72, 24, 78, 42)
        blade.quadTo(36, 40, 0, 32)
        blade.closeSubpath()
        p.setPen(QPen(QColor('#7F8F96'), 1.4))
        p.setBrush(vgrad(16, 42, '#F7FAFB', '#AEBBC2'))
        p.drawPath(blade)
        p.setBrush(QColor('#9AA7AD'))
        p.drawRect(QRectF(76, 16, 6, 22))
        p.setPen(QPen(QColor('#B9473A'), 2))
        p.setBrush(vgrad(14, 40, '#F58675', '#D95A47'))
        p.drawRoundedRect(QRectF(82, 10, 52, 28), 12, 12)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFE9D6'))
        for x in (96, 108, 120):
            p.drawEllipse(QPointF(x, 24), 2.4, 2.4)
        p.restore()

    def _paint_boiling(self, p, at_station, heated):
        # burner
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#2B373D'))
        p.drawEllipse(QPointF(122, 118), 72, 22)
        p.setBrush(QColor(240, 111, 91, 165))
        p.drawEllipse(QPointF(122, 116), 52, 13)
        p.setBrush(QColor(248, 198, 92, 200))
        p.drawEllipse(QPointF(122, 114), 34, 8)

        # steam
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 210), 3, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        for x in (94, 122, 150):
            s = QPainterPath()
            s.moveTo(x, 30)
            s.cubicTo(x - 9, 18, x + 9, 8, x, -6)
            p.drawPath(s)

        # side handles
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#37474F'))
        p.drawRoundedRect(QRectF(24, 74, 26, 18), 7, 7)
        p.drawRoundedRect(QRectF(194, 74, 26, 18), 7, 7)

        # pot body
        p.setBrush(vgrad(34, 118, '#6DAEC6', '#417C92'))
        p.drawRoundedRect(QRectF(44, 34, 156, 82), 26, 26)
        p.setPen(QPen(QColor('#5A9DB5'), 2))
        p.setBrush(vgrad(34, 118, '#C4E3EE', '#8EC3D6'))
        p.drawEllipse(QRectF(48, 42, 148, 34))

        # water + the chosen pantry ingredient
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#9AD3E6'))
        p.drawEllipse(QRectF(54, 48, 136, 26))
        for center, scale in ((QPointF(96, 58), 0.52),
                              (QPointF(132, 62), 0.62),
                              (QPointF(164, 57), 0.5)):
            if self.ingredient_key:
                draw_ingredient(p, center, self.ingredient_key, size=scale)

        # rim
        p.setPen(QPen(QColor('#D9EEF5'), 4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QRectF(44, 34, 156, 32))

    def _paint_sizzling(self, p, at_station, heated):
        # burner glow
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 40))
        p.drawEllipse(QRectF(30, 118, 190, 26))
        p.setBrush(QColor(240, 111, 91, 90))
        p.drawEllipse(QPointF(120, 118), 70, 14)

        # handle
        p.setBrush(QColor('#37474F'))
        p.drawRoundedRect(QRectF(168, 60, 74, 14), 7, 7)
        p.setBrush(vgrad(58, 74, '#FADB8A', '#E4B040'))
        p.drawRoundedRect(QRectF(208, 58, 42, 18), 9, 9)

        # pan
        p.setBrush(QColor('#2B373D'))
        p.drawEllipse(QPointF(112, 78), 74, 45)
        p.setBrush(vgrad(40, 116, '#5B6E77', '#3C4C54'))
        p.drawEllipse(QPointF(112, 78), 63, 36)

        for x, y, scale in ((88, 72, .47), (116, 84, .5), (146, 71, .43), (114, 64, .37)):
            if self.ingredient_key:
                draw_ingredient(p, QPointF(x, y), self.ingredient_key, size=scale)
        p.setBrush(QColor('#F8C65C'))
        p.drawEllipse(QPointF(100, 84), 9, 5)
        p.drawEllipse(QPointF(134, 92), 8, 4)

        # sizzle marks
        p.setPen(QPen(QColor(255, 255, 255, 190), 2.4, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap))
        for x, y, dx, dy in ((48, 56, -10, -12), (180, 90, 10, -8), (70, 100, -8, 8)):
            p.drawLine(QPointF(x, y), QPointF(x + dx, y + dy))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 55), 2))
        p.drawArc(QRectF(38, 32, 148, 92), 110 * 16, 80 * 16)

    def _paint_mixing(self, p, at_station, heated):
        paint_bowl(p, QRectF(36, 49, 158, 81))
        if self.ingredient_key:
            draw_ingredient(p, QPointF(202, 74), self.ingredient_key, size=.92)
        if not at_station:
            p.setPen(QPen(QColor('#E0A36D'), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(111, 73), QPointF(166, 35))

    def _paint_plating(self, p, at_station, heated):
        paint_bowl(p, QRectF(31, 55, 178, 71), plate=True)


def paint_bowl(p, rect, plate=False):
    rim = rect if plate else QRectF(rect.x(), rect.y(), rect.width(), rect.height() * .62)
    if not plate:
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(vgrad(rect.top(), rect.bottom(), '#64AEB3', '#326875'))
        p.drawRoundedRect(rect.adjusted(11, 0, -11, 0), rect.height() * .38, rect.height() * .38)
    p.setPen(QPen(QColor('#5F9099'), 2))
    p.setBrush(QColor('#FAF6ED' if plate else '#BCE0DE'))
    p.drawEllipse(rim)
    p.setPen(QPen(QColor('#8BB8BC'), 2))
    p.setBrush(QColor('#E3EBEB' if plate else '#74AAB0'))
    inset = rim.width() * .065
    p.drawEllipse(rim.adjusted(inset, inset * .6, -inset, -inset * .6))


class KitchenScene(QGraphicsScene):
    station_clicked = Signal(str)

    def __init__(self, keys=STATION_ORDER, *, show_ingredients=True):
        super().__init__(0, 0, SCENE_W, SCENE_H)
        self.station_items = {}
        stride = 960 / len(keys)
        scale = min(1.0, (stride - 12) / StationItem.W)
        for index, key in enumerate(keys):
            x = 20 + index * stride + (stride - StationItem.W * scale) / 2
            item = StationItem(key, QPointF(x, 270), scale=scale,
                               show_ingredient=show_ingredients, number=index + 1)
            item.clicked.connect(self.station_clicked)
            self.addItem(item)
            self.station_items[key] = item

    def drawBackground(self, p, rect):
        paint_kitchen(p)

    def drawForeground(self, p, rect):
        # A small hand-written cue above the equipment.
        p.setPen(QColor(P['ink']))
        p.setFont(font(15, True))
        p.drawText(QRectF(40, 208, 920, 34),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
                   'Choose a station: hover an item, then click to start')


class SceneView(QGraphicsView):
    """Graphics view that always fits the whole scene without distortion."""

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        # The view paints a banded backdrop in the letterbox margins so the
        # fixed-aspect scene reads as a framed stage rather than a floating box.
        self.setStyleSheet(
            'QGraphicsView{border:0;background:qlineargradient('
            'x1:0,y1:0,x2:0,y2:1,stop:0 #F3DDBA,stop:0.67 #F3DDBA,'
            'stop:0.67 #EDC99A,stop:0.88 #EDC99A,stop:0.88 #6FA9BE,'
            'stop:1 #6FA9BE)}')

    def fit(self):
        self.fitInView(self.scene().sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.fit()

    def showEvent(self, e):
        super().showEvent(e)
        self.fit()


class KitchenView(SceneView):
    """The hub view, with a backdrop that continues the kitchen bands."""

    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setStyleSheet(
            'QGraphicsView{border:0;background:qlineargradient('
            'x1:0,y1:0,x2:0,y2:1,stop:0 #F3DDBA,stop:0.469 #F3DDBA,'
            'stop:0.469 #EBC393,stop:0.644 #D6A16D,stop:0.644 #7FB5CA,'
            'stop:0.947 #7FB5CA,stop:0.947 #4A5B63,stop:0.969 #4A5B63,'
            'stop:0.969 #C9A27A,stop:1 #C9A27A)}')


def station_items(scene):
    """Convenience accessor used by tests and the window."""
    return scene.station_items if hasattr(scene, 'station_items') else {}
