# widgets.py — Göktürk profesyonel UI bileşenleri v3.7.2

import re
from PySide6.QtCore    import Qt, Signal, QSize, QPropertyAnimation, QEasingCurve, QTimer
from PySide6.QtGui     import QColor, QPainter, QPainterPath, QLinearGradient
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame,
    QScrollArea, QSizePolicy, QPushButton, QDialog,
    QTextEdit, QProgressBar, QMenu, QApplication,
    QGraphicsOpacityEffect,
)
import theme as th


def clean_ai_text(text: str) -> str:
    """Qwen3 <think> bloklarını gizle (yarım kalmış olanlar dahil)."""
    if not text:
        return ""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "<think>" in text:
        text = text.split("<think>")[0]
    return text.strip()


# ── Hızlı markdown metni ─────────────────────────────────────────────────────
from PySide6.QtWidgets import QTextBrowser as _QTB


class MdText(_QTB):
    """Yapay zekâ cevabı için kendi yüksekliğini ayarlayan, kaydırmasız markdown görünümü.

    Kelime kaydırmalı QLabel'a göre çok daha hızlı dizilir: uzun cevaplarda ve akış sırasında
    arayüz takılmaz."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.NoFrame)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setOpenExternalLinks(True)
        self.setReadOnly(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.document().setDocumentMargin(0)
        self.viewport().setAutoFillBackground(False)
        self._raw = ""
        self._w = -1
        pal = self.palette()
        pal.setColor(pal.ColorRole.Link, QColor(th.get("accent")))
        self.setPalette(pal)
        self.document().setDefaultStyleSheet(f"a {{ color:{th.get('accent')}; }}")

    def setStyleSheet(self, css: str):
        # genel QTextEdit kutu stili (dolgu, çerçeve) buraya uygulanmasın
        super().setStyleSheet("QTextBrowser{padding:0; margin:0; border:none; background:transparent;"
                              + css.replace("background:transparent;", "").replace("border:none;", "") + "}")
        pal = self.palette()
        pal.setColor(pal.ColorRole.Link, QColor(th.get("accent")))
        self.setPalette(pal)

    def setText(self, text: str):
        self._raw = text or ""
        self.setMarkdown(self._raw)
        self._fit(force=True)

    def text(self) -> str:
        return self._raw

    def _fit(self, force=False):
        w = self.viewport().width()
        if w <= 0 or (w == self._w and not force):
            return
        self._w = w
        self.document().setTextWidth(w)
        m = self.contentsMargins()
        h = int(self.document().size().height() + 0.99) + m.top() + m.bottom() + 2 * self.frameWidth()
        if h != self.height():
            self.setFixedHeight(h)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._fit()

    def wheelEvent(self, e):
        e.ignore()   # kaydırma sohbet görünümüne geçsin


# ── Telemetri: küçük daire grafikleri ────────────────────────────────────────
class _Donut(QWidget):
    S = 38

    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.key, self.pct, self.text, self.sub = key, 0.0, "–", key
        self.setFixedSize(self.S + 8, self.S + 16)

    def set(self, pct: float, text: str, tip: str):
        pct = max(0.0, min(100.0, pct))
        if tip != self.toolTip():
            self.setToolTip(tip)
        # değişmeyen değer için yeniden çizme
        if text == self.text and abs(pct - self.pct) < 0.5:
            return
        self.pct, self.text = pct, text
        self.update()

    def paintEvent(self, e):
        from PySide6.QtGui import QPen, QFont
        from PySide6.QtCore import QRectF
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = 4.0
        r = QRectF((self.width() - self.S) / 2 + w / 2, w / 2, self.S - w, self.S - w)
        pen = QPen(QColor(th.get("border2") or th.get("border")), w)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.drawEllipse(r)
        pct = self.pct
        col = th.get("accent") if pct < 85 else th.get("error")
        if pct > 0.5:
            pen.setColor(QColor(col))
            p.setPen(pen)
            p.drawArc(r, 90 * 16, -int(pct / 100 * 360 * 16))
        p.setPen(QColor(th.get("text")))
        f = QFont(self.font())
        f.setPixelSize(10)
        f.setBold(True)
        p.setFont(f)
        p.drawText(r, Qt.AlignCenter, self.text)
        p.setPen(QColor(th.get("text_muted")))
        f.setPixelSize(9)
        f.setBold(False)
        p.setFont(f)
        p.drawText(QRectF(0, self.S + 2, self.width(), 13), Qt.AlignCenter, self.sub)
        p.end()


class TelemetryBar(QWidget):
    """CPU, RAM, GPU ve VRAM kullanımı: dört küçük daire grafik."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 2, 0, 2)
        lay.setSpacing(0)
        self._d = {}
        for key in ("CPU", "RAM", "GPU", "VRAM"):
            d = _Donut(key)
            self._d[key] = d
            lay.addWidget(d)
            if key != "VRAM":
                lay.addStretch()

    def update_stats(self, stats: dict):
        cpu = float(stats.get("cpu", 0) or 0)
        ram = float(stats.get("ram", 0) or 0)
        gpu = float(stats.get("gpu", 0) or 0)
        vu, vt = float(stats.get("vram", 0) or 0), float(stats.get("vram_total", 0) or 0)
        ru, rt = stats.get("ram_used"), stats.get("ram_total")
        self._d["CPU"].set(cpu, f"{int(cpu)}", f"İşlemci: %{int(cpu)}")
        self._d["RAM"].set(ram, f"{int(ram)}",
                           f"RAM: %{int(ram)}" + (f" ({ru:.1f} / {rt:.1f} GB)" if ru is not None and rt else ""))
        if vt:
            self._d["GPU"].set(gpu, f"{int(gpu)}", f"Ekran kartı: %{int(gpu)}")
            self._d["VRAM"].set(vu / vt * 100, f"{vu:.1f}", f"VRAM: {vu:.1f} / {vt:.1f} GB")
        else:
            self._d["GPU"].set(0, "–", "NVIDIA ekran kartı bulunamadı")
            self._d["VRAM"].set(0, "–", "NVIDIA ekran kartı bulunamadı")

    def refresh_theme(self):
        for d in self._d.values():
            d.update()


