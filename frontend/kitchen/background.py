"""Painted backgrounds for the kitchen hub and the station screens.

Everything is drawn with QPainter; the simulation ships without image assets.
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QRadialGradient

from .theme import P, SCENE_H, SCENE_W, vgrad


def _tiles(p, x0, y0, x1, y1, tile_w=60, tile_h=30):
    p.setPen(QPen(QColor(P['line']), 1.5))
    p.setBrush(QColor('#FFFAF2'))
    row = 0
    y = y0
    while y < y1:
        off = 0 if row % 2 == 0 else tile_w // 2
        x = x0 - tile_w + off
        while x < x1:
            p.drawRoundedRect(QRectF(x + 2, y + 2, tile_w - 4, tile_h - 4), 4, 4)
            x += tile_w
        y += tile_h
        row += 1


def paint_kitchen(p):
    """The 2D kitchen hub behind the three station items."""
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.fillRect(QRectF(0, 0, SCENE_W, SCENE_H), QColor('#F3DDBA'))

    # --- backsplash -------------------------------------------------------
    _tiles(p, 0, 180, SCENE_W, 300)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#D8B98C'))
    p.drawRect(0, 174, SCENE_W, 6)

    # --- shelf with jars --------------------------------------------------
    jars = [(58, 34, 40, P['coral']), (100, 30, 52, P['yellow']),
            (140, 40, 34, P['mint']), (190, 32, 46, P['blue']),
            (236, 38, 38, P['coral'])]
    for x, w, h, col in jars:
        p.setPen(QPen(QColor(col).darker(120), 1.5))
        p.setBrush(QColor(col).lighter(130))
        p.drawRoundedRect(QRectF(x, 118 - h, w, h), 8, 8)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#5B4636'))
        p.drawRoundedRect(QRectF(x + 4, 118 - h - 6, w - 8, 8), 3, 3)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#B98650'))
    p.drawRoundedRect(QRectF(40, 118, 270, 11), 3, 3)
    p.setBrush(QColor('#9C6E3F'))
    for x in (70, 270):
        p.drawPolygon(QPolygonF([QPointF(x, 129), QPointF(x + 16, 129), QPointF(x, 150)]))

    # --- window -----------------------------------------------------------
    frame = QRectF(400, 30, 200, 132)
    glass = QRectF(410, 40, 180, 112)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#C98F57'))
    p.drawRoundedRect(frame, 6, 6)
    p.setBrush(vgrad(40, 152, '#BFE3F2', '#F2FAFD'))
    p.drawRect(glass)
    p.save()
    p.setClipRect(glass)
    p.setBrush(QColor(P['yellow']))
    p.drawEllipse(QPointF(550, 66), 16, 16)
    p.setBrush(QColor(255, 255, 255, 230))
    p.drawEllipse(QRectF(430, 60, 46, 18))
    p.drawEllipse(QRectF(446, 52, 34, 20))
    p.setBrush(QColor(P['mint']))
    p.drawEllipse(QRectF(400, 128, 130, 70))
    p.setBrush(QColor('#7DBFA6'))
    p.drawEllipse(QRectF(490, 122, 150, 80))
    p.restore()
    p.setBrush(QColor('#C98F57'))
    p.drawRect(QRectF(497, 40, 6, 112))
    p.drawRect(QRectF(410, 93, 180, 6))
    p.setBrush(QColor('#B98650'))
    p.drawRoundedRect(QRectF(388, 160, 224, 11), 3, 3)  # sill

    # --- hanging rail -----------------------------------------------------
    p.setPen(QPen(QColor('#8A9AA2'), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawLine(700, 70, 960, 70)
    line = QPen(QColor('#8A9AA2'), 3)
    p.setPen(line)
    p.drawLine(740, 70, 740, 128)
    p.setBrush(QColor('#B7C3C9'))
    p.drawEllipse(QPointF(740, 140), 17, 13)
    p.drawLine(805, 70, 805, 132)
    p.setBrush(QColor(P['coral']))
    p.setPen(QPen(QColor('#B9473A'), 2))
    p.drawRoundedRect(QRectF(794, 130, 22, 34), 5, 5)
    p.setPen(line)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(870, 70, 870, 108)
    for rx in (6, 12):
        p.drawEllipse(QPointF(870, 132), rx, 24)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(P['yellow']))
    p.drawRoundedRect(QRectF(920, 72, 30, 70), 4, 4)
    p.setBrush(QColor(255, 255, 255, 120))
    for y in (92, 112):
        p.drawRect(QRectF(920, y, 30, 8))

    # --- counter ----------------------------------------------------------
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(vgrad(300, 412, P['wood_light'], P['wood']))
    p.drawRect(0, 300, SCENE_W, 112)
    p.setPen(QPen(QColor(150, 100, 50, 45), 1.5))
    for i in range(8):
        y = 316 + i * 13
        p.drawLine(0, y, SCENE_W, y)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0, 28))
    p.drawRect(0, 300, SCENE_W, 8)
    p.setBrush(QColor(P['wood_dark']))
    p.drawRect(0, 412, SCENE_W, 14)

    # --- plant ------------------------------------------------------------
    p.setBrush(QColor('#4FA37F'))
    for ang in (-45, -18, 10, 38):
        p.save()
        p.translate(938, 304)
        p.rotate(ang)
        p.drawEllipse(QPointF(0, -22), 9, 24)
        p.restore()
    p.setBrush(QColor('#C9694B'))
    p.drawPolygon(QPolygonF([QPointF(912, 302), QPointF(964, 302),
                             QPointF(956, 348), QPointF(920, 348)]))
    p.setBrush(QColor('#B35A3F'))
    p.drawRoundedRect(QRectF(908, 298, 60, 10), 3, 3)

    # --- cabinets and floor ----------------------------------------------
    p.setBrush(QColor('#7FB5CA'))
    p.drawRect(0, 426, SCENE_W, 180)
    for i in range(4):
        x = i * 250
        p.setPen(QPen(QColor('#5F9BB2'), 3))
        p.setBrush(QColor('#8FC7DB'))
        p.drawRoundedRect(QRectF(x + 12, 440, 226, 150), 8, 8)
        p.setPen(QPen(QColor('#A9D6E6'), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(QRectF(x + 30, 458, 190, 114), 6, 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(P['ink']))
        p.drawRoundedRect(QRectF(x + 95, 447, 60, 8), 4, 4)
    p.setBrush(QColor('#4A5B63'))
    p.drawRect(0, 606, SCENE_W, 14)
    p.setBrush(QColor('#C9A27A'))
    p.drawRect(0, 620, SCENE_W, 20)

    # --- gentle vignette so the foreground items pop ----------------------
    vignette = QRadialGradient(QPointF(SCENE_W / 2, 380), 760)
    vignette.setColorAt(0.55, QColor(0, 0, 0, 0))
    vignette.setColorAt(1.0, QColor(40, 22, 8, 40))
    p.setBrush(vignette)
    p.drawRect(QRectF(0, 0, SCENE_W, SCENE_H))


def paint_station_room(p, accent, stove=False, *, cooktop=None):
    """Reusable close-up kitchen backdrop for a station screen."""
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.fillRect(QRectF(0, 0, SCENE_W, SCENE_H), QColor('#F7E7CC'))

    # Soft accent light behind the work area.
    glow = QRadialGradient(QPointF(420, 330), 520)
    glow.setColorAt(0, QColor(accent).lighter(170))
    glow.setColorAt(0.55, QColor(255, 248, 235, 0))
    glow.setColorAt(1, QColor(255, 248, 235, 0))
    p.fillRect(QRectF(0, 0, SCENE_W, 470), glow)

    # Tile backsplash with a shelf on the left.
    _tiles(p, 0, 120, SCENE_W, 430, 72, 36)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor('#D8B98C'))
    p.drawRect(0, 112, SCENE_W, 10)
    p.setBrush(vgrad(0, 112, '#F3DDBA', '#E7C79E'))
    p.drawRect(0, 0, SCENE_W, 112)

    p.setBrush(QColor('#B98650'))
    p.drawRoundedRect(QRectF(48, 92, 250, 10), 3, 3)
    for x, w, h, col in ((66, 34, 42, P['mint']), (106, 40, 30, P['coral']),
                         (154, 34, 52, P['yellow']), (196, 44, 36, P['blue']),
                         (248, 34, 46, P['coral'])):
        p.setPen(QPen(QColor(col).darker(120), 1.5))
        p.setBrush(QColor(col).lighter(125))
        p.drawRoundedRect(QRectF(x, 90 - h, w, h), 6, 6)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor('#5B4636'))
        p.drawRect(QRectF(x + 4, 84 - h, w - 8, 6))

    # A little window for depth on the right.
    frame = QRectF(760, 26, 190, 120)
    glass = frame.adjusted(10, 10, -10, -10)
    frame_color = QColor('#C98F57')
    p.setBrush(frame_color)
    p.drawRoundedRect(frame, 6, 6)
    p.setBrush(vgrad(glass.top(), glass.bottom(), '#BFE3F2', '#F6FCFE'))
    p.drawRect(glass)
    p.save()
    p.setClipRect(glass, Qt.ClipOperation.IntersectClip)
    p.setBrush(QColor(P['yellow']))
    p.drawEllipse(QPointF(905, 62), 14, 14)
    p.setBrush(QColor(255, 255, 255, 225))
    p.drawEllipse(QRectF(790, 58, 46, 16))
    p.setBrush(QColor('#7DBFA6'))
    p.drawEllipse(QRectF(glass.left() + 69, glass.bottom() - 29, 122, 58))
    p.setBrush(QColor(P['mint']))
    p.drawEllipse(QRectF(glass.left() - 16, glass.bottom() - 23, 128, 52))
    p.restore()
    p.setBrush(frame_color)
    p.drawRect(QRectF(glass.center().x() - 3, glass.top(), 6, glass.height()))
    p.drawRect(QRectF(glass.left(), glass.center().y() - 3, glass.width(), 6))

    # Counter top fills the bottom third.
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(vgrad(430, 570, '#EDC99A', P['wood']))
    p.drawRect(0, 430, SCENE_W, 140)
    p.setPen(QPen(QColor(150, 100, 50, 42), 1.5))
    for i in range(9):
        y = 448 + i * 13
        p.drawLine(0, y, SCENE_W, y)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0, 30))
    p.drawRect(0, 430, SCENE_W, 8)
    p.setBrush(QColor(P['wood_dark']))
    p.drawRect(0, 566, SCENE_W, 16)
    p.setBrush(QColor('#6FA9BE'))
    p.drawRect(0, 582, SCENE_W, 58)

    # Counter join lines.
    p.setPen(QPen(QColor(120, 78, 40, 60), 2))
    p.drawLine(330, 430, 330, 566)
    p.drawLine(680, 430, 680, 566)

    if stove:
        # Built-in cooktop under the pot / pan.
        p.setPen(Qt.PenStyle.NoPen)
        deck = cooktop if cooktop is not None else QRectF(150, 452, 590, 112)
        p.setBrush(vgrad(deck.top(), deck.bottom(), '#35434A', '#1F2A2F'))
        p.drawRoundedRect(deck, 18, 18)
        p.setBrush(QColor(255, 255, 255, 18))
        highlight = QRectF(deck.left() + 14, deck.top() + 10, deck.width() - 28, 12)
        p.drawRoundedRect(highlight, 6, 6)
