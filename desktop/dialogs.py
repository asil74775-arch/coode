# dialogs.py — Windows'un kendi pencereleri yerine uygulama içinde açılan onay / bilgi / metin pencereleri.
# Pencerenin üstüne hafif karartma serilir, ortada Göktürk temasında bir kart açılır.
# Kullanım: info(self, "Başlık", "metin") · ask(self, "Sil", "Silinsin mi?", danger=True) -> bool
#           get_text(self, "Ad", "Yeni isim:", text) -> (metin, ok) · choose(...) -> seçilen düğme sırası ya da None

from PySide6.QtCore import Qt, QEvent, QEventLoop, QPropertyAnimation, QEasingCurve, QTimer, QObject, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QWidget, QFrame, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QGraphicsOpacityEffect, QGraphicsDropShadowEffect, QApplication,
)
import theme as th


def _host(parent):
    w = parent.window() if parent is not None else QApplication.activeWindow()
    return w or parent


class _Overlay(QWidget):
    def __init__(self, host, title, text, buttons, detail=None, field=None, modal=True):
        super().__init__(host)
        self._host = host
        self.result = None
        self._loop = None
        self._modal = modal
        self.setObjectName("dlg_overlay")
        self.setAttribute(Qt.WA_StyledBackground, False)
        self.setGeometry(host.rect())
        host.installEventFilter(self)

        card = QFrame(self)
        card.setObjectName("dlg_card")
        card.setStyleSheet(
            f"QFrame#dlg_card{{background:{th.get('surface')}; border:1px solid {th.get('border2')}; border-radius:22px;}}"
            f"QLabel{{background:transparent; border:none;}}")
        sh = QGraphicsDropShadowEffect(card)
        sh.setBlurRadius(48)
        sh.setOffset(0, 14)
        sh.setColor(QColor(0, 0, 0, 120))
        card.setGraphicsEffect(sh)
        self._card = card
        lay = QVBoxLayout(card)
        lay.setContentsMargins(24, 22, 24, 20)
        lay.setSpacing(10)

        t = QLabel(title)
        t.setStyleSheet(f"color:{th.get('text')}; font-size:16px; font-weight:700;")
        lay.addWidget(t)
        if text:
            m = QLabel(text)
            m.setWordWrap(True)
            m.setTextInteractionFlags(Qt.TextSelectableByMouse)
            m.setStyleSheet(f"color:{th.get('text_dim')}; font-size:13px; line-height:1.5;")
            lay.addWidget(m)
        if detail:
            d = QLabel(detail)
            d.setWordWrap(True)
            d.setTextInteractionFlags(Qt.TextSelectableByMouse)
            d.setStyleSheet(f"color:{th.get('text')}; background:{th.get('surface2')}; border:1px solid {th.get('border')};"
                            f"border-radius:12px; padding:10px 12px; font-family:'JetBrains Mono','Consolas',monospace; font-size:12px;")
            lay.addWidget(d)
        self._edit = None
        if field is not None:
            e = QLineEdit(field.get("text", ""))
            if field.get("password"):
                e.setEchoMode(QLineEdit.Password)
            e.setPlaceholderText(field.get("placeholder", ""))
            e.setStyleSheet(f"QLineEdit{{background:{th.get('surface2')}; color:{th.get('text')}; border:1px solid {th.get('border2')};"
                            f"border-radius:14px; padding:9px 14px; font-size:13px;}}"
                            f"QLineEdit:focus{{border-color:{th.get('accent')};}}")
            e.returnPressed.connect(lambda: self._finish(self._default))
            lay.addWidget(e)
            self._edit = e
            QTimer.singleShot(0, lambda: (e.setFocus(), e.selectAll()))

        lay.addSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch()
        self._default = None
        self._cancel = None
        btns = []
        for i, (label, role) in enumerate(buttons):
            b = QPushButton(label)
            b.setCursor(Qt.PointingHandCursor)
            if role in ("primary", "danger"):
                col = th.get("error") if role == "danger" else th.get("accent")
                fg = "#ffffff" if role == "danger" else th.get("accent_text")
                b.setStyleSheet(f"QPushButton{{background:{col}; color:{fg}; border:none; border-radius:15px; "
                                f"padding:8px 18px; min-height:18px; font-size:13px; font-weight:700;}}"
                                f"QPushButton:hover{{background:{th.get('accent_dim') if role != 'danger' else col};}}")
                if self._default is None:
                    self._default = i
            else:
                b.setStyleSheet(f"QPushButton{{background:transparent; color:{th.get('text_dim')}; border:1px solid {th.get('border2')};"
                                f"border-radius:15px; padding:8px 18px; min-height:18px; font-size:13px;}}"
                                f"QPushButton:hover{{background:{th.get('surface2')}; color:{th.get('text')};}}")
                if role == "cancel":
                    self._cancel = i
            b.clicked.connect(lambda _=False, i=i: self._finish(i))
            btns.append(b)
            row.addWidget(b)
        if self._default is None and btns:
            self._default = len(btns) - 1
        lay.addLayout(row)
        self._btns = btns
        card.setFixedWidth(min(460, max(320, host.width() - 80)))
        card.adjustSize()
        self._place()

        self._fx = QGraphicsOpacityEffect(self)
        self._fx.setOpacity(0.0)
        self.setGraphicsEffect(self._fx)
        self._anim = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self.show()
        self.raise_()
        self._anim.start()
        self._anim.finished.connect(lambda: self.setGraphicsEffect(None))
        if self._edit is None and btns:
            btns[self._default].setFocus()

    def _place(self):
        c = self._card
        c.move((self.width() - c.width()) // 2, max(20, (self.height() - c.height()) // 2 - 20))

    def eventFilter(self, obj, ev):
        if obj is self._host and ev.type() == QEvent.Resize:
            self.setGeometry(self._host.rect())
            self._place()
        return False

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 115 if th.get("mode") != "light" else 70))

    def mousePressEvent(self, e):
        if not self._card.geometry().contains(e.position().toPoint()) and self._cancel is not None:
            self._finish(self._cancel)
        e.accept()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self._finish(self._cancel)
        elif e.key() in (Qt.Key_Return, Qt.Key_Enter) and self._edit is None:
            self._finish(self._default)
        else:
            super().keyPressEvent(e)

    def _finish(self, i):
        if self.result is not None or not self.isVisible():
            return
        self.result = (i,)
        self.text = self._edit.text() if self._edit is not None else ""
        self._host.removeEventFilter(self)
        self.hide()
        self.deleteLater()
        if self._loop is not None:
            self._loop.quit()

    def run(self):
        self._loop = QEventLoop()
        self._loop.exec()
        return self.result[0] if self.result else None


