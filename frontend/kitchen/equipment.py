"""Shared equipment artwork and its interactive surfaces."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainterPath, QPen

from .theme import vgrad

BOARD_SURFACE = QRectF(12, 58, 200, 66)
POT_RIM = QRectF(44, 34, 156, 42)
POT_WATER = QRectF(54, 42, 136, 26)
PAN_SURFACE = QRectF(49, 42, 126, 72)
BOWL_BOUNDS = QRectF(36, 49, 158, 81)
PLATE_BOUNDS = QRectF(31, 55, 178, 71)


def bowl_surface(rect, plate=False):
    height = rect.height() if plate else rect.height() * .62
    return QRectF(rect.x(), rect.y(), rect.width(), height)


def paint_chef_knife(painter, tip, *, angle=-35, scale=1.0):
    """Paint from the cutting tip, with the sharpened edge facing down."""
    p = painter
    p.save()
    p.translate(tip)
    p.rotate(angle)
    p.scale(scale, scale)

    blade = QPainterPath()
    blade.moveTo(0, 0)
    blade.quadTo(12, -15, 33, -16)
    blade.lineTo(82, -16)
    blade.lineTo(82, 10)
    blade.quadTo(18, 11, 0, 0)
    blade.closeSubpath()
    p.setPen(QPen(QColor('#73848C'), 1.6))
    p.setBrush(vgrad(-16, 10, '#F8FCFC', '#AFBEC5'))
    p.drawPath(blade)
    p.setPen(QPen(QColor(255, 255, 255, 220), 2))
    p.drawLine(QPointF(25, 5), QPointF(80, 7))

    p.setPen(QPen(QColor('#627378'), 1.6))
    p.setBrush(QColor('#9AA8AD'))
    p.drawRoundedRect(QRectF(80, -17, 9, 28), 2, 2)
    p.setPen(QPen(QColor('#8E3B30'), 1.6))
    p.setBrush(vgrad(-14, 9, '#E57864', '#AC473D'))
    p.drawRoundedRect(QRectF(88, -15, 54, 23), 10, 10)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#FFE9D6'))
    for x in (101, 115, 129):
        p.drawEllipse(QPointF(x, -3), 2.2, 2.2)

    p.restore()