# ── Mesaj altı ikonları ───────────────────────────────────────────────────────
def action_icon(kind: str, color: str, size: int = 48):
    """copy | check | edit | speak — ince çizgili vektörel ikonlar."""
    from PySide6.QtGui import QPixmap, QIcon, QPen, QPolygonF
    from PySide6.QtCore import QRectF, QPointF
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 24.0
    pen = QPen(QColor(color), 1.8 * s)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    if kind == "copy":
        p.drawRoundedRect(QRectF(8 * s, 8 * s, 12 * s, 12 * s), 2.5 * s, 2.5 * s)
        p.drawPolyline(QPolygonF([QPointF(16 * s, 4.5 * s), QPointF(6.5 * s, 4.5 * s),
                                  QPointF(4.5 * s, 6.5 * s), QPointF(4.5 * s, 16 * s)]))
    elif kind == "check":
        p.drawPolyline(QPolygonF([QPointF(5 * s, 12.5 * s), QPointF(10 * s, 17.5 * s),
                                  QPointF(19 * s, 7 * s)]))
    elif kind == "edit":
        p.drawPolygon(QPolygonF([QPointF(15 * s, 4.5 * s), QPointF(19.5 * s, 9 * s),
                                 QPointF(9 * s, 19.5 * s), QPointF(4.5 * s, 19.5 * s),
                                 QPointF(4.5 * s, 15 * s)]))
        p.drawLine(QPointF(13 * s, 6.5 * s), QPointF(17.5 * s, 11 * s))
    elif kind == "speak":
        p.drawPolygon(QPolygonF([QPointF(4 * s, 9.5 * s), QPointF(8 * s, 9.5 * s), QPointF(12.5 * s, 5.5 * s),
                                 QPointF(12.5 * s, 18.5 * s), QPointF(8 * s, 14.5 * s), QPointF(4 * s, 14.5 * s)]))
        p.drawArc(QRectF(11 * s, 8.5 * s, 6 * s, 7 * s), -60 * 16, 120 * 16)
        p.drawArc(QRectF(11 * s, 5 * s, 10 * s, 14 * s), -60 * 16, 120 * 16)
    p.end()
    return QIcon(pm)


