# fx.py — küçük görsel efektler: Apple tarzı imleç, imleç ışıltısı, kayan sekme vurgusu
from PySide6.QtCore import Qt, QPointF, QRect, QRectF, QTimer, QPropertyAnimation, QEasingCurve, QObject, QEvent
from PySide6.QtGui import (QPainter, QPainterPath, QPen, QColor, QPixmap, QCursor, QRadialGradient, QGuiApplication)
from PySide6.QtWidgets import QWidget, QFrame

import theme as th


# ── Apple tarzı ok imleci ─────────────────────────────────────────────────────
def _arrow_path(s: float) -> QPainterPath:
    p = QPainterPath()
    pts = [(0, 0), (0, 16.2), (3.9, 12.5), (6.6, 18.6), (9.2, 17.5), (6.6, 11.6), (11.8, 11.6)]
    p.moveTo(pts[0][0] * s, pts[0][1] * s)
    for x, y in pts[1:]:
        p.lineTo(x * s, y * s)
    p.closeSubpath()
    return p


def mac_cursor(color: str | None = None) -> QCursor:
    """Chrome'daki Claude imleci gibi: vurgu renginde dolu ok, beyaz kenar, hafif parıltı."""
    scr = QGuiApplication.primaryScreen()
    dpr = max(1.0, scr.devicePixelRatio() if scr else 1.0)
    size = 34
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    col = QColor(color or th.get("accent") or "#ef4444")
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(5, 4)
    path = _arrow_path(1.15)
    # renkli yumuşak parıltı
    for w, a in ((9, 26), (6, 40)):
        g = QColor(col)
        g.setAlpha(a)
        p.setPen(QPen(g, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
    # beyaz kenar + vurgu rengi gövde
    p.setPen(QPen(QColor("#ffffff"), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(col)
    p.drawPath(path)
    p.end()
    return QCursor(pm, 5, 4)


# ── İmlecin etrafında büyülü ışıltı ──────────────────────────────────────────
class CursorGlow(QWidget):
    """Pencerenin üstünde, tıklamaları geçiren saydam katman. İmlecin etrafını vurgu rengiyle aydınlatır."""
    R = 150

    def __init__(self, host: QWidget):
        super().__init__(host)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.NoFocus)
        self._pos = None
        self._alpha = 0.0
        self._host = host
        host.installEventFilter(self)
        self.setGeometry(host.rect())
        self._t = QTimer(self)
        self._t.timeout.connect(self._tick)
        self._t.start(16)
        self.raise_()
        self.show()

    def eventFilter(self, obj, ev):
        if obj is self._host and ev.type() == QEvent.Resize:
            self.setGeometry(self._host.rect())
            self.raise_()
        return False

    def _rect_at(self, pos):
        r = self.R
        return QRect(int(pos.x() - r), int(pos.y() - r), 2 * r + 2, 2 * r + 2)

    def _tick(self):
        if not self._host.isActiveWindow() and self._alpha <= 0:
            return
        g = QCursor.pos()
        local = self.mapFromGlobal(g)
        inside = self.rect().contains(local) and self._host.isActiveWindow()
        target = 1.0 if inside else 0.0
        old = self._pos
        lp = QPointF(local)
        moved = old is None or abs(lp.x() - old.x()) + abs(lp.y() - old.y()) > 0.5
        if not moved and abs(self._alpha - target) < 0.01:
            return
        self._alpha += (target - self._alpha) * 0.18
        if abs(self._alpha - target) < 0.01:
            self._alpha = target
        if inside or old is None:
            # yumuşak takip: ışık imleci biraz geriden izler
            self._pos = lp if old is None else QPointF(old.x() + (lp.x() - old.x()) * 0.35, old.y() + (lp.y() - old.y()) * 0.35)
        if old is not None:
            self.update(self._rect_at(old))
        if self._pos is not None:
            self.update(self._rect_at(self._pos))
        if self.parent() and self.parent().children()[-1] is not self:
            self.raise_()

    def paintEvent(self, e):
        if self._pos is None or self._alpha <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = QColor(th.get("accent"))
        light = th.get("mode") == "light"
        grad = QRadialGradient(self._pos, self.R)
        a = self._alpha * (14 if light else 20)
        for stop, k in ((0.0, 1.0), (0.35, 0.55), (0.7, 0.18), (1.0, 0.0)):
            cc = QColor(c)
            cc.setAlpha(int(a * k))
            grad.setColorAt(stop, cc)
        p.setPen(Qt.NoPen)
        p.setBrush(grad)
        p.drawEllipse(self._pos, self.R, self.R)
        # ortada küçük parıltı
        core = QRadialGradient(self._pos, 26)
        w = QColor(255, 255, 255, int(self._alpha * (40 if light else 26)))
        core.setColorAt(0, w)
        w2 = QColor(w)
        w2.setAlpha(0)
        core.setColorAt(1, w2)
        p.setBrush(core)
        p.drawEllipse(self._pos, 26, 26)
        p.end()


# ── Kayan sekme: seçili kutu akar, fareyle gezerken vurgu kutusu fareyi izler ─
class SlideSeg(QObject):
    """Bir QFrame içindeki düğmeler için Kloro tarzı akan seçim ve fareyi izleyen vurgu."""

    def __init__(self, frame: QFrame, buttons: list):
        super().__init__(frame)
        self._f = frame
        self._btns = buttons
        self._hov = QFrame(frame)
        self._hov.setObjectName("seg_hover")
        self._thumb = QFrame(frame)
        self._thumb.setObjectName("seg_thumb")
        for w in (self._hov, self._thumb):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
            w.lower()
        self._hov.hide()
        self._cur = None
        self._hcur = None
        self._anim_t = QPropertyAnimation(self._thumb, b"geometry", self)
        self._anim_t.setDuration(420)
        self._anim_t.setEasingCurve(QEasingCurve.OutBack)
        self._anim_h = QPropertyAnimation(self._hov, b"geometry", self)
        self._anim_h.setDuration(260)
        self._anim_h.setEasingCurve(QEasingCurve.OutCubic)
        frame.installEventFilter(self)
        for b in buttons:
            b.installEventFilter(self)
            b.setMouseTracking(True)
        frame.setMouseTracking(True)
        self.restyle()

    def restyle(self):
        self._thumb.setStyleSheet(f"QFrame#seg_thumb{{background:{th.get('accent_glow')}; "
                                  f"border:1px solid {th.get('accent_dim')}; border-radius:13px;}}")
        self._hov.setStyleSheet(f"QFrame#seg_hover{{background:{th.get('surface3')}; border-radius:13px;}}")

    def _geo(self, b):
        return b.geometry()

    def select(self, b, animate=True):
        if b is None:
            return
        g = self._geo(b)
        if self._cur is None or not animate or not self._thumb.isVisible() or self._thumb.width() < 4:
            self._anim_t.stop()
            self._thumb.setGeometry(g)
        else:
            self._anim_t.stop()
            self._anim_t.setStartValue(self._thumb.geometry())
            self._anim_t.setEndValue(g)
            self._anim_t.start()
        self._cur = b
        self._thumb.show()
        self._thumb.lower()

    def _hover_to(self, b):
        g = self._geo(b)
        if not self._hov.isVisible():
            self._anim_h.stop()
            self._hov.setGeometry(g)
            self._hov.show()
        elif b is not self._hcur:
            self._anim_h.stop()
            self._anim_h.setStartValue(self._hov.geometry())
            self._anim_h.setEndValue(g)
            self._anim_h.start()
        self._hcur = b
        self._hov.lower()

    def eventFilter(self, obj, ev):
        t = ev.type()
        if obj in self._btns and t == QEvent.Enter:
            self._hover_to(obj)
        elif obj in self._btns and t == QEvent.MouseMove and not ev.buttons():
            # kutu fareyle birlikte gelir
            x = obj.x() + ev.position().x()
            w = obj.width()
            left = max(3, min(self._f.width() - 3 - w, int(x - w / 2)))
            self._anim_h.stop()
            self._anim_h.setDuration(110)
            self._anim_h.setStartValue(self._hov.geometry())
            self._anim_h.setEndValue(QRect(left, obj.y(), w, obj.height()))
            self._anim_h.start()
            self._hov.show()
            self._hcur = obj
        elif obj is self._f and t == QEvent.Leave:
            self._hov.hide()
            self._hcur = None
        elif obj is self._f and t in (QEvent.Resize, QEvent.Show, QEvent.LayoutRequest):
            QTimer.singleShot(0, lambda: self.select(self._cur, animate=False))
        return False


# ── Türk bayrağı (resmi oranlar: 3:2, ay ve yıldız) ──────────────────────────
class TurkFlag(QWidget):
    """Küçük Türk bayrağı. Oranlar Türk Bayrağı Kanunu'na göre (G = yükseklik)."""

    def __init__(self, height=54, parent=None):
        super().__init__(parent)
        self.setFixedSize(int(height * 1.5), height)
        self.setToolTip("Türkiye")

    def paintEvent(self, e):
        import math
        from PySide6.QtGui import QPolygonF
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        G = float(self.height())
        r = QRectF(0, 0, self.width(), G)
        clip = QPainterPath()
        clip.addRoundedRect(r, 7, 7)
        p.setClipPath(clip)
        p.fillRect(r, QColor("#E30A17"))
        cy = G / 2
        # ay: dış daire merkezi 1/2 G, çapı 1/2 G; iç daire merkezi 1/16 G sağda, çapı 2/5 G
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#ffffff"))
        p.drawEllipse(QPointF(0.5 * G, cy), 0.25 * G, 0.25 * G)
        p.setBrush(QColor("#E30A17"))
        p.drawEllipse(QPointF(0.5625 * G, cy), 0.2 * G, 0.2 * G)
        # yıldız: çevrel çember çapı 1/4 G, bir ucu gönder tarafına bakar
        sx, R = 0.7292 * G, 0.125 * G
        rin = R * 0.381966
        pts = []
        for i in range(10):
            ang = math.pi + i * math.pi / 5
            rad = R if i % 2 == 0 else rin
            pts.append(QPointF(sx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        p.setBrush(QColor("#ffffff"))
        p.drawPolygon(QPolygonF(pts))
        # hafif cam parıltısı ve kenar
        g = QRadialGradient(QPointF(G * 0.3, G * 0.05), G * 1.1)
        g.setColorAt(0, QColor(255, 255, 255, 46))
        g.setColorAt(1, QColor(255, 255, 255, 0))
        p.setBrush(g)
        p.drawRect(r)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 40), 1))
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 7, 7)
        p.end()
