"""Signed-in challenge hub and recipe results dialog."""

from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QDialog, QFrame, QGroupBox, QHBoxLayout, QLabel,
                               QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget)

if __package__:
    from .api_client import ApiError
else:
    from api_client import ApiError

from gameplay.models import AttemptResult, RecipeChallenge
from gameplay.recipes import get_challenge_by_id, get_default_challenges

# Kitchen theme palette
BEIGE = "#f6ecd6"
BEIGE_DARK = "#ead9b8"
CREAM = "#fffaf0"
BROWN = "#3e2a1e"
BROWN_SOFT = "#7a6352"
RED = "#c8362b"
GREEN = "#2e7d32"
GOLD = "#d48806"

class ResultsDialog(QDialog):
    """Displays challenge results, star ratings, accuracy score, and XP rewards."""

    def __init__(self, result: AttemptResult, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Dish Evaluation")
        self.resize(520, 560)
        self.setStyleSheet(f"""
            QDialog {{ background: {BEIGE}; }}
            QLabel {{ color: {BROWN}; }}
            QFrame#card {{ background: {CREAM}; border: 2px solid {BEIGE_DARK}; border-radius: 12px; }}
            QPushButton#primary {{
                background: {RED}; color: white; font-weight: bold; border-radius: 8px; padding: 10px 20px; font-size: 14px;
            }}
            QPushButton#primary:hover {{ background: #b02d23; }}
        """)

        layout = QVBoxLayout(self)
        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)

        # Star Rating Header
        stars_str = "⭐" * result.stars + "☆" * (3 - result.stars)
        stars_lbl = QLabel(stars_str)
        stars_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stars_lbl.setStyleSheet("font-size: 40px; margin-top: 10px;")
        card_layout.addWidget(stars_lbl)

        # Title
        title_text = "Culinary Triumph!" if result.passed else "Needs More Practice"
        title_lbl = QLabel(title_text)
        title_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_lbl.setStyleSheet(f"font-size: 22px; font-weight: bold; color: {RED if not result.passed else GREEN};")
        card_layout.addWidget(title_lbl)

        # Score & XP
        score_box = QHBoxLayout()
        acc_lbl = QLabel(f"Accuracy: <b>{result.accuracy_score}%</b>")
        acc_lbl.setStyleSheet("font-size: 16px;")
        xp_lbl = QLabel(f"XP Earned: <b>+{result.xp_earned} XP</b>")
        xp_lbl.setStyleSheet(f"font-size: 16px; color: {GOLD}; font-weight: bold;")
        score_box.addWidget(acc_lbl)
        score_box.addWidget(xp_lbl)
        card_layout.addLayout(score_box)

        # Leveled up banner
        if result.leveled_up:
            lvl_banner = QLabel(f"🎉 LEVEL UP! You are now a <b>{result.rank_title}</b> (Level {result.new_level})!")
            lvl_banner.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lvl_banner.setStyleSheet(f"background: #fff8e1; border: 1px solid {GOLD}; border-radius: 6px; padding: 8px; font-size: 14px;")
            card_layout.addWidget(lvl_banner)

        # Category Scores
        cat_group = QGroupBox("Performance Breakdown")
        cat_group.setStyleSheet(f"QGroupBox {{ font-weight: bold; color: {BROWN}; margin-top: 10px; }}")
        cat_layout = QVBoxLayout(cat_group)
        for cat, score in result.category_scores.items():
            row = QHBoxLayout()
            row.addWidget(QLabel(cat))
            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(int(score))
            bar.setFixedHeight(14)
            bar.setTextVisible(False)
            bar.setStyleSheet(f"""
                QProgressBar {{ background: {BEIGE_DARK}; border-radius: 4px; }}
                QProgressBar::chunk {{ background: {GREEN if score >= 80 else (GOLD if score >= 60 else RED)}; border-radius: 4px; }}
            """)
            row.addWidget(bar)
            val_lbl = QLabel(f"{int(score)}%")
            val_lbl.setFixedWidth(40)
            row.addWidget(val_lbl)
            cat_layout.addLayout(row)
        card_layout.addWidget(cat_group)

        # Chef Feedback
        fb_group = QGroupBox("Head Chef's Notes")
        fb_group.setStyleSheet(f"QGroupBox {{ font-weight: bold; color: {BROWN}; margin-top: 10px; }}")
        fb_layout = QVBoxLayout(fb_group)
        for note in result.feedback[:4]:
            n_lbl = QLabel(f"• {note}")
            n_lbl.setWordWrap(True)
            n_lbl.setStyleSheet(f"color: {BROWN_SOFT}; font-size: 13px;")
            fb_layout.addWidget(n_lbl)
        card_layout.addWidget(fb_group)

        layout.addWidget(card)

        btn_box = QHBoxLayout()
        ok_btn = QPushButton("Continue", self)
        ok_btn.setObjectName("primary")
        ok_btn.clicked.connect(self.accept)
        btn_box.addStretch()
        btn_box.addWidget(ok_btn)
        btn_box.addStretch()
        layout.addLayout(btn_box)


