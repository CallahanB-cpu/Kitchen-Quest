"""Shared palette, fonts and painting helpers for the 2D kitchen."""

from PySide6.QtCore import Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient,
                           QPainterPath, QPen)

P = {
    'ink': '#263238',
    'muted': '#708089',
    'cream': '#FFF9F0',
    'line': '#E8DED1',
    'coral': '#F06F5B',
    'coral_dark': '#B9473A',
    'yellow': '#F8C65C',
    'mint': '#8DCEB4',
    'blue': '#83BBD0',
    'blue_dark': '#4C8CA4',
    'wood': '#D6A16D',
    'wood_dark': '#B98650',
    'wood_light': '#EBC393',
}

SCENE_W, SCENE_H = 1000, 640

STATIONS = {
    'cutting': {
        'title': 'Cutting station',
        'short': 'Cutting board',
        'subtitle': 'Line up the blade and make five clean, even slices.',
        'accent': P['coral'],
        'xp': 20,
        'tip': 'Even slices cook evenly. The pot is waiting!',
        'hint': 'Move the knife tip onto the dashed guide and click to slice. '
                'Cuts made off the guide are uneven and do not count.',
        'safety': 'Claw your guiding hand — keep fingertips tucked behind the blade.',
        'icon': '🔪',
    },
    'mixing': {
        'title': 'Mixing station',
        'short': 'Mixing bowl',
        'subtitle': 'Stir the sauce with smooth circles.',
        'accent': P['mint'],
        'xp': 15,
        'tip': 'A steady motion mixes the sauce evenly.',
        'hint': 'Hold the mouse button and follow the ring around the bowl.',
        'safety': 'Set the bowl on a stable surface before mixing.',
        'icon': '\U0001f963',
    },
    'boiling': {
        'title': 'Boiling station',
        'short': 'Pot',
        'subtitle': 'Boil the water first, then add the vegetables to simmer.',
        'accent': P['blue'],
        'xp': 30,
        'tip': 'Bubbles mean the water is working for you. Nice simmer!',
        'hint': 'Set High heat and wait for a rolling boil. Drag each of the three '
                'portions slowly from the tray into the marked area. Turn the heat off '
                'when the cook meter reaches 100%.',
        'safety': 'Turn pot handles inward. Add food only once the water is bubbling.',
        'icon': '🍲',
    },
    'sizzling': {
        'title': 'Sizzling station',
        'short': 'Pan',
        'subtitle': 'Sear the food and flip it in the golden window.',
        'accent': P['yellow'],
        'xp': 25,
        'tip': 'Golden edges, every time. Dinner is served!',
        'hint': 'Add the food, then hit FLIP while the marker is in the golden '
                'zone. Three great flips finish the dish.',
        'safety': 'Turn the pan handle inward and use a spatula — hot oil can splash.',
        'icon': '🍳',
    },
}


def font(size, bold=False):
    f = QFont()
    # Prefer the Windows UI font but fall back gracefully on other platforms.
    f.setFamilies(['Segoe UI', 'Inter', 'DejaVu Sans', 'Arial', 'Sans Serif'])
    f.setPointSize(size)
    f.setBold(bold)
    return f


def vgrad(y0, y1, c0, c1):
    g = QLinearGradient(0, y0, 0, y1)
    g.setColorAt(0, QColor(c0))
    g.setColorAt(1, QColor(c1))
    return QBrush(g)


def mix(c0, c1, t):
    """Blend two hex colours; t=0 returns c0, t=1 returns c1."""
    t = max(0.0, min(1.0, t))
    a, b = QColor(c0), QColor(c1)
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
    )


def draw_check(painter, rect, color=QColor('white'), width=3.0):
    """Draw a crisp tick mark without relying on a font glyph."""
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    path = QPainterPath()
    path.moveTo(x + w * 0.18, y + h * 0.52)
    path.lineTo(x + w * 0.42, y + h * 0.76)
    path.lineTo(x + w * 0.82, y + h * 0.26)
    painter.setPen(QPen(color, width, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(path)
