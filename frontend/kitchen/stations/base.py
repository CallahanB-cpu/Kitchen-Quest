"""Shared scaffolding for interactive practice station screens."""

import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QKeySequence, QPainter, QPen, QShortcut
from PySide6.QtWidgets import (QGraphicsScene, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from ..background import paint_station_room
from ..ingredients import PANTRY, RECIPE_CHOICES, draw_ingredient, station_recipe_name
from ..scene import SceneView
from ..theme import P, STATIONS, draw_check, font


class StationScene(QGraphicsScene):
    """A self-contained mini-game drawn on a 1000x640 canvas.

    Subclasses implement ``advance`` and the ``on_*`` input hooks. All the
    scene chrome (toast messages, button styling, completion card) lives here.
    """

    completed = Signal()
    restarted = Signal()
    progress = Signal(str)
    back_requested = Signal()

    def __init__(self, key):
        super().__init__(0, 0, 1000, 640)
        self.key = key
        self.cfg = STATIONS[key]
        self.ingredient_key = RECIPE_CHOICES[key]
        self.done = False
        self.hide_cursor = False
        self._last = time.perf_counter()
        self._toast = ''
        self._toast_t = 0.0
        self._toast_color = P['ink']
        self._overlay_buttons = {}
        self._pressed_button = None
        self._mouse = QPointF(-200, -200)

        self.timer = QTimer(self)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self._tick)

    # -- lifecycle --------------------------------------------------------
    def start(self):
        self._last = time.perf_counter()
        self.timer.start()

    def stop(self):
        self.timer.stop()

    def _tick(self):
        now = time.perf_counter()
        dt = min(now - self._last, 0.05)
        self._last = now
        self.advance(dt)
        self.update()

    def reset(self):
        """Return the station to its starting state (used by 'Cook again')."""
        self.done = False
        self._toast = ''
        self._toast_t = 0.0
        self._pressed_button = None
        self._overlay_buttons = {}
        self.scene_reset()
        self.restarted.emit()
        self.update()

    def scene_reset(self):
        """Subclasses clear their own state here."""

    @property
    def ingredient(self):
        return PANTRY[self.ingredient_key]

    @property
    def matches_recipe(self):
        return self.ingredient_key == RECIPE_CHOICES[self.key]

    def set_ingredient(self, key):
        if self.ingredient_key != key:
            self.ingredient_key = key
            self.reset()
            self.progress.emit(self.progress_text())

    def set_complete(self):
        if self.done:
            return
        self.done = True
        self.completed.emit()
        self.update()

    # -- per-frame --------------------------------------------------------
    def advance(self, dt):
        if self._toast_t > 0:
            self._toast_t = max(0.0, self._toast_t - dt)

    def toast(self, text, color=P['ink'], duration=2.0):
        self._toast = text
        self._toast_color = color
        self._toast_t = duration
        self.update()

    # -- input ------------------------------------------------------------
    def scene_buttons(self):
        """Named hit boxes for the station's own painted controls."""
        return {}

    def button_rects(self):
        rects = {} if self.done else dict(self.scene_buttons())
        rects.update(self._overlay_buttons)
        return rects

    def mousePressEvent(self, e):
        pos = e.scenePos()
        self._mouse = QPointF(pos)
        if self.done:
            for name, rect in self._overlay_buttons.items():
                if rect.contains(pos):
                    self._pressed_button = name
                    self.update()
                    return
            return
        for name, rect in self.scene_buttons().items():
            if rect.contains(pos):
                self._pressed_button = name
                self.update()
                return
        if self.on_press(pos, e):
            e.accept()
        else:
            super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        self._mouse = QPointF(e.scenePos())
        self.on_move(e.scenePos(), e)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        pos = e.scenePos()
        pressed, self._pressed_button = self._pressed_button, None
        if pressed:
            for name, rect in self.button_rects().items():
                if name == pressed and rect.contains(pos):
                    self.on_button(name)
                    break
            self.update()
        else:
            self.on_release(pos, e)
        super().mouseReleaseEvent(e)

    def on_button(self, name):
        if name == 'again':
            self.reset()
            self.progress.emit(self.progress_text() if hasattr(self, 'progress_text')
                               else 'Ready — try again')
        elif name == 'back':
            self.back_requested.emit()

    def on_press(self, pos, event):
        """Return true to accept the press and track its drag."""

    def on_move(self, pos, event):
        """Subclass hook."""

    def on_release(self, pos, event):
        """Subclass hook."""

    def is_hover(self, name):
        rect = self.button_rects().get(name)
        return rect is not None and rect.contains(self._mouse)

    def drawBackground(self, p, rect):
        paint_station_room(p, self.cfg['accent'], stove=self.stove)

    stove = False

    # -- painting helpers -------------------------------------------------
    def paint_button(self, p, rect, text, color, hovered=False, enabled=True,
                     icon=None, sub=None):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not enabled:
            fill = QColor('#E5DACB')
            text_color = QColor('#655B50')
            border = QColor('#D3C6B6')
        else:
            fill = QColor(color)
            if hovered:
                fill = fill.lighter(112)
            text_color = QColor(P['ink'])
            border = fill.darker(118)
        p.setPen(QPen(border, 2))
        p.setBrush(fill)
        p.drawRoundedRect(rect, 13, 13)
        if enabled:
            p.setPen(QPen(QColor(255, 255, 255, 95), 2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(3, 3, -3, -3), 11, 11)

        if icon:
            icon_rect = QRectF(rect.x() + 10, rect.y(), 36, rect.height())
            if icon in PANTRY:
                draw_ingredient(p, icon_rect.center(), icon, size=0.48)
            else:
                p.setFont(font(16))
                p.setPen(text_color)
                p.drawText(icon_rect, Qt.AlignmentFlag.AlignCenter, icon)
            text_rect = rect.adjusted(48, 0, -8, 0)
        else:
            text_rect = rect
        p.setFont(font(11, True))
        p.setPen(text_color)
        if sub:
            p.drawText(text_rect.adjusted(0, -11, 0, 0),
                       Qt.AlignmentFlag.AlignCenter, text)
            p.setFont(font(8))
            p.setPen(QColor('#5C666B'))
            p.drawText(text_rect.adjusted(0, 13, 0, 0),
                       Qt.AlignmentFlag.AlignCenter, sub)
        else:
            p.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, text)

    def paint_pill(self, p, x, y, text, color=None, width=None):
        color = color or P['ink']
        p.setFont(font(10, True))
        metrics = QFontMetrics(p.font())
        w = width or (metrics.horizontalAdvance(text) + 34)
        rect = QRectF(x, y, w, 30)
        p.setPen(QPen(QColor(color).darker(125), 1.5))
        p.setBrush(QColor('#FFFCF3'))
        p.drawRoundedRect(rect, 15, 15)
        p.setPen(QColor(P['ink']))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)
        return rect

    def paint_toast(self, p):
        if self._toast_t <= 0 or not self._toast:
            return
        alpha = 235 if self._toast_t > 0.35 else int(235 * self._toast_t / 0.35)
        p.setFont(font(11, True))
        metrics = QFontMetrics(p.font())
        w = min(560, metrics.horizontalAdvance(self._toast) + 48)
        rect = QRectF(500 - w / 2, 88, w, 42)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self._toast_color).darker(115))
        p.setOpacity(alpha / 255)
        p.drawRoundedRect(rect, 21, 21)
        p.setPen(QColor('white'))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._toast)
        p.setOpacity(1.0)

    def paint_completion(self, p):
        if not self.done:
            self._overlay_buttons = {}
            return
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(22, 30, 34, 120))
        p.drawRect(QRectF(0, 0, 1000, 640))

        panel = QRectF(268, 132, 464, 372)
        p.setBrush(QColor(0, 0, 0, 60))
        p.drawRoundedRect(panel.adjusted(4, 8, 4, 8), 26, 26)
        p.setBrush(QColor(P['cream']))
        p.setPen(QPen(QColor(self.cfg['accent']), 3))
        p.drawRoundedRect(panel, 24, 24)

        circle = QRectF(452, 158, 96, 96)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.cfg['accent']))
        p.drawEllipse(circle)
        draw_check(p, circle.adjusted(26, 26, -26, -26), QColor('white'), 7)

        p.setPen(QColor(P['ink']))
        p.setFont(font(22, True))
        p.drawText(QRectF(288, 262, 424, 34),
                   Qt.AlignmentFlag.AlignCenter, 'Station complete!')
        p.setFont(font(11))
        p.setPen(QColor(P['muted']))
        p.drawText(QRectF(288, 294, 424, 24),
                   Qt.AlignmentFlag.AlignCenter, self.cfg['title'])

        p.setFont(font(18, True))
        p.setPen(QColor(P['coral']))
        p.drawText(QRectF(288, 320, 424, 34),
                   Qt.AlignmentFlag.AlignCenter,
                   f"+{self.cfg['xp']} XP" if self.matches_recipe else "Practice complete")

        p.setFont(font(10))
        p.setPen(QColor(P['ink']))
        p.drawText(QRectF(310, 356, 380, 48),
                   Qt.TextFlag.TextWordWrap | Qt.AlignmentFlag.AlignHCenter,
                   self.cfg['tip'] if self.matches_recipe else
                   f'The recipe calls for {station_recipe_name(self.key).lower()}. '
                   'Choose it in the pantry to earn quest XP.')

        again = QRectF(298, 424, 184, 48)
        back = QRectF(518, 424, 184, 48)
        self._overlay_buttons = {'again': again, 'back': back}
        self.paint_button(p, again, 'Cook again', '#F3E5D2',
                          hovered=self._pressed_button == 'again')
        self.paint_button(p, back, 'Back to kitchen', self.cfg['accent'],
                          hovered=self._pressed_button == 'back')

    def drawForeground(self, p, rect):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_scene(p)
        self.paint_toast(p)
        self.paint_completion(p)

    def paint_scene(self, p):
        """Subclasses draw their interactive workspace here."""


