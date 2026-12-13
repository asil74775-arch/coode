# artifact_panel.py — Artifact paneli (Claude'daki gibi: sohbetin sağında açılır)
# Cevaptaki tam sayfa HTML, SVG, uzun kod ya da belge burada önizlenir; Kod görünümüne geçilir,
# kopyalanır, indirilir. Eski artifact'ler listeden açılır.

import os
import json
import re
import html as _html

from PySide6.QtCore    import Qt, Signal, QPoint
from PySide6.QtGui     import QFont, QGuiApplication
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QPlainTextEdit, QStackedWidget, QFrame, QMenu,
)
import theme as th
from config import OUTPUTS_DIR

EXT = {"html": ".html", "svg": ".svg", "python": ".py", "markdown": ".md", "javascript": ".js",
       "css": ".css", "json": ".json", "text": ".txt"}
LANG = {"py": "python", "python": "python", "html": "html", "htm": "html", "svg": "svg", "md": "markdown",
        "markdown": "markdown", "js": "javascript", "javascript": "javascript", "css": "css", "json": "json"}
TYPE_LABEL = {"html": "Sayfa", "svg": "Görsel", "markdown": "Belge", "python": "Python", "javascript": "JavaScript",
              "css": "CSS", "json": "JSON", "text": "Metin"}

_BLOCK = re.compile(r"```([A-Za-z0-9_+-]*)[^\n]*\n(.*?)```", re.S)


def extract(text: str) -> list[dict]:
    """Cevaptaki artifact olmaya değer blokları bul: HTML/SVG her zaman, kod ve belge 15+ satırsa."""
    out = []
    for m in _BLOCK.finditer(text or ""):
        lang = LANG.get(m.group(1).lower(), "")
        body = m.group(2).rstrip()
        lines = body.count("\n") + 1
        if lang == "html" and ("<" in body and lines >= 3):
            pass
        elif lang == "svg" and "<svg" in body:
            pass
        elif lang and lines >= 15:
            pass
        else:
            continue
        out.append({"name": _title(lang, body), "type": lang, "content": body})
    return out


def strip_blocks(text: str) -> str:
    """Artifact'e dönüşen kod bloklarını sohbet balonundan çıkar (kart onların yerini alır)."""
    keep = {a["content"] for a in extract(text)}

    def rep(m):
        return "" if m.group(2).rstrip() in keep else m.group(0)
    return re.sub(r"\n{3,}", "\n\n", _BLOCK.sub(rep, text or "")).strip()


def _title(lang: str, body: str) -> str:
    if lang == "html":
        m = re.search(r"<title>(.*?)</title>", body, re.S | re.I) or re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S | re.I)
        if m:
            t = re.sub(r"<[^>]+>", "", m.group(1)).strip()
            if t:
                return t[:48]
        return "Sayfa"
    if lang == "markdown":
        m = re.search(r"^#+\s*(.+)$", body, re.M)
        if m:
            return m.group(1).strip()[:48]
        return "Belge"
    if lang == "svg":
        return "Görsel"
    m = re.search(r"^\s*(?:def|class|function)\s+([A-Za-z_][A-Za-z0-9_]*)", body, re.M)
    return (m.group(1) if m else TYPE_LABEL.get(lang, "Kod")) + EXT.get(lang, "")


