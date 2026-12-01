"""Painted ingredient artwork for recipe ingredients."""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

INGREDIENT_ART = {
    'carrot': {
        'shape': 'root',
        'color': '#F28C45', 'edge': '#C9692A',
    },
    'cucumber': {
        'shape': 'cucumber',
        'color': '#77AD6E', 'edge': '#4C7A47',
    },
    'potato': {
        'shape': 'round',
        'color': '#E8C07A', 'edge': '#B98A45',
    },
    'celery': {
        'shape': 'stalk',
        'color': '#8DCEB4', 'edge': '#5C9E82',
    },
    'mushroom': {
        'shape': 'mushroom',
        'color': '#C9A079', 'edge': '#9C6E4C',
    },
    'onion': {
        'shape': 'onion',
        'color': '#E3CDAF', 'edge': '#A98E6C',
    },
    'soy sauce': {
        'shape': 'bottle',
        'color': '#795045', 'edge': '#483028',
    },
    'sesame oil': {
        'shape': 'bottle',
        'color': '#E1AA49', 'edge': '#8D6533',
    },
}

def draw_ingredient(painter, center, key, size=1.0):
    """Draw an ingredient centred on ``center`` in a compact 60x50 space."""
    data = INGREDIENT_ART[key]
    painter.save()
    painter.translate(center)
    painter.scale(size, size)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    color = QColor(data['color'])
    edge = QColor(data['edge'])
    shape = data['shape']
    p = painter
    p.setPen(QPen(edge, 1.6))

    if shape == 'bottle':
        p.setBrush(color)
        p.drawRoundedRect(QRectF(-13, -11, 26, 34), 6, 6)
        p.setBrush(edge)
        p.drawRoundedRect(QRectF(-7, -23, 14, 13), 3, 3)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#FFF1D4'))
        p.drawRoundedRect(QRectF(-10, 1, 20, 12), 3, 3)
        p.setBrush(color)
        p.drawEllipse(QPointF(0, 7), 3, 3)

    elif shape == 'root':
        # carrot body
        p.setBrush(color)
        p.drawRoundedRect(QRectF(-28, -10, 54, 20), 10, 10)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color.darker(112))
        for x in (-12, 2, 16):
            p.drawRect(QRectF(x, -7, 2.5, 14))
        p.setBrush(QColor(255, 255, 255, 52))
        p.drawRoundedRect(QRectF(-20, -7, 30, 5), 3, 3)
        # leafy top
        p.setPen(QPen(QColor('#4E8D55'), 1.2))
        for dy, angle_leaf in ((-8, -28), (0, 0), (8, 28)):
            p.save()
            p.translate(-29, 0)
            p.rotate(angle_leaf)
            leaf = QPainterPath()
            leaf.moveTo(0, 0)
            leaf.quadTo(-12, -6 + dy * 0.2, -20, -1 + dy * 0.3)
            leaf.quadTo(-12, 4, 0, 2)
            p.setBrush(QColor('#6FBF7C'))
            p.drawPath(leaf)
            p.restore()

    elif shape == 'cucumber':
        p.setBrush(color)
        p.drawRoundedRect(QRectF(-29, -10, 56, 20), 9, 9)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color.lighter(118))
        for x in (-18, -4, 10):
            p.drawRoundedRect(QRectF(x, -6, 5, 12), 2, 2)
        p.setBrush(color.darker(120))
        for x, y in ((-16, -3), (-2, 4), (12, -4), (22, 3)):
            p.drawEllipse(QPointF(x, y), 1.6, 1.6)
        p.setBrush(QColor('#4C7A47'))
        p.drawRoundedRect(QRectF(-34, -3, 7, 6), 2, 2)

    elif shape == 'round':
        p.setBrush(color)
        p.drawEllipse(QPointF(0, 0), 27, 19)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(color.darker(112))
        for x, y in ((-10, -4), (6, 3), (15, -5), (-2, 8)):
            p.drawEllipse(QPointF(x, y), 2, 1.6)
        p.setBrush(QColor(255, 255, 255, 50))
        p.drawEllipse(QRectF(-16, -12, 20, 8))

    elif shape == 'stalk':
        p.setPen(QPen(edge, 1.2))
        for dx in (-13, 0, 13):
            p.setBrush(color.lighter(106))
            p.drawRoundedRect(QRectF(dx - 5, -14, 10, 38), 5, 5)
            p.setBrush(color.darker(108))
            p.drawRect(QRectF(dx - 1, -10, 2, 30))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#5C9E82'))
        for dx, dy in ((-16, -18), (-4, -22), (8, -18), (18, -14)):
            p.drawEllipse(QPointF(dx, dy), 7, 9)

    elif shape == 'mushroom':
        p.setPen(QPen(QColor('#9C6E4C'), 1.3))
        p.setBrush(QColor('#E8D3B4'))
        p.drawRoundedRect(QRectF(-6, -2, 12, 20), 4, 4)
        p.setBrush(color)
        p.drawEllipse(QRectF(-23, -20, 46, 27))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 240, 220, 90))
        for x, y in ((-9, -12), (4, -15), (11, -8)):
            p.drawEllipse(QPointF(x, y), 2.5, 1.8)
        p.setBrush(color.darker(115))
        p.drawEllipse(QRectF(-19, -7, 38, 5))

    elif shape == 'onion':
        p.setBrush(color)
        p.drawEllipse(QPointF(0, 2), 22, 19)
        p.setPen(QPen(edge, 1.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawArc(QRectF(-17, -14, 34, 34), 40 * 16, 100 * 16)
        p.drawArc(QRectF(-11, -10, 22, 26), 40 * 16, 100 * 16)
        p.setPen(QPen(QColor('#5C9E82'), 1.7))
        p.drawLine(QPointF(0, -17), QPointF(-2, -26))
        p.drawLine(QPointF(2, -17), QPointF(7, -25))
        p.setPen(QPen(QColor('#A98E6C'), 1.4))
        p.drawLine(QPointF(-6, 20), QPointF(-8, 25))
        p.drawLine(QPointF(0, 21), QPointF(0, 26))
        p.drawLine(QPointF(6, 20), QPointF(8, 25))

    p.restore()