def choose(parent, title, text, buttons, detail=None):
    """buttons: [(etiket, rol)] rol: primary | danger | cancel | normal. Seçilen sıra ya da None (Esc)."""
    return _Overlay(_host(parent), title, text, buttons, detail=detail).run()


def info(parent, title, text, detail=None):
    choose(parent, title, text, [("Tamam", "primary")], detail=detail)


def ask(parent, title, text, yes="Evet", no="Vazgeç", danger=False) -> bool:
    return choose(parent, title, text, [(no, "cancel"), (yes, "danger" if danger else "primary")]) == 1


def get_text(parent, title, label, text="", password=False, placeholder="", ok="Tamam"):
    o = _Overlay(_host(parent), title, label, [("Vazgeç", "cancel"), (ok, "primary")],
                 field={"text": text, "password": password, "placeholder": placeholder})
    r = o.run()
    return (o.text, r == 1)


def notify(parent, title, text):
    """Beklemeyen bilgi kartı (alarm gibi): kapatılana kadar durur, akışı durdurmaz."""
    _Overlay(_host(parent), title, text, [("Tamam", "primary")])


class _Scrim(QWidget):
    """Ana pencerenin üstüne serilen hafif karartma (sunulan pencere açıkken)."""

    def __init__(self, host):
        super().__init__(host)
        self.setGeometry(host.rect())
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.show()
        self.raise_()

    def paintEvent(self, e):
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 115 if th.get("mode") != "light" else 70))


class _CardPainter(QObject):
    """Bir pencerenin arkasına yuvarlak köşeli, opak kart çizer."""

    def __init__(self, w):
        super().__init__(w)
        w.installEventFilter(self)

    def eventFilter(self, obj, ev):
        if ev.type() == QEvent.Paint:
            p = QPainter(obj)
            p.setRenderHint(QPainter.Antialiasing)
            p.setPen(QPen(QColor(th.get("border2")), 1))
            p.setBrush(QColor(th.get("surface")))
            p.drawRoundedRect(QRectF(obj.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 22, 22)
            p.end()
        return False


def present(dlg, parent=None):
    """Bir QDialog'u çerçevesiz, yuvarlak köşeli kart olarak uygulamanın ortasında açar; arkası kararır."""
    host = _host(parent or dlg.parentWidget())
    dlg.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
    dlg.setAttribute(Qt.WA_TranslucentBackground)
    dlg.setAttribute(Qt.WA_StyledBackground, True)
    dlg.setObjectName("dlg_card")
    # Saydam pencerede stil arka planı Windows'ta çizilmiyor: kartı kendimiz boyuyoruz
    dlg.setStyleSheet(dlg.styleSheet() + "QDialog#dlg_card{background:transparent; border:none;}")
    dlg._card_painter = _CardPainter(dlg)
    x = QPushButton("×", dlg)
    x.setCursor(Qt.PointingHandCursor)
    x.setToolTip("Kapat (Esc)")
    x.setFixedSize(30, 30)
    x.setStyleSheet(f"QPushButton{{background:transparent; color:{th.get('text_muted')}; border:none; border-radius:15px;"
                    f"font-size:18px; padding:0; min-height:28px;}}"
                    f"QPushButton:hover{{background:{th.get('surface2')}; color:{th.get('text')};}}")
    x.clicked.connect(dlg.reject)

    def place():
        x.move(dlg.width() - 40, 10)
        x.raise_()
        if host is not None and host.isVisible():
            g = host.geometry()
            dlg.move(g.x() + (g.width() - dlg.width()) // 2, g.y() + (g.height() - dlg.height()) // 2 - 10)
    dlg.adjustSize()
    QTimer.singleShot(0, place)
    scrim = _Scrim(host) if host is not None else None
    try:
        return dlg.exec()
    finally:
        if scrim is not None:
            scrim.deleteLater()