class ArtifactPanel(QWidget):
    """Sohbetin sağında açılan artifact görüntüleyici."""
    close_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("artifact_panel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._artifacts: list[dict] = []
        self._idx = -1
        self._view = "preview"
        self._build_ui()
        self._load_saved()
        if self._artifacts:
            self.open_index(len(self._artifacts) - 1)
        else:
            self._show_empty()

    # ── Arayüz ────────────────────────────────────────────────────────────────
    def _build_ui(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        head = QFrame()
        head.setObjectName("art_head")
        hl = QHBoxLayout(head)
        hl.setContentsMargins(14, 10, 10, 10)
        hl.setSpacing(8)
        tcol = QVBoxLayout()
        tcol.setSpacing(1)
        self._title = QLabel("Artifact")
        self._sub = QLabel("")
        tcol.addWidget(self._title)
        tcol.addWidget(self._sub)
        self._list_btn = QPushButton()
        self._list_btn.setCursor(Qt.PointingHandCursor)
        self._list_btn.setToolTip("Tüm artifact'ler")
        self._list_btn.clicked.connect(self._list_menu)
        lw = QWidget()
        lw.setLayout(tcol)
        lw.setAttribute(Qt.WA_TransparentForMouseEvents)
        lb = QHBoxLayout(self._list_btn)
        lb.setContentsMargins(10, 0, 10, 0)
        lb.addWidget(lw, 1)
        self._chev = QLabel("▾")
        self._chev.setAttribute(Qt.WA_TransparentForMouseEvents)
        lb.addWidget(self._chev)
        hl.addWidget(self._list_btn, 1)

        # Önizleme | Kod geçişi
        seg = QFrame()
        seg.setObjectName("art_seg")
        sl = QHBoxLayout(seg)
        sl.setContentsMargins(3, 3, 3, 3)
        sl.setSpacing(2)
        self._b_prev = QPushButton("Önizleme")
        self._b_code = QPushButton("Kod")
        for b, v in ((self._b_prev, "preview"), (self._b_code, "code")):
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda _=False, v=v: self.set_view(v))
            sl.addWidget(b)
        self._seg = seg
        hl.addWidget(seg)

        self._b_copy = self._icon_btn("Kopyala", self._copy)
        self._b_save = self._icon_btn("İndir", self._save)
        self._b_close = self._icon_btn("×", self.close_requested.emit, tip="Kapat")
        for b in (self._b_copy, self._b_save, self._b_close):
            hl.addWidget(b)
        lay.addWidget(head)
        self._head = head

        self._stack = QStackedWidget()
        # Tarayıcı motoru ağırdır: ilk önizlemede yüklenir (açılışı yavaşlatmaz)
        self._web = QWidget()
        self._web_ready = False
        self._code = QPlainTextEdit()
        self._code.setLineWrapMode(QPlainTextEdit.NoWrap)
        f = QFont("JetBrains Mono")
        f.setStyleHint(QFont.Monospace)
        f.setPointSize(10)
        self._code.setFont(f)
        self._code.textChanged.connect(self._on_edit)
        self._empty = QLabel("Henüz artifact yok.\n\nGöktürk'ten bir sayfa, oyun, SVG görsel ya da uzun bir kod\n"
                             "istediğinde burada açılır.")
        self._empty.setAlignment(Qt.AlignCenter)
        self._stack.addWidget(self._web)
        self._stack.addWidget(self._code)
        self._stack.addWidget(self._empty)
        lay.addWidget(self._stack, 1)
        self.refresh_theme()

    def _icon_btn(self, text, slot, tip=None):
        b = QPushButton(text)
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(tip or text)
        b.clicked.connect(slot)
        return b

    def refresh_theme(self):
        a, s1, s2, s3 = th.get("accent"), th.get("surface"), th.get("surface2"), th.get("surface3")
        tx, dim, mut, b1, b2 = th.get("text"), th.get("text_dim"), th.get("text_muted"), th.get("border"), th.get("border2")
        self.setStyleSheet(
            f"QWidget#artifact_panel{{background:{s1}; border:1px solid {b1}; border-radius:18px;}}"
            f"QFrame#art_head{{background:transparent; border:none; border-bottom:1px solid {b1};}}"
            f"QFrame#art_seg{{background:{s2}; border:1px solid {b2}; border-radius:14px;}}"
            f"QLabel{{background:transparent; border:none;}}")
        self._title.setStyleSheet(f"color:{tx}; font-size:13px; font-weight:700;")
        self._sub.setStyleSheet(f"color:{mut}; font-size:10px;")
        self._chev.setStyleSheet(f"color:{dim}; font-size:11px;")
        self._list_btn.setStyleSheet(
            f"QPushButton{{background:transparent; border:1px solid transparent; border-radius:12px; "
            f"min-height:40px; max-height:40px; padding:0; text-align:left;}}"
            f"QPushButton:hover{{background:{s2}; border-color:{b2};}}")
        btn = (f"QPushButton{{background:transparent; border:1px solid {b2}; border-radius:14px; min-height:18px; "
               f"padding:6px 12px; color:{dim}; font-size:12px;}}"
               f"QPushButton:hover{{background:{s3}; color:{tx};}}")
        for b in (self._b_copy, self._b_save):
            b.setStyleSheet(btn)
        self._b_close.setStyleSheet(btn.replace("padding:6px 12px", "padding:4px 11px").replace("font-size:12px", "font-size:16px"))
        self._code.setStyleSheet(
            f"QPlainTextEdit{{background:{s2}; color:{tx}; border:none; padding:12px; "
            f"selection-background-color:{th.get('accent_glow')};}}")
        self._empty.setStyleSheet(f"color:{mut}; font-size:13px; background:{s1}; border-bottom-left-radius:18px;"
                                  f"border-bottom-right-radius:18px;")
        self._paint_seg()

    def _paint_seg(self):
        on = (f"QPushButton{{background:{th.get('accent_glow')}; color:{th.get('accent')}; border:none; "
              f"border-radius:11px; padding:5px 12px; min-height:16px; font-size:12px; font-weight:600;}}")
        off = (f"QPushButton{{background:transparent; color:{th.get('text_dim')}; border:none; border-radius:11px; "
               f"padding:5px 12px; min-height:16px; font-size:12px;}}"
               f"QPushButton:hover{{color:{th.get('text')};}}")
        self._b_prev.setStyleSheet(on if self._view == "preview" else off)
        self._b_code.setStyleSheet(on if self._view == "code" else off)

    # ── Görünüm ───────────────────────────────────────────────────────────────
    def set_view(self, v: str):
        if self._idx < 0:
            return
        self._view = v
        self._paint_seg()
        if v == "preview":
            if self.isVisible():
                self._render()
            else:
                self._dirty = True   # panel açılınca çizilir
            self._stack.setCurrentWidget(self._web)
        else:
            self._stack.setCurrentWidget(self._code)

    def _show_empty(self):
        self._title.setText("Artifact")
        self._sub.setText("Boş")
        self._stack.setCurrentWidget(self._empty)
        for b in (self._b_copy, self._b_save, self._seg):
            b.setEnabled(False)

    def _previewable(self, t: str) -> bool:
        return t in ("html", "svg", "markdown")

    def open_index(self, i: int):
        if not (0 <= i < len(self._artifacts)):
            return
        self._idx = i
        a = self._artifacts[i]
        for b in (self._b_copy, self._b_save, self._seg):
            b.setEnabled(True)
        self._title.setText(a["name"])
        self._sub.setText(f"{TYPE_LABEL.get(a['type'], 'Kod')} · {a['content'].count(chr(10)) + 1} satır"
                          + (f" · {i + 1}/{len(self._artifacts)}" if len(self._artifacts) > 1 else ""))
        self._code.blockSignals(True)
        self._code.setPlainText(a["content"])
        self._code.blockSignals(False)
        self._b_prev.setEnabled(True)
        self.set_view("preview")

    def showEvent(self, e):
        super().showEvent(e)
        if getattr(self, "_dirty", False) and self._view == "preview":
            self._dirty = False
            self._render()
            self._stack.setCurrentWidget(self._web)

    def _ensure_web(self):
        if self._web_ready:
            return
        self._web_ready = True
        old = self._web
        try:
            from PySide6.QtWebEngineWidgets import QWebEngineView
            self._web = QWebEngineView()
        except Exception:
            self._web = QLabel("Önizleme için QtWebEngine gerekli.")
            self._web.setAlignment(Qt.AlignCenter)
        i = self._stack.indexOf(old)
        self._stack.insertWidget(i, self._web)
        self._stack.removeWidget(old)
        old.deleteLater()

    def _render(self):
        if self._idx < 0:
            return
        self._ensure_web()
        if not hasattr(self._web, "setHtml"):
            return
        a = self._artifacts[self._idx]
        t, c = a["type"], a["content"]
        dark = th.get("mode") != "light"
        bg, fg = (th.get("surface2"), th.get("text"))
        if t == "html":
            self._web.setHtml(c)
        elif t == "svg":
            self._web.setHtml(f"<html><body style='margin:0;display:grid;place-items:center;min-height:100vh;"
                              f"background:{bg}'>{c}</body></html>")
        elif t == "markdown":
            try:
                import markdown
                body = markdown.markdown(c, extensions=["fenced_code", "tables"])
            except Exception:
                body = f"<pre>{_html.escape(c)}</pre>"
            self._web.setHtml(
                f"<html><head><meta charset='utf-8'><style>body{{font-family:Inter,Segoe UI,sans-serif;max-width:760px;"
                f"margin:0 auto;padding:28px 32px;line-height:1.6;background:{bg};color:{fg}}}"
                f"pre,code{{font-family:'JetBrains Mono',Consolas,monospace;background:rgba(127,127,127,.14);"
                f"border-radius:8px}}pre{{padding:12px;overflow:auto}}code{{padding:1px 4px}}"
                f"table{{border-collapse:collapse}}td,th{{border:1px solid rgba(127,127,127,.35);padding:6px 10px}}"
                f"a{{color:{th.get('accent')}}}</style></head><body>{body}</body></html>")
        else:
            # Kod: satır numaralı, okunur görünüm
            rows = "".join(f"<tr><td class=n>{n}</td><td>{_html.escape(l) or '&nbsp;'}</td></tr>"
                           for n, l in enumerate(c.split("\n"), 1))
            self._web.setHtml(
                f"<html><head><meta charset='utf-8'><style>body{{margin:0;background:{bg};color:{fg};"
                f"font:13px/1.55 'JetBrains Mono',Consolas,monospace}}table{{border-collapse:collapse;margin:10px 0}}"
                f"td{{white-space:pre;padding:0 12px}}td.n{{color:{th.get('text_muted')};text-align:right;"
                f"user-select:none;opacity:.7}}</style></head><body><table>{rows}</table></body></html>")
        _ = dark

    def _on_edit(self):
        if self._idx >= 0:
            self._artifacts[self._idx]["content"] = self._code.toPlainText()
            self._save_all()

    # ── Eylemler ──────────────────────────────────────────────────────────────
    def add_artifact(self, name: str, type_: str, content: str) -> int:
        """Yeni artifact ekle ve aç. Aynı içerik zaten varsa onu açar."""
        for i, a in enumerate(self._artifacts):
            if a["content"] == content:
                self.open_index(i)
                return i
        self._artifacts.append({"name": name, "type": type_, "content": content})
        self._artifacts = self._artifacts[-60:]
        self._save_all()
        self.open_index(len(self._artifacts) - 1)
        return len(self._artifacts) - 1

    def _copy(self):
        if self._idx >= 0:
            QGuiApplication.clipboard().setText(self._artifacts[self._idx]["content"])
            self._b_copy.setText("Kopyalandı")
            from PySide6.QtCore import QTimer
            QTimer.singleShot(1400, lambda: self._b_copy.setText("Kopyala"))

    def _save(self):
        if self._idx < 0:
            return
        a = self._artifacts[self._idx]
        safe = re.sub(r"[^\w.-]+", "_", a["name"]).strip("_") or "artifact"
        if not os.path.splitext(safe)[1]:
            safe += EXT.get(a["type"], ".txt")
        path, _ = QFileDialog.getSaveFileName(self, "İndir", os.path.join(os.path.expanduser("~"), "Downloads", safe))
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(a["content"])

    def _list_menu(self):
        if not self._artifacts:
            return
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu{{background:{th.get('surface')}; color:{th.get('text')}; border:1px solid {th.get('border2')}; "
            f"border-radius:16px; padding:6px;}}"
            f"QMenu::item{{padding:8px 22px 8px 12px; border-radius:10px;}}"
            f"QMenu::item:selected{{background:{th.get('accent_glow')};}}")
        for i in range(len(self._artifacts) - 1, max(-1, len(self._artifacts) - 21), -1):
            a = self._artifacts[i]
            act = menu.addAction(f"{a['name']}  ·  {TYPE_LABEL.get(a['type'], 'Kod')}")
            act.setCheckable(True)
            act.setChecked(i == self._idx)
            act.triggered.connect(lambda _=False, i=i: self.open_index(i))
        menu.addSeparator()
        menu.addAction("Bu artifact'i sil").triggered.connect(self._delete_current)
        menu.exec(self._list_btn.mapToGlobal(QPoint(0, self._list_btn.height() + 4)))

    def _delete_current(self):
        if self._idx < 0:
            return
        del self._artifacts[self._idx]
        self._save_all()
        if self._artifacts:
            self.open_index(min(self._idx, len(self._artifacts) - 1))
        else:
            self._idx = -1
            self._show_empty()

    # ── Kalıcılık ─────────────────────────────────────────────────────────────
    def _path(self):
        return os.path.join(OUTPUTS_DIR, "artifacts.json")

    def _save_all(self):
        try:
            os.makedirs(OUTPUTS_DIR, exist_ok=True)
            with open(self._path(), "w", encoding="utf-8") as f:
                json.dump(self._artifacts, f, ensure_ascii=False, indent=1)
        except Exception as e:
            print("[artifact]", e)

    def _load_saved(self):
        try:
            with open(self._path(), encoding="utf-8") as f:
                data = json.load(f)
            self._artifacts = [a for a in data if isinstance(a, dict) and a.get("content")]
        except Exception:
            self._artifacts = []
