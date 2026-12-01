"""Shared palette, fonts and painting helpers for the 2D kitchen."""

from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient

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
