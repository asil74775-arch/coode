# onboarding.py — İlk açılış ekranı: logo, "Adın ne?", isim kutusu, Devam.
# Not: saydamlık efekti yalnızca ortadaki karta uygulanır; pencerenin tamamına uygulanırsa
# Windows'ta zemin siyah görünür ve çizgi artıkları kalır.

import os
from PySide6.QtCore    import Qt, Signal
from PySide6.QtGui     import QPixmap, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame,
    QLineEdit, QPushButton, QGraphicsDropShadowEffect,
)
import theme as th


class OnboardingScreen(QWidget):
    done = Signal(str)   # kullanıcı adı

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("onb_root")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(f"QWidget#onb_root{{background:{th.get('bg') or th.get('background')};}}")
        self.setMinimumSize(720, 520)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 24)
        outer.addStretch(1)

        card = QFrame()
        card.setObjectName("onb_card")
        card.setFixedWidth(420)
        card.setStyleSheet(
            f"QFrame#onb_card{{background:{th.get('surface')}; border:1px solid {th.get('border2')}; border-radius:28px;}}"
            f"QLabel{{background:transparent; border:none;}}")
        sh = QGraphicsDropShadowEffect(card)
        sh.setBlurRadius(60)
        sh.setOffset(0, 18)
        sh.setColor(QColor(0, 0, 0, 90))
        card.setGraphicsEffect(sh)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(36, 34, 36, 30)
        lay.setSpacing(0)

        from config import RES_DIR
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        path = th.logo_path() if hasattr(th, "logo_path") else os.path.join(RES_DIR, "logo.png")
        if os.path.isfile(path):
            logo.setPixmap(QPixmap(path).scaled(84, 84, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        lay.addWidget(logo)
        lay.addSpacing(14)

        title = QLabel("GÖKTÜRK")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"color:{th.get('text')}; font-size:24px; font-weight:800; letter-spacing:8px;")
        lay.addWidget(title)
        lay.addSpacing(28)

        prompt = QLabel("Adın ne?")
        prompt.setAlignment(Qt.AlignCenter)
        prompt.setStyleSheet(f"color:{th.get('text')}; font-size:17px; font-weight:600;")
        lay.addWidget(prompt)
        lay.addSpacing(12)

        self._input = QLineEdit()
        self._input.setPlaceholderText("Adını yaz")
        self._input.setAlignment(Qt.AlignCenter)
        self._input.setFixedHeight(48)
        self._base_css = (
            f"QLineEdit{{background:{th.get('surface2')}; color:{th.get('text')}; "
            f"border:1px solid {th.get('border2')}; border-radius:24px; font-size:16px; padding:0 18px;}}"
            f"QLineEdit:focus{{border-color:{th.get('accent')};}}")
        self._input.setStyleSheet(self._base_css)
        self._input.returnPressed.connect(self._confirm)
        lay.addWidget(self._input)
        lay.addSpacing(8)

        hint = QLabel("Göktürk sana bu isimle hitap edecek.")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        lay.addWidget(hint)
        lay.addSpacing(22)

        self._btn = QPushButton("Devam")
        self._btn.setCursor(Qt.PointingHandCursor)
        self._btn.setFixedHeight(46)
        self._btn.setStyleSheet(
            f"QPushButton{{background:{th.get('accent')}; color:{th.get('accent_text')}; border:none; "
            f"border-radius:23px; font-size:14px; font-weight:700; min-height:44px;}}"
            f"QPushButton:hover{{background:{th.get('accent_dim')};}}")
        self._btn.clicked.connect(self._confirm)
        lay.addWidget(self._btn)
        lay.addSpacing(16)

        foot = QLabel("Göktürk bir yapay zekadır. Hatalı olabilir.")
        foot.setAlignment(Qt.AlignCenter)
        foot.setStyleSheet(f"color:{th.get('text_muted')}; font-size:10px;")
        lay.addWidget(foot)

        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(card)
        row.addStretch(1)
        outer.addLayout(row)
        outer.addStretch(1)

        # Yalnızca kart solarak belirir (gölge efektiyle çakışmasın diye içerik kabına uygulanır)
        self._card = card
        self._input.setFocus()

    def fade_out(self, callback):
        callback()

    # ── Onay ─────────────────────────────────────────────────────────────────
    def _confirm(self):
        name = self._input.text().strip()
        if not name:
            self._input.setStyleSheet(self._base_css + f"QLineEdit{{border-color:{th.get('error')};}}")
            self._input.setFocus()
            return
        self.fade_out(lambda: self.done.emit(name))