# ── Sohbet Balonu ─────────────────────────────────────────────────────────────
class ChatBubble(QFrame):
    edit_submitted = Signal(object, str)   # (bu balon, yeni metin)
    speak_requested = Signal(str)

    def __init__(self, role: str, text: str, parent=None):
        super().__init__(parent)
        self._role = role
        self._text = text
        self.msg_id = None
        is_user = role == "user"
        self._is_user = is_user
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet("background:transparent;")

        # Hafif fade-in (bitince efekt kaldırılır; düzenleme kutusunu bozmasın)
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0)
        self.setGraphicsEffect(self._opacity)
        self._anim = QPropertyAnimation(self._opacity, b"opacity")
        self._anim.setDuration(180)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutQuad)
        self._anim.finished.connect(lambda: self.setGraphicsEffect(None))
        QTimer.singleShot(10, self._anim.start)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(20, 6, 20, 6)
        outer.setSpacing(0)
        if is_user:
            outer.addStretch()

        col = QVBoxLayout()
        col.setSpacing(4)
        col.setContentsMargins(0, 0, 0, 0)

        bubble = QFrame()
        bubble.setObjectName("bubble_user" if is_user else "bubble_ai")
        r = th.get("radius", 12)
        if is_user:
            # Qt QSS tek tek köşe ister (çok değerli border-radius geçersizdi)
            bubble.setStyleSheet(
                f"QFrame#bubble_user{{background:{th.get('surface3')};"
                f"border:1px solid {th.get('border2')};"
                f"border-top-left-radius:18px; border-top-right-radius:6px;"
                f"border-bottom-left-radius:18px; border-bottom-right-radius:18px;}}"
            )
            bubble.setMaximumWidth(580)
            bubble.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        else:
            bubble.setStyleSheet(
                f"QFrame#bubble_ai{{background:transparent; border:none;"
                f"border-left:2px solid {th.get('accent')};}}"
            )
            bubble.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self._bubble = bubble

        inner = QVBoxLayout(bubble)
        inner.setContentsMargins(16, 10, 16, 10) if is_user else inner.setContentsMargins(18, 4, 8, 4)
        inner.setSpacing(6)

        if not is_user:
            name_lbl = QLabel("Göktürk")
            self._name_lbl = name_lbl
            name_lbl.setStyleSheet(
                f"color:{th.get('accent')}; font-size:11px; font-weight:700;"
                f"letter-spacing:1px; background:transparent; border:none;"
            )
            inner.addWidget(name_lbl)

        if not is_user:
            txt_lbl = MdText()
            text = clean_ai_text(text)
        else:
            txt_lbl = QLabel()
            txt_lbl.setWordWrap(True)
            txt_lbl.setTextFormat(Qt.PlainText)
            txt_lbl.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.LinksAccessibleByMouse)
        txt_lbl.setText(text)
        txt_lbl.setStyleSheet(
            f"color:{th.get('text')}; font-size:13.5px; background:transparent; border:none;"
        )
        inner.addWidget(txt_lbl)
        self._txt_lbl = txt_lbl

        # Düzenleme alanı (başta gizli)
        self._editor_box = QWidget()
        self._editor_box.setStyleSheet("background:transparent; border:none;")
        eb = QVBoxLayout(self._editor_box)
        eb.setContentsMargins(0, 0, 0, 0)
        eb.setSpacing(8)
        from PySide6.QtWidgets import QPlainTextEdit
        self._editor = QPlainTextEdit()
        self._editor.setMinimumWidth(420)
        self._editor.setStyleSheet(
            f"QPlainTextEdit{{background:{th.get('surface2')}; color:{th.get('text')};"
            f"border:1px solid {th.get('accent')}; border-radius:12px; padding:8px 10px;"
            f"font-size:13.5px;}}"
        )
        eb.addWidget(self._editor)
        erow = QHBoxLayout()
        erow.addStretch()
        b_cancel = QPushButton("Vazgec")
        b_cancel.setCursor(Qt.PointingHandCursor)
        b_cancel.setStyleSheet(
            f"QPushButton{{background:transparent; color:{th.get('text_dim')};"
            f"border:1px solid {th.get('border2')}; border-radius:10px; padding:6px 14px;"
            f"font-size:12px; font-weight:600;}}"
            f"QPushButton:hover{{color:{th.get('text')}; border-color:{th.get('text_dim')};}}"
        )
        b_cancel.clicked.connect(self._cancel_edit)
        b_send = QPushButton("Gonder")
        b_send.setCursor(Qt.PointingHandCursor)
        b_send.setStyleSheet(
            f"QPushButton{{background:{th.get('accent')}; color:{th.get('accent_text')};"
            f"border:none; border-radius:10px; padding:6px 16px; font-size:12px; font-weight:700;}}"
            f"QPushButton:hover{{background:{th.get('accent_dim')};}}"
        )
        b_send.clicked.connect(self._submit_edit)
        erow.addWidget(b_cancel)
        erow.addWidget(b_send)
        eb.addLayout(erow)
        self._editor_box.hide()
        inner.addWidget(self._editor_box)

        col.addWidget(bubble)

        # Aksiyon satırı: balonun altında, ikonlu
        self._actions = QWidget()
        self._actions.setStyleSheet("background:transparent;")
        ar = QHBoxLayout(self._actions)
        ar.setContentsMargins(4 if not is_user else 0, 0, 0, 0)
        ar.setSpacing(2)
        if is_user:
            ar.addStretch()
        self._btn_copy = self._action_btn("copy", "Kopyala")
        self._btn_copy.clicked.connect(self._copy)
        ar.addWidget(self._btn_copy)
        if is_user:
            self._btn_edit = self._action_btn("edit", "Duzenle")
            self._btn_edit.clicked.connect(self._start_edit)
            ar.addWidget(self._btn_edit)
        else:
            b_sp = self._action_btn("speak", "Sesli oku")
            b_sp.clicked.connect(lambda: self.speak_requested.emit(self._text))
            ar.addWidget(b_sp)
            ar.addStretch()
        col.addWidget(self._actions)

        outer.addLayout(col, 0 if is_user else 1)
        if not is_user:
            outer.addSpacing(24)

    def _action_btn(self, kind: str, tip: str) -> QPushButton:
        btn = QPushButton()
        btn.setIcon(action_icon(kind, th.get("text_muted")))
        btn.setIconSize(QSize(16, 16))
        btn.setFixedSize(QSize(30, 28))
        btn.setToolTip(tip)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(
            f"QPushButton{{background:transparent; border:none; border-radius:8px;}}"
            f"QPushButton:hover{{background:{th.get('surface3')};}}"
            f"QPushButton:pressed{{background:{th.get('border2')};}}"
        )
        return btn

    def set_actions_visible(self, on: bool):
        self._actions.setVisible(on)

    def _copy(self):
        QApplication.clipboard().setText(self._text)
        self._btn_copy.setIcon(action_icon("check", th.get("accent")))
        self._btn_copy.setToolTip("Kopyalandi")
        QTimer.singleShot(1500, lambda: (
            self._btn_copy.setIcon(action_icon("copy", th.get("text_muted"))),
            self._btn_copy.setToolTip("Kopyala"),
        ))

    # ── Düzenleme ─────────────────────────────────────────────────────────────
    def _start_edit(self):
        self._editor.setPlainText(self._text)
        lines = max(2, min(10, self._text.count("\n") + 1 + len(self._text) // 70))
        self._editor.setFixedHeight(22 * lines + 24)
        self._txt_lbl.hide()
        self._actions.hide()
        self._editor_box.show()
        self._editor.setFocus()
        cur = self._editor.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        self._editor.setTextCursor(cur)

    def _cancel_edit(self):
        self._editor_box.hide()
        self._txt_lbl.show()
        self._actions.show()

    def _submit_edit(self):
        new = self._editor.toPlainText().strip()
        if not new:
            return
        self._cancel_edit()
        self.edit_submitted.emit(self, new)

    def keyPressEvent(self, e):
        if self._editor_box.isVisible():
            if e.key() == Qt.Key_Escape:
                self._cancel_edit()
                return
        super().keyPressEvent(e)

    def update_text(self, text: str):
        if self._role != "user":
            text = clean_ai_text(text)
        self._text = text
        self._txt_lbl.setText(text)


# ── Sohbet Görünümü ───────────────────────────────────────────────────────────
class ChatView(QScrollArea):
    edit_submitted  = Signal(object, str)
    speak_requested = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setStyleSheet("QScrollArea{background:transparent; border:none;}")

        self._container = QWidget()
        self._container.setStyleSheet("background:transparent;")
        self._layout = QVBoxLayout(self._container)
        self._layout.setAlignment(Qt.AlignTop)
        self._layout.setSpacing(6)
        self._layout.setContentsMargins(0, 16, 0, 16)
        self._layout.addStretch()
        self.setWidget(self._container)
        self._streaming = None
        self._pending_text = None
        self._flush_timer = None
        self._scroll_timer = QTimer(self)
        self._scroll_timer.setSingleShot(True)
        self._scroll_timer.timeout.connect(
            lambda: self.verticalScrollBar().setValue(self.verticalScrollBar().maximum()))

    ai_name = "Göktürk"   # Projebot sekmesinde "Projebot"

    def _wire(self, b: "ChatBubble"):
        if getattr(b, "_name_lbl", None) is not None:
            b._name_lbl.setText(self.ai_name)
        b.edit_submitted.connect(self.edit_submitted)
        b.speak_requested.connect(self.speak_requested)

    def add_bubble(self, role: str, text: str, msg_id=None) -> "ChatBubble":
        b = ChatBubble(role, text)
        b.msg_id = msg_id
        self._wire(b)
        self._layout.insertWidget(self._layout.count() - 1, b)
        self._scroll_bottom()
        return b

    def add_artifact_card(self, name: str, kind: str, on_open):
        """Cevabın altında Claude'daki gibi tıklanabilir artifact kartı."""
        from artifact_panel import TYPE_LABEL
        card = QPushButton()
        card.setCursor(Qt.PointingHandCursor)
        card.setFixedWidth(340)
        card.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; border-radius:16px; "
            f"min-height:56px; max-height:56px; padding:0; text-align:left;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')};}}")
        hl = QHBoxLayout(card)
        hl.setContentsMargins(12, 0, 14, 0)
        hl.setSpacing(12)
        ic = QLabel("</>" if kind not in ("markdown", "svg") else ("¶" if kind == "markdown" else "◇"))
        ic.setFixedSize(36, 36)
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet(f"background:{th.get('accent_glow')}; color:{th.get('accent')}; border-radius:10px; "
                         f"font-size:13px; font-weight:700;")
        col = QVBoxLayout()
        col.setSpacing(1)
        t = QLabel(name)
        t.setStyleSheet(f"background:transparent; color:{th.get('text')}; font-size:13px; font-weight:600;")
        sub = QLabel(f"{TYPE_LABEL.get(kind, 'Kod')} · Açmak için tıkla")
        sub.setStyleSheet(f"background:transparent; color:{th.get('text_muted')}; font-size:11px;")
        col.addWidget(t)
        col.addWidget(sub)
        for w in (ic, t, sub):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
        hl.addWidget(ic)
        hl.addLayout(col, 1)
        card.clicked.connect(on_open)
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(52, 0, 0, 6)
        rl.addWidget(card)
        rl.addStretch()
        self._layout.insertWidget(self._layout.count() - 1, row)
        self._scroll_bottom()

    def add_streaming_bubble(self):
        bubble = ChatBubble("assistant", "")
        bubble.set_actions_visible(False)
        self._wire(bubble)
        self._streaming = bubble
        self._layout.insertWidget(self._layout.count() - 1, bubble)
        self._scroll_bottom()

    def update_streaming_bubble(self, text: str):
        """Akan cevabı her token'da değil, en fazla saniyede ~16 kez çizer (takılmayı önler)."""
        if not self._streaming:
            return
        self._pending_text = text
        if self._flush_timer is None:
            self._flush_timer = QTimer(self)
            self._flush_timer.setSingleShot(True)
            self._flush_timer.timeout.connect(self._flush_stream)
        if not self._flush_timer.isActive():
            self._flush_timer.start(60)

    def _flush_stream(self):
        text = self._pending_text
        self._pending_text = None
        if self._streaming is None or text is None:
            return
        shown = clean_ai_text(text)
        self._streaming.update_text(shown if shown else "Düşünüyor...")
        self._scroll_bottom()

    def finalize_streaming_bubble(self, text: str, msg_id=None):
        self._pending_text = None
        if self._flush_timer is not None:
            self._flush_timer.stop()
        if self._streaming:
            b = self._streaming
            b.update_text(text)
            b.msg_id = msg_id
            b.set_actions_visible(True)
            self._streaming = None
            self._scroll_bottom()
            return b

    def remove_from(self, bubble: "ChatBubble"):
        """Bu balonu ve altındaki tüm balonları kaldırır."""
        idx = self._layout.indexOf(bubble)
        if idx < 0:
            return
        while self._layout.count() - 1 > idx:
            item = self._layout.takeAt(idx)
            w = item.widget()
            if w:
                if w is self._streaming:
                    self._streaming = None
                w.deleteLater()

    def clear(self):
        self._streaming = None
        while self._layout.count() > 1:
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _scroll_bottom(self):
        if not self._scroll_timer.isActive():
            self._scroll_timer.start(40)


# ── Onay Diyaloğu ─────────────────────────────────────────────────────────────
class ApprovalDialog(QDialog):
    def __init__(self, title: str, description: str, code: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(640, 420)
        self.setStyleSheet(f"background:{th.get('background')}; color:{th.get('text')};")

        lay = QVBoxLayout(self)
        lay.setSpacing(14)
        lay.setContentsMargins(24, 24, 24, 24)

        lbl = QLabel(description)
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color:{th.get('text_dim')}; font-size:13px;")
        lay.addWidget(lbl)

        code_box = QTextEdit()
        code_box.setPlainText(code)
        code_box.setReadOnly(True)
        code_box.setStyleSheet(
            f"background:{th.get('surface2')}; color:{th.get('info')};"
            f"border:1px solid {th.get('border2')}; border-radius:10px; "
            f"font-family:'Cascadia Code','Consolas',monospace; font-size:12px;"
            f"padding:12px;"
        )
        lay.addWidget(code_box)

        btns = QHBoxLayout()
        btn_no = QPushButton("Reddet")
        btn_ok = QPushButton("Onayla ve Uygula")
        btn_ok.setObjectName("primary")
        btn_ok.clicked.connect(self.accept)
        btn_no.clicked.connect(self.reject)
        btns.addStretch()
        btns.addWidget(btn_no)
        btns.addWidget(btn_ok)
        lay.addLayout(btns)


# ── App Lab Kartı ─────────────────────────────────────────────────────────────
class AppLabCard(QFrame):
    run_requested = Signal(str)

    def __init__(self, name: str, path: str, description: str, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.NoFrame)
        self.setStyleSheet(
            f"QFrame{{background:{th.get('surface2')}; "
            f"border:1px solid {th.get('border')}; "
            f"border-radius:14px; padding:4px;}}"
            f"QFrame:hover{{border-color:{th.get('border2')};"
            f"background:{th.get('surface3')};}}"
        )

        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 12, 12, 12)
        col = QVBoxLayout()
        col.setSpacing(2)
        lbl_name = QLabel(name)
        lbl_name.setStyleSheet(
            f"font-weight:700; color:{th.get('text')}; font-size:13px;"
        )
        lbl_desc = QLabel(description)
        lbl_desc.setStyleSheet(
            f"color:{th.get('text_dim')}; font-size:11px;"
        )
        col.addWidget(lbl_name)
        col.addWidget(lbl_desc)
        lay.addLayout(col)
        lay.addStretch()

        btn = QPushButton("Calistir")
        btn.setObjectName("primary")
        btn.setFixedSize(QSize(90, 34))
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(lambda: self.run_requested.emit(path))
        lay.addWidget(btn)


# ── İkonlar ───────────────────────────────────────────────────────────────────
def mic_icon(color: str, size: int = 64):
    """Vektörel mikrofon ikonu (emoji/font gerektirmez)."""
    from PySide6.QtGui import QPixmap, QIcon, QPen
    from PySide6.QtCore import QRectF
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    s = size / 64.0
    # kapsül gövde
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(QRectF(24 * s, 8 * s, 16 * s, 30 * s), 8 * s, 8 * s)
    # kavis + ayak
    pen = QPen(c, 4 * s)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(16 * s, 18 * s, 32 * s, 30 * s), 200 * 16, 140 * 16)
    p.drawLine(int(32 * s), int(48 * s), int(32 * s), int(56 * s))
    p.drawLine(int(24 * s), int(56 * s), int(40 * s), int(56 * s))
    p.end()
    return QIcon(pm)