class KitchenHubWidget(QWidget):
    """The game hub displaying user level, XP progress, and available cooking challenges."""

    challenge_selected = Signal(object)  # Emits RecipeChallenge
    signout_requested = Signal()

    def __init__(self, username: str, user_id: int, api_client=None, token: str | None = None, parent=None):
        super().__init__(parent)
        self.username = username
        self.user_id = user_id
        self.api_client = api_client
        self.token = token
        self._setup_ui()
        self.refresh_progress()

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 24, 24, 24)
        main_layout.setSpacing(16)

        # PROFILE / XP HEADER
        header_card = QFrame()
        header_card.setObjectName("card")
        header_card.setStyleSheet(f"""
            QFrame#card {{ background: {CREAM}; border: 2px solid {BEIGE_DARK}; border-radius: 12px; padding: 12px; }}
        """)
        h_layout = QHBoxLayout(header_card)

        avatar_lbl = QLabel("👨‍🍳")
        avatar_lbl.setStyleSheet("font-size: 44px;")
        h_layout.addWidget(avatar_lbl)

        info_box = QVBoxLayout()
        self.name_lbl = QLabel(f"Chef <b>{self.username}</b>")
        self.name_lbl.setStyleSheet(f"font-size: 20px; color: {BROWN};")
        info_box.addWidget(self.name_lbl)

        self.rank_lbl = QLabel("Level 1: Prep Cook")
        self.rank_lbl.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {RED};")
        info_box.addWidget(self.rank_lbl)

        # XP Bar
        self.xp_bar = QProgressBar()
        self.xp_bar.setRange(0, 100)
        self.xp_bar.setValue(0)
        self.xp_bar.setStyleSheet(f"""
            QProgressBar {{ background: {BEIGE_DARK}; border-radius: 6px; height: 14px; text-align: center; }}
            QProgressBar::chunk {{ background: {GOLD}; border-radius: 6px; }}
        """)
        info_box.addWidget(self.xp_bar)
        self.xp_text_lbl = QLabel("0 / 100 XP")
        self.xp_text_lbl.setStyleSheet(f"font-size: 11px; color: {BROWN_SOFT};")
        info_box.addWidget(self.xp_text_lbl)
        h_layout.addLayout(info_box)

        h_layout.addStretch()

        self.stars_count_lbl = QLabel("⭐ Total Stars: 0")
        self.stars_count_lbl.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {GOLD};")
        h_layout.addWidget(self.stars_count_lbl)

        signout_btn = QPushButton("Sign out")
        signout_btn.setStyleSheet(f"background: {BEIGE_DARK}; color: {BROWN}; font-weight: bold; padding: 8px 16px; border-radius: 6px;")
        signout_btn.clicked.connect(self.signout_requested.emit)
        h_layout.addWidget(signout_btn)

        main_layout.addWidget(header_card)

        # Shown only when saved progress cannot be loaded from the server
        self.status_lbl = QLabel("")
        self.status_lbl.setWordWrap(True)
        self.status_lbl.setStyleSheet("color: #b3261e; font-size: 13px; font-weight: bold;")
        self.status_lbl.hide()
        main_layout.addWidget(self.status_lbl)

        # RECIPES / CHALLENGES TITLE
        ch_title = QLabel("🍳 Cooking Challenges & Lessons")
        ch_title.setStyleSheet(f"font-size: 18px; font-weight: bold; color: {BROWN};")
        main_layout.addWidget(ch_title)

        # SCROLLABLE CHALLENGE CARDS
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ background: transparent; border: none; }}")
        cards_widget = QWidget()
        self.cards_layout = QVBoxLayout(cards_widget)
        self.cards_layout.setSpacing(12)
        scroll.setWidget(cards_widget)

        main_layout.addWidget(scroll, stretch=1)

    def refresh_progress(self):
        """Fetch updated progress and challenges from API client or local service."""
        if self.api_client:
            try:
                progress = self.api_client.get_progress(self.token)
                challenges = self.api_client.get_challenges(self.token)
            except ApiError as exc:
                # Keep whatever is on screen; never replace saved progress with blank local data.
                self.status_lbl.setText(f"⚠ Could not load your saved progress: {exc}")
                self.status_lbl.show()
                return
            self.status_lbl.hide()
        else:
            challenges = [c.to_dict() for c in get_default_challenges()]
            progress = {"current_level": 1, "rank_title": "Prep Cook", "total_xp": 0, "current_level_base_xp": 0, "next_level_xp": 100, "total_stars": 0}

        # Update header
        lvl = progress.get("current_level", 1)
        title = progress.get("rank_title", "Prep Cook")
        total_xp = progress.get("total_xp", 0)
        base_xp = progress.get("current_level_base_xp", 0)
        next_xp = progress.get("next_level_xp", 100)
        stars = progress.get("total_stars", 0)

        self.rank_lbl.setText(f"Level {lvl}: <b>{title}</b>")
        self.stars_count_lbl.setText(f"⭐ Total Stars: {stars}")

        range_xp = max(1, next_xp - base_xp)
        cur_xp_in_lvl = max(0, total_xp - base_xp)
        pct = min(100, int((cur_xp_in_lvl / range_xp) * 100))
        self.xp_bar.setValue(pct)
        self.xp_text_lbl.setText(f"{total_xp} / {next_xp} XP to next level")

        # Rebuild challenge cards
        while self.cards_layout.count():
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for c_dict in challenges:
            card = self._create_challenge_card(c_dict)
            self.cards_layout.addWidget(card)

    def _create_challenge_card(self, c_dict: dict[str, Any]) -> QFrame:
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{ background: {CREAM}; border: 2px solid {BEIGE_DARK}; border-radius: 10px; padding: 14px; }}
            QFrame:hover {{ border: 2px solid {GOLD}; }}
        """)
        layout = QHBoxLayout(card)

        info = QVBoxLayout()
        title_row = QHBoxLayout()
        t_lbl = QLabel(c_dict.get("title", ""))
        t_lbl.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {BROWN};")
        title_row.addWidget(t_lbl)

        diff = c_dict.get("difficulty", "Beginner")
        diff_colors = {"Beginner": GREEN, "Intermediate": GOLD, "Advanced": RED}
        diff_lbl = QLabel(diff)
        diff_lbl.setStyleSheet(f"""
            background: {diff_colors.get(diff, GREEN)}; color: white; border-radius: 4px;
            padding: 2px 8px; font-size: 11px; font-weight: bold;
        """)
        title_row.addWidget(diff_lbl)
        title_row.addStretch()
        info.addLayout(title_row)

        desc_lbl = QLabel(c_dict.get("description", ""))
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(f"color: {BROWN_SOFT}; font-size: 13px;")
        info.addWidget(desc_lbl)

        meta_lbl = QLabel(f"⏱️ Limit: {c_dict.get('time_limit_seconds', 90)}s | 🏆 Base XP: {c_dict.get('base_xp', 100)} XP")
        meta_lbl.setStyleSheet(f"color: {BROWN_SOFT}; font-size: 12px; margin-top: 4px;")
        info.addWidget(meta_lbl)

        layout.addLayout(info, stretch=3)

        # Stars & Cook button
        right_box = QVBoxLayout()
        stars = c_dict.get("best_stars", 0)
        stars_lbl = QLabel("⭐" * stars + "☆" * (3 - stars) if stars > 0 else "Unplayed")
        stars_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        stars_lbl.setStyleSheet(f"font-size: 18px; color: {GOLD}; font-weight: bold;")
        right_box.addWidget(stars_lbl)

        cook_btn = QPushButton("Cook Recipe 🍳")
        cook_btn.setStyleSheet(f"""
            background: {RED}; color: white; font-weight: bold; padding: 10px 18px;
            border-radius: 6px; font-size: 14px;
        """)
        ch_id = c_dict.get("id")
        cook_btn.clicked.connect(lambda _, cid=ch_id: self._start_challenge(cid))
        right_box.addWidget(cook_btn)

        layout.addLayout(right_box, stretch=1)
        return card

    def _start_challenge(self, challenge_id: int):
        if self.api_client:
            try:
                data = self.api_client.get_challenge(challenge_id, self.token)
                c = RecipeChallenge.from_dict(data) if data else None
            except ApiError as exc:
                self.status_lbl.setText(f"Could not load this challenge: {exc}")
                self.status_lbl.show()
                return
            except (KeyError, ValueError, TypeError):
                self.status_lbl.setText("This challenge has invalid data and cannot be started.")
                self.status_lbl.show()
                return
        else:
            c = get_challenge_by_id(challenge_id)
        if c:
            self.status_lbl.hide()
            self.challenge_selected.emit(c)