class StationScreen(QWidget):
    """A station header and instruction strip above the interactive view."""

    completed = Signal(str)
    back_requested = Signal()

    def __init__(self, key, scene_class, parent=None):
        super().__init__(parent)
        self.key = key
        self.cfg = STATIONS[key]
        self.setObjectName('stationPage')
        self.setStyleSheet(
            'QWidget#stationPage{background:#FFF9F0}'
            'QPushButton#backBtn{background:#FFFFFF;border:2px solid #E8DED1;'
            'border-radius:14px;padding:9px 16px;font-size:12px;font-weight:700;'
            'color:#263238}'
            'QPushButton#backBtn:hover{background:#FFF1D4;border-color:#F06F5B;color:#B9473A}'
            'QLabel#stationTitle{font-size:20px;font-weight:700;color:#263238}'
            'QLabel#stationSub{font-size:12px;color:#394640}'
            'QLabel#stationStatus{font-size:11px;font-weight:700;color:#B9473A;'
            'background:#FFF1D4;border-radius:12px;padding:6px 14px}'
            'QLabel#hint{background:#FFF5E2;border-bottom:1px solid #D7C7B0;'
            'color:#28332F;font-size:13px;padding:8px 20px}'
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        header = QWidget()
        header.setObjectName('stationHeader')
        header.setStyleSheet('QWidget#stationHeader{background:#FFFFFF;'
                             'border-bottom:1px solid #E8DED1}')
        head = QHBoxLayout(header)
        head.setContentsMargins(18, 12, 22, 12)
        head.setSpacing(14)
        self.back_btn = QPushButton('←  Kitchen')
        self.back_btn.setObjectName('backBtn')
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        head.addWidget(self.back_btn)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        title = QLabel(self.cfg['title'])
        title.setObjectName('stationTitle')
        subtitle = QLabel(self.cfg['subtitle'])
        subtitle.setObjectName('stationSub')
        titles.addWidget(title)
        titles.addWidget(subtitle)
        head.addLayout(titles)
        head.addStretch()

        self.status = QLabel('Ready')
        self.status.setObjectName('stationStatus')
        head.addWidget(self.status)
        root.addWidget(header)

        hint = QLabel(f"{self.cfg['hint']}\nSafety tip  \u00b7  {self.cfg['safety']}")
        hint.setObjectName('hint')
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.scene = scene_class(key)
        self.view = SceneView(self.scene)
        if self.scene.hide_cursor:
            self.scene.completed.connect(self._sync_cursor)
            self.scene.restarted.connect(self._sync_cursor)
            self._sync_cursor()
        root.addWidget(self.view, 1)

        self.scene.progress.connect(self.status.setText)
        self.scene.completed.connect(self._on_completed)
        self.scene.back_requested.connect(self.back_requested.emit)
        self.back_btn.clicked.connect(self.back_requested.emit)
        if hasattr(self.scene, 'progress_text'):
            self.status.setText(self.scene.progress_text())

        esc = QShortcut(QKeySequence(Qt.Key.Key_Escape), self)
        esc.activated.connect(self.back_requested.emit)

    def _sync_cursor(self):
        cursor = Qt.CursorShape.ArrowCursor if self.scene.done else Qt.CursorShape.BlankCursor
        self.view.setCursor(cursor)

    def _on_completed(self):
        if self.scene.matches_recipe:
            self.status.setText(f"Complete  ·  +{self.cfg['xp']} XP")
        else:
            self.status.setText(f'Practice complete  ·  Needs {station_recipe_name(self.key)}')
        self.completed.emit(self.key)

    def activate(self):
        self.scene.start()
        self.view.fit()
        self.view.setFocus()

    def deactivate(self):
        self.scene.stop()

    def update_status(self, text):
        self.status.setText(text)