def send_icon(logo_path: str, fallback_color: str, size: int = 64):
    """Göktürk logosu (C) — logo dosyası yoksa vektörel C çizer."""
    import os
    from PySide6.QtGui import QPixmap, QIcon, QPen
    from PySide6.QtCore import QRectF
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.SmoothPixmapTransform)
    if logo_path and os.path.isfile(logo_path):
        src = QPixmap(logo_path).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        # yuvarlak maske
        path = QPainterPath()
        path.addEllipse(QRectF(0, 0, size, size))
        p.setClipPath(path)
        p.drawPixmap((size - src.width()) // 2, (size - src.height()) // 2, src)
    else:
        pen = QPen(QColor(fallback_color), size * 0.14)
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        m = size * 0.22
        p.drawArc(QRectF(m, m, size - 2 * m, size - 2 * m), 45 * 16, 270 * 16)
    p.end()
    return QIcon(pm)


def speaker_icon(color: str, on: bool = True, size: int = 64):
    """Vektörel hoparlör ikonu (açıkken ses dalgalarıyla)."""
    from PySide6.QtGui import QPixmap, QIcon, QPen, QPolygonF
    from PySide6.QtCore import QRectF, QPointF
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    s = size / 64.0
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawPolygon(QPolygonF([QPointF(10 * s, 24 * s), QPointF(22 * s, 24 * s), QPointF(36 * s, 12 * s),
                             QPointF(36 * s, 52 * s), QPointF(22 * s, 40 * s), QPointF(10 * s, 40 * s)]))
    pen = QPen(c, 4 * s)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    if on:
        p.drawArc(QRectF(30 * s, 22 * s, 16 * s, 20 * s), -60 * 16, 120 * 16)
        p.drawArc(QRectF(30 * s, 14 * s, 26 * s, 36 * s), -60 * 16, 120 * 16)
    else:
        p.drawLine(int(44 * s), int(26 * s), int(56 * s), int(38 * s))
        p.drawLine(int(56 * s), int(26 * s), int(44 * s), int(38 * s))
    p.end()
    return QIcon(pm)
