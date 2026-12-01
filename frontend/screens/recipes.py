from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from ..kitchen.window import KitchenWindow

CARD_WIDTH = 220
CARD_SPACING = 16

RECIPE_STYLE = """
QWidget#recipePage { background: #f6ecd6; color: #3e2a1e; }
QLabel#recipeHeading { font: bold 28px Georgia; color: #8f1f1a; }
QLabel#recipeIntro, QLabel#recipeDescription { color: #655044; }
QScrollArea, QWidget#recipeTrack { background: transparent; border: none; }
QFrame#recipeCard {
    background: #fffaf0; border: 1px solid #ead9b8; border-radius: 12px;
}
QLabel#recipeArtwork {
    background: #f1dfc3; border: 1px dashed #a87e57; border-radius: 8px;
    color: #655044;
}
QLabel#recipeTitle { font: bold 17px Georgia; color: #3e2a1e; }
QLabel#recipeLevel { color: #8f1f1a; font-weight: bold; }
QPushButton#cookBtn {
    background: #c8362b; color: white; border: none; border-radius: 10px;
    padding: 10px 18px; font-weight: 700;
}
QPushButton#cookBtn:hover { background: #b02d23; }
QPushButton#cookBtn:pressed { background: #96251c; }
"""


class RecipeBrowser(QMainWindow):
    def __init__(self, username: str, recipes: list[tuple[str, str, str]]):
        super().__init__()
        self.setWindowTitle("Kitchen Quest | Recipe Browser")
        self.resize(800, 420)
        self.kitchen: KitchenWindow | None = None

        page = QWidget()
        page.setObjectName("recipePage")
        page.setStyleSheet(RECIPE_STYLE)
        self.setCentralWidget(page)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(12)

        header = QHBoxLayout()
        heading = QLabel("Browse recipes")
        heading.setObjectName("recipeHeading")
        header.addWidget(heading)
        header.addStretch()
        cook = QPushButton("Open practice kitchen")
        cook.setObjectName("cookBtn")
        cook.setCursor(Qt.CursorShape.PointingHandCursor)
        cook.clicked.connect(self._open_kitchen)
        header.addWidget(cook)
        layout.addLayout(header)

        intro = QLabel(f"Welcome, {username}! Scroll sideways to browse available lessons.")
        intro.setObjectName("recipeIntro")
        intro.setTextFormat(Qt.TextFormat.PlainText)
        intro.setWordWrap(True)
        layout.addWidget(intro)

        if not recipes:
            layout.addWidget(QLabel("No lessons are available right now."))
            layout.addStretch()
            return

        track = QWidget()
        track.setObjectName("recipeTrack")
        cards = QHBoxLayout(track)
        cards.setContentsMargins(0, 0, 0, 8)
        cards.setSpacing(CARD_SPACING)
        for title, level, description in recipes:
            cards.addWidget(self._make_card(title, level, description))
        cards.addStretch()

        self.carousel = QScrollArea()
        self.carousel.setAccessibleName("Recipe carousel")
        self.carousel.setWidget(track)
        self.carousel.setWidgetResizable(True)
        self.carousel.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        layout.addWidget(self.carousel, 1)

    def _open_kitchen(self):
        if self.kitchen is None:
            self.kitchen = KitchenWindow()
        self.kitchen.show()
        self.kitchen.raise_()
        self.kitchen.activateWindow()

    @staticmethod
    def _make_card(title: str, level: str, description: str) -> QFrame:
        card = QFrame()
        card.setObjectName("recipeCard")
        card.setFixedWidth(CARD_WIDTH)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 12, 12, 12)

        artwork = QLabel("Recipe artwork\nComing soon")
        artwork.setObjectName("recipeArtwork")
        artwork.setAlignment(Qt.AlignmentFlag.AlignCenter)
        artwork.setFixedSize(CARD_WIDTH - 26, 116)
        layout.addWidget(artwork, alignment=Qt.AlignmentFlag.AlignHCenter)

        for text, name in (
            (title, "recipeTitle"),
            (level, "recipeLevel"),
            (description, "recipeDescription"),
        ):
            label = QLabel(text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setObjectName(name)
            label.setWordWrap(True)
            layout.addWidget(label)
        layout.addStretch()
        return card
