# main.py — Göktürk masaüstü uygulaması v3
# Sekmeler: Sohbet · Artifact · Araştırma · Dosya · App Lab · gloWeb · Ayarlar

import sys
import argparse
import threading
from PySide6.QtCore    import Qt, QSize, QTimer, QPoint, QThread, Signal
from PySide6.QtGui     import QPixmap, QFont
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget,
    QHBoxLayout, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem,
    QTabWidget, QTextEdit, QSplitter, QFrame,
    QScrollArea, QMenu, QInputDialog, QMessageBox, QSizePolicy,
)

import theme as th
import memory as mem
from config   import APP_NAME, APP_VERSION, BASE_DIR
from widgets  import TelemetryBar, ChatView, ChatBubble, AppLabCard, ApprovalDialog
from onboarding     import OnboardingScreen
import dialogs
from tour           import TourOverlay
from radar          import RadarMap, RadarWorker, FlightDetailDialog, RadarFullDialog
from telemetry      import TelemetryWorker
from llm            import build_messages, GenerateWorker, load_local
from sandbox        import run_code, run_app, list_apps
from artifact_panel import ArtifactPanel
from file_reader    import FileReaderPanel
from settings_panel import SettingsPanel


def _parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--no-model", action="store_true")
    return p.parse_args()


# ── Sol Panel ──────────────────────────────────────────────────────────────────
class SessionRow(QWidget):
    """Sohbet listesi satırı: ad + üzerine gelince görünen sil düğmesi."""

    def __init__(self, name: str, on_delete, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, False)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 4, 0)
        lay.setSpacing(4)
        self._lbl = QLabel()
        self._lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self._lbl.setStyleSheet(f"background:transparent; color:{th.get('text_dim')}; font-size:12px;")
        self._full = name
        lay.addWidget(self._lbl, 1)
        self._del = QPushButton()
        self._del.setCursor(Qt.PointingHandCursor)
        self._del.setToolTip("Sohbeti sil")
        self._del.setFixedSize(26, 26)
        self._del.setIcon(_trash_icon(th.get("text_muted")))
        self._del.setStyleSheet(
            f"QPushButton{{background:transparent; border:none; border-radius:9px; padding:0; min-height:26px;}}"
            f"QPushButton:hover{{background:{th.get('accent_glow')};}}")
        self._del.clicked.connect(on_delete)
        self._del.setVisible(False)
        lay.addWidget(self._del)

    def resizeEvent(self, e):
        w = self.width() - 50
        self._lbl.setText(self._lbl.fontMetrics().elidedText(self._full, Qt.ElideRight, max(40, w)))
        super().resizeEvent(e)

    def enterEvent(self, e):
        self._del.setVisible(True)
        self._lbl.setStyleSheet(f"background:transparent; color:{th.get('text')}; font-size:12px;")
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._del.setVisible(False)
        self._lbl.setStyleSheet(f"background:transparent; color:{th.get('text_dim')}; font-size:12px;")
        super().leaveEvent(e)


def _trash_icon(color: str, size: int = 32):
    from PySide6.QtGui import QPixmap, QIcon, QPen, QPainter, QColor
    from PySide6.QtCore import QRectF, QPointF
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    k = size / 24.0
    pen = QPen(QColor(color), 1.8 * k)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.drawLine(QPointF(5 * k, 7 * k), QPointF(19 * k, 7 * k))
    p.drawLine(QPointF(10 * k, 4.5 * k), QPointF(14 * k, 4.5 * k))
    p.drawRoundedRect(QRectF(7 * k, 7 * k, 10 * k, 12.5 * k), 2 * k, 2 * k)
    p.drawLine(QPointF(10.5 * k, 10.5 * k), QPointF(10.5 * k, 16 * k))
    p.drawLine(QPointF(13.5 * k, 10.5 * k), QPointF(13.5 * k, 16 * k))
    p.end()
    return QIcon(pm)


class LeftPanel(QWidget):
    def __init__(self, user_name: str, main_win, parent=None):
        super().__init__(parent)
        self.setObjectName("left_panel")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedWidth(232)
        self._main = main_win
        self._apply_style()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 18, 14, 14)
        lay.setSpacing(0)

        # ── Logo + başlık ─────────────────────────────────────────────────────
        logo_row = QHBoxLayout()
        logo_row.setSpacing(10)
        import os
        self._logo_lbl = QLabel()
        self._update_logo()
        self._logo_lbl.setFixedSize(30, 30)
        self._logo_lbl.setStyleSheet("background:transparent; border:none;")
        logo_row.addWidget(self._logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title_lbl = QLabel("GÖKTÜRK")
        title_lbl.setStyleSheet(
            f"color:{th.get('text')}; font-size:14px; font-weight:800; "
            f"letter-spacing:3px; background:transparent;"
        )
        ver_lbl = QLabel(f"v{APP_VERSION}")
        ver_lbl.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; "
            f"letter-spacing:1px; background:transparent;"
        )
        from fx import TurkFlag
        name_row = QHBoxLayout()
        name_row.setSpacing(8)
        name_row.addWidget(title_lbl)
        self.flag = TurkFlag(14)              # Göktürk yazısının sağında küçük bayrak
        name_row.addWidget(self.flag, 0, Qt.AlignVCenter)
        name_row.addStretch()
        title_col.addLayout(name_row)
        title_col.addWidget(ver_lbl)
        logo_row.addLayout(title_col)
        logo_row.addStretch()
        lay.addLayout(logo_row)
        lay.addSpacing(16)
        # Sohbet | Projebot geçişi (ChatTabsContainer buraya yerleştirir)
        self._mode_slot = QVBoxLayout()
        self._mode_slot.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(self._mode_slot)
        lay.addSpacing(16)

        # ── Navigasyon butonları ──────────────────────────────────────────────
        def _nav_btn(label, icon_txt, slot):
            btn = QPushButton(f"  {icon_txt}  {label}")
            btn.setStyleSheet(
                f"QPushButton{{background:transparent; color:{th.get('text_dim')}; "
                f"border:none; border-radius:10px; padding:9px 12px; "
                f"font-size:12px; font-weight:500; text-align:left;}}"
                f"QPushButton:hover{{background:{th.get('surface3')}; color:{th.get('text')};}}"
            )
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(slot)
            return btn

        lay.addWidget(_nav_btn("Artifact",  "◈", lambda: main_win._show_panel("artifact")))
        lay.addWidget(_nav_btn("Dosyalar",  "◉", lambda: main_win._show_panel("files")))
        lay.addWidget(_nav_btn("Sohbet",    "◇", lambda: main_win._show_panel("chat")))
        lay.addSpacing(16)

        # ── Ayırıcı ──────────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{th.get('border')}; border:none;")
        lay.addWidget(sep)
        lay.addSpacing(12)

        # ── Yeni sohbet ───────────────────────────────────────────────────────
        new_btn = QPushButton("+  Yeni Sohbet")
        self._new_btn = new_btn
        new_btn.setFixedHeight(38)
        new_btn.setStyleSheet(
            f"QPushButton{{background:{th.get('accent')}; color:{th.get('accent_text')}; "
            f"border:none; border-radius:12px; font-size:12px; font-weight:700;}}"
            f"QPushButton:hover{{background:{th.get('accent_dim')};}}"
        )
        new_btn.setCursor(Qt.PointingHandCursor)
        new_btn.clicked.connect(main_win._new_session)
        lay.addWidget(new_btn)
        lay.addSpacing(16)

        # ── Projeler (yalnızca Projebot sekmesinde) ───────────────────────────
        self._proj_lbl = QLabel("PROJELER")
        self._proj_lbl.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; font-weight:700; "
            f"letter-spacing:1.5px; background:transparent;"
        )
        lay.addWidget(self._proj_lbl)
        lay.addSpacing(4)
        self._proj_list = QListWidget()
        self._proj_list.setMaximumHeight(170)
        self._proj_list.setMinimumHeight(0)
        self._proj_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._proj_list.setStyleSheet(
            f"QListWidget{{background:transparent; border:none; outline:none;}}"
            f"QListWidget::item{{color:{th.get('text')}; padding:8px 10px; border-radius:14px; margin:1px 0;"
            f"background:{th.get('surface2')};}}"
            f"QListWidget::item:hover{{background:{th.get('surface3')};}}"
            f"QListWidget::item:selected{{background:{th.get('accent_glow')}; color:{th.get('accent')};}}"
        )
        self._proj_list.itemClicked.connect(self._open_project)
        self._proj_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self._proj_list.customContextMenuRequested.connect(self._project_ctx_menu)
        lay.addWidget(self._proj_list)
        self._proj_gap = QWidget()
        self._proj_gap.setFixedHeight(12)
        lay.addWidget(self._proj_gap)

        # ── Oturum listesi ────────────────────────────────────────────────────
        sec_lbl = QLabel("SOHBETLER")
        self._sec_lbl = sec_lbl
        sec_lbl.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; font-weight:700; "
            f"letter-spacing:1.5px; background:transparent;"
        )
        sec_row = QHBoxLayout()
        sec_row.setContentsMargins(0, 0, 0, 0)
        sec_row.addWidget(sec_lbl)
        sec_row.addStretch()
        self._clear_btn = QPushButton("Tümünü sil")
        self._clear_btn.setCursor(Qt.PointingHandCursor)
        self._clear_btn.setToolTip("Bu sekmedeki bütün sohbetleri sil")
        self._clear_btn.setStyleSheet(
            f"QPushButton{{background:transparent; border:none; padding:0 2px; min-height:14px; "
            f"color:{th.get('text_muted')}; font-size:10px;}}"
            f"QPushButton:hover{{color:{th.get('error')};}}")
        self._clear_btn.clicked.connect(self._delete_all_sessions)
        sec_row.addWidget(self._clear_btn)
        lay.addLayout(sec_row)
        lay.addSpacing(4)

        self._session_list = QListWidget()
        self._session_list.setStyleSheet(
            f"QListWidget{{background:transparent; border:none; outline:none;}}"
            f"QListWidget::item{{color:{th.get('text_dim')}; padding:8px 10px; "
            f"border-radius:10px; margin:1px 0;}}"
            f"QListWidget::item:hover{{background:{th.get('surface3')}; color:{th.get('text')};}}"
            f"QListWidget::item:selected{{background:{th.get('surface3')}; color:{th.get('accent')};}}"
        )
        self._session_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self._session_list.itemClicked.connect(self._on_session_click)
        self._session_list.setContextMenuPolicy(Qt.CustomContextMenu)
        self._session_list.customContextMenuRequested.connect(self._session_ctx_menu)
        # alttaki profil her zaman tam görünsün: liste gerekirse küçülür
        self._session_list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self._session_list.setMinimumHeight(0)
        lay.addWidget(self._session_list, stretch=1)
        lay.addSpacing(10)

        # ── Sistem (sağda küçük Türk bayrağı) ─────────────────────────────────
        from fx import TurkFlag
        tel_row = QHBoxLayout()
        tel_row.setContentsMargins(0, 0, 0, 0)
        sec_tel = QLabel("SİSTEM")
        sec_tel.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; font-weight:700; "
            f"letter-spacing:1.5px; background:transparent;"
        )
        tel_row.addWidget(sec_tel)
        tel_row.addStretch()
        lay.addLayout(tel_row)
        lay.addSpacing(6)
        self.telemetry_bar = TelemetryBar()
        lay.addWidget(self.telemetry_bar)
        lay.addSpacing(8)

        # ── Kullanıcı: tıklayınca hesap menüsü ───────────────────────────────
        self._user_name = user_name
        self._user_btn = QPushButton()
        self._user_btn.setCursor(Qt.PointingHandCursor)
        self._user_btn.setFixedHeight(46)
        self._user_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._user_btn.clicked.connect(self._account_menu)
        ub = QHBoxLayout(self._user_btn)
        from PySide6.QtWidgets import QLayout
        ub.setSizeConstraint(QLayout.SetNoConstraint)   # iç düzen yüksekliği 22'ye ezmesin
        ub.setContentsMargins(8, 0, 10, 0)
        ub.setSpacing(10)
        self._avatar = QLabel()
        self._avatar.setFixedSize(28, 28)
        self._avatar.setAlignment(Qt.AlignCenter)
        self._uname = QLabel()
        self._dots = QLabel("⋯")
        for x in (self._avatar, self._uname, self._dots):
            x.setAttribute(Qt.WA_TransparentForMouseEvents)
        ub.addWidget(self._avatar)
        ub.addWidget(self._uname, 1)
        ub.addWidget(self._dots)
        self._paint_user_btn()
        lay.addWidget(self._user_btn)

        self.refresh_sessions()

    def _paint_user_btn(self):
        n = (self._user_name or "Kullanıcı").strip()
        self._avatar.setText(n[:1].upper())
        self._avatar.setStyleSheet(f"background:{th.get('accent')}; color:{th.get('accent_text')}; border-radius:14px; "
                                   f"font-size:13px; font-weight:700; padding:0; margin:0;")
        self._uname.setText(n)
        self._uname.setStyleSheet(f"background:transparent; color:{th.get('text')}; font-size:12px; font-weight:600; padding:0;")
        self._dots.setStyleSheet(f"background:transparent; color:{th.get('text_dim')}; font-size:18px;")
        self._user_btn.setToolTip("Hesap menüsü")
        self._user_btn.setStyleSheet(
            f"QPushButton{{text-align:left; background:transparent; border:1px solid transparent; border-radius:14px; "
            f"padding:0 10px; min-height:44px; max-height:44px; color:{th.get('text')}; font-size:12px; font-weight:600;}}"
            f"QPushButton:hover{{background:{th.get('surface2')}; border-color:{th.get('border2')};}}")

    def _account_menu(self):
        m = self._main
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu{{background:{th.get('surface')}; color:{th.get('text')}; border:1px solid {th.get('border2')}; "
            f"border-radius:18px; padding:8px;}}"
            f"QMenu::item{{padding:9px 28px 9px 14px; border-radius:12px;}}"
            f"QMenu::item:selected{{background:{th.get('accent_glow')};}}"
            f"QMenu::item:disabled{{color:{th.get('text_muted')};}}"
            f"QMenu::separator{{height:1px; background:{th.get('border')}; margin:6px 10px;}}"
            f"QMenu::indicator{{width:12px; left:4px;}}")
        hdr = menu.addAction(self._user_name or "Kullanıcı")
        hdr.setEnabled(False)
        a = menu.addAction("Ayarlar")
        a.setShortcut("Ctrl+,")
        a.triggered.connect(lambda: m._show_panel("settings"))
        menu.addAction("Kullanım").triggered.connect(m._show_usage)

        renk = menu.addMenu("Renk")
        renk.setStyleSheet(menu.styleSheet())
        cur = th.get("accent_name", "yesil")
        for k, ad in th.ACCENT_NAMES.items():
            x = renk.addAction(ad)
            x.setCheckable(True)
            x.setChecked(k == cur)
            x.triggered.connect(lambda _=False, k=k: (th.set_accent(k), m._apply_theme()))
        renk.addSeparator()
        for mode, ad in (("dark", "Gece"), ("light", "Gündüz")):
            x = renk.addAction(ad)
            x.setCheckable(True)
            x.setChecked(th.get("mode") == mode)
            x.triggered.connect(lambda _=False, mode=mode: (th.set_mode(mode), m._apply_theme()))

        dil = menu.addMenu("Dil")
        dil.setStyleSheet(menu.styleSheet())
        t = dil.addAction("Türkçe")
        t.setCheckable(True)
        t.setChecked(True)
        e = dil.addAction("English (yakında)")
        e.setEnabled(False)

        yardim = menu.addMenu("Yardım")
        yardim.setStyleSheet(menu.styleSheet())
        yardim.addAction("Komutlar").triggered.connect(lambda: m._cmd("/yardim"))
        yardim.addAction("Beceriler").triggered.connect(lambda: m._cmd("/skills"))
        yardim.addAction(f"Göktürk {__import__('config').APP_VERSION} hakkında").triggered.connect(m._about)

        menu.addAction("Geri bildirim gönder").triggered.connect(
            lambda: __import__("webbrowser").open(f"https://github.com/{__import__('config').GITHUB_REPO}/issues/new"))
        menu.addSeparator()
        menu.addAction("Güncellemeleri denetle").triggered.connect(lambda: m._check_updates(manual=True))
        menu.addAction("Becerileri yönet").triggered.connect(m._skills_dialog)
        menu.addAction("Telefon uygulamasını edin").triggered.connect(
            lambda: __import__("webbrowser").open(f"https://github.com/{__import__('config').GITHUB_REPO}/releases"))
        menu.addAction("API anahtarlarını al").triggered.connect(
            lambda: __import__("webbrowser").open("https://console.groq.com/keys"))
        menu.addSeparator()
        menu.addAction("Oturumu kapat").triggered.connect(m._logout)
        menu.exec(self._user_btn.mapToGlobal(QPoint(0, -menu.sizeHint().height() - 6)))

    def add_mode_switch(self, w: QWidget):
        self._mode_slot.addWidget(w)

    def _apply_style(self):
        # Seçicili stil: sadece panelin kendisine uygulanır, çocuklara çerçeve basmaz
        self.setStyleSheet(
            f"QWidget#left_panel{{background:{th.get('surface')}; "
            f"border:1px solid {th.get('border')}; border-radius:18px;}}"
            f"QLabel{{background:transparent; border:none;}}"
        )

    def _update_logo(self):
        import os
        path = th.logo_path()
        if os.path.isfile(path):
            pix = QPixmap(path).scaled(30, 30, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self._logo_lbl.setPixmap(pix)

    def refresh_theme(self):
        self._apply_style()
        self._update_logo()
        self.telemetry_bar.refresh_theme()

    def refresh_sessions(self):
        self._session_list.clear()
        cont = getattr(self._main, "_chat_container", None)
        mode = getattr(cont, "mode", "sohbet")
        self._new_btn.setText("+  Yeni Sohbet")
        self._refresh_projects(mode == "projebot")
        for s in mem.list_sessions():
            if mode_of(s["session"]) != mode:
                continue
            custom  = mem.get_session_name(s["session"])
            name    = custom if custom != s["session"] else (s.get("preview") or "Sohbet")
            name    = name.replace("\n", " ")
            item    = QListWidgetItem("")
            item.setToolTip(name)
            item.setData(Qt.UserRole, s["session"])
            self._session_list.addItem(item)
            row = SessionRow(name, lambda _=False, it=item, sid=s["session"]: self._delete_session(it, sid))
            item.setSizeHint(QSize(0, 36))
            self._session_list.setItemWidget(item, row)

    def _refresh_projects(self, visible: bool):
        for w in (self._proj_lbl, self._proj_list, self._proj_gap):
            w.setVisible(visible)
        if not visible:
            return
        self._proj_list.clear()
        items = mem.list_projects()
        if not items:
            it = QListWidgetItem("Henüz proje yok. Bota \"projelere ekle\" de.")
            it.setFlags(Qt.NoItemFlags)
            self._proj_list.addItem(it)
        for d in items:
            name = d.get("ad", "Proje")
            it = QListWidgetItem(name[:24] + ("…" if len(name) > 24 else ""))
            it.setToolTip(f"{name}\n{d.get('yarisma', '')}\n{d.get('ozet', '')}".strip())
            it.setData(Qt.UserRole, name)
            self._proj_list.addItem(it)
        h = min(170, max(44, self._proj_list.count() * 38 + 6))
        self._proj_list.setFixedHeight(h)

    def _project(self, name: str) -> dict:
        return next((d for d in mem.list_projects() if d.get("ad") == name), {})

    def _open_project(self, item):
        name = item.data(Qt.UserRole)
        if not name:
            return
        d = self._project(name)
        from PySide6.QtWidgets import QDialog, QTextBrowser, QDialogButtonBox
        import projects as pr
        dlg = QDialog(self)
        dlg.setWindowTitle(name)
        dlg.resize(560, 520)
        v = QVBoxLayout(dlg)
        view = QTextBrowser()
        view.setOpenExternalLinks(True)
        view.setMarkdown(pr.as_markdown(d))
        view.setStyleSheet(f"QTextBrowser{{background:{th.get('surface')}; border:1px solid {th.get('border')}; "
                           f"border-radius:16px; padding:12px; font-size:13px;}}")
        v.addWidget(view)
        row = QHBoxLayout()
        b_cont = QPushButton("Sohbette devam et")
        b_cont.setObjectName("primary")
        b_copy = QPushButton("Kopyala")
        b_del  = QPushButton("Sil")
        b_del.setObjectName("danger")
        b_close = QPushButton("Kapat")
        for b in (b_cont, b_copy, b_del):
            row.addWidget(b)
        row.addStretch()
        row.addWidget(b_close)
        v.addLayout(row)
        b_close.clicked.connect(dlg.accept)
        b_copy.clicked.connect(lambda: QApplication.clipboard().setText(pr.as_markdown(d)))
        def _cont():
            dlg.accept()
            cont = self._main._chat_container
            cont.set_mode("projebot")
            panel = cont.current_panel()
            panel._input.setText(f"\"{name}\" projemle devam edelim.")
            panel._input.setFocus()
        b_cont.clicked.connect(_cont)
        def _del():
            mem.delete_project(name)
            dlg.accept()
            self.refresh_sessions()
        b_del.clicked.connect(_del)
        dialogs.present(dlg)

    def _project_ctx_menu(self, pos):
        item = self._proj_list.itemAt(pos)
        if not item or not item.data(Qt.UserRole):
            return
        m = QMenu(self)
        a_open = m.addAction("Aç")
        a_del = m.addAction("Sil")
        act = m.exec(self._proj_list.mapToGlobal(pos))
        if act == a_open:
            self._open_project(item)
        elif act == a_del:
            mem.delete_project(item.data(Qt.UserRole))
            self.refresh_sessions()

    def _on_session_click(self, item):
        self._main._load_session(item.data(Qt.UserRole))

    def _session_ctx_menu(self, pos):
        item = self._session_list.itemAt(pos)
        if not item:
            return
        sid = item.data(Qt.UserRole)
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu{{background:{th.get('surface')}; color:{th.get('text')}; "
            f"border:1px solid {th.get('border')}; border-radius:8px; padding:4px;}}"
            f"QMenu::item{{padding:6px 20px; border-radius:4px;}}"
            f"QMenu::item:selected{{background:{th.get('border')};}}"
        )
        act_rename = menu.addAction("Yeniden Adlandır")
        act_delete = menu.addAction("Sil")
        act = menu.exec(self._session_list.mapToGlobal(pos))
        if act == act_rename:
            self._rename_session(item, sid)
        elif act == act_delete:
            self._delete_session(item, sid)

    def _rename_session(self, item, sid):
        name, ok = dialogs.get_text(self, "Yeniden adlandır", "Sohbetin yeni adı:", text=item.toolTip(), ok="Kaydet")
        if ok and name.strip():
            mem.rename_session(sid, name.strip())
            self.refresh_sessions()

    def _delete_session(self, item, sid):
        if dialogs.ask(self, "Sohbeti sil", f"“{item.toolTip()[:60]}” silinsin mi? Bu geri alınamaz.", yes="Sil", danger=True):
            mem.delete_session(sid)
            # Açık sekmede bu sohbet varsa yeni sohbete geç
            cont = getattr(self._main, "_chat_container", None)
            try:
                p = cont.current_panel() if cont else None
                if p is not None and getattr(p, "_session", None) == sid:
                    self._main._new_session()
            except Exception:
                pass
            self.refresh_sessions()

    def _delete_all_sessions(self):
        cont = getattr(self._main, "_chat_container", None)
        mode = getattr(cont, "mode", "sohbet")
        ids = [s["session"] for s in mem.list_sessions() if mode_of(s["session"]) == mode]
        if not ids:
            return
        if not dialogs.ask(self, "Sohbetleri sil", f"Bu sekmedeki {len(ids)} sohbetin hepsi silinsin mi? Bu geri alınamaz.",
                           yes="Hepsini sil", danger=True):
            return
        for sid in ids:
            mem.delete_session(sid)
        try:
            self._main._new_session()
        except Exception:
            pass
        self.refresh_sessions()

    def _on_flight_click(self, flight):
        dialogs.present(FlightDetailDialog(flight, self))

    def _expand_radar(self):
        dlg = RadarFullDialog(self._radar_lat, self._radar_lon, self._radar_data, self)
        dialogs.present(dlg)


def mode_of(session_id: str) -> str:
    """Oturum kimliğinden sekme: pb… Projebot, kd… Kod, diğerleri Sohbet."""
    s = session_id or ""
    return "projebot" if s.startswith("pb") else "kod" if s.startswith("kd") else "sohbet"


class CtxPopup(QFrame):
    """Bağlam penceresi ayrıntısı: halka + bölüm bölüm token tablosu."""
    COLORS = ("text_muted", "accent", "warning", "success", "info", "accent_dim")

    def __init__(self, owner, d: dict, win: int, auto: bool, esik: int, model: str):
        super().__init__(owner, Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self._owner = owner
        self._d, self._win = d, win
        box = QFrame(self)
        box.setObjectName("ctxbox")
        box.setStyleSheet(f"QFrame#ctxbox{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; "
                          f"border-radius:18px;}} QLabel{{background:transparent; border:none;}}")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(box)
        lay = QVBoxLayout(box)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        total = d["total"]
        pct = total * 100 / win if win else 0
        head = QLabel(f"Bağlam kullanımı · %{pct:.0f}")
        head.setStyleSheet(f"color:{th.get('text')}; font-size:14px; font-weight:700;")
        sub = QLabel(f"{model + ' · ' if model else ''}~{total:,} / {win:,} token".replace(",", "."))
        sub.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        lay.addWidget(head)
        lay.addWidget(sub)
        self._bar = QWidget()
        self._bar.setFixedHeight(12)
        self._bar.paintEvent = self._paint_bar
        lay.addWidget(self._bar)
        grid = QVBoxLayout()
        grid.setSpacing(6)
        rows = [(n, v, th.get(self.COLORS[i % len(self.COLORS)]) or th.get("accent")) for i, (n, v) in enumerate(d["parts"])]
        self._rows = rows
        free = max(0, win - total)
        buf = int(win * (100 - esik) / 100) if auto else 0
        extra = [("Boş alan", max(0, free - buf), th.get("border2"))]
        if auto:
            extra.append(("Sıkıştırma payı", min(buf, free), th.get("surface3")))
        for name, val, col in rows + extra:
            r = QHBoxLayout()
            r.setSpacing(8)
            dot = QLabel()
            dot.setFixedSize(10, 10)
            dot.setStyleSheet(f"background:{col}; border-radius:5px;")
            nm = QLabel(name)
            nm.setStyleSheet(f"color:{th.get('text_dim')}; font-size:12px;")
            pc = QLabel(f"{val:,}".replace(",", ".") + f"  ·  %{(val * 100 / win if win else 0):.1f}")
            pc.setStyleSheet(f"color:{th.get('text')}; font-size:12px; font-family:'JetBrains Mono','Consolas',monospace;")
            r.addWidget(dot)
            r.addWidget(nm, 1)
            r.addWidget(pc)
            grid.addLayout(r)
        lay.addLayout(grid)
        note = QLabel(f"{d['count']} mesaj · Sıkıştırılmış: {'evet' if d['compacted'] else 'hayır'} · "
                      f"Otomatik sıkıştırma: {'açık' if auto else 'kapalı'}")
        note.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        lay.addWidget(note)
        btn = QPushButton("Şimdi sıkıştır")
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(f"QPushButton{{background:{th.get('accent')}; color:{th.get('accent_text')}; border:none; "
                          f"border-radius:12px; padding:8px 14px; font-size:12px; font-weight:700;}}"
                          f"QPushButton:hover{{background:{th.get('accent_dim')};}}")
        btn.clicked.connect(lambda: (self.close(), owner._compact("")))
        btn.setEnabled(d["count"] > 2)
        lay.addWidget(btn)
        self.setFixedWidth(370)

    def _paint_bar(self, e):
        from PySide6.QtGui import QPainter, QColor, QPainterPath
        from PySide6.QtCore import QRectF
        w = self._bar
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(0, 0, w.width(), w.height())
        clip = QPainterPath()
        clip.addRoundedRect(r, 6, 6)
        p.setClipPath(clip)
        p.fillRect(r, QColor(th.get("border2")))
        x = 0.0
        for _, v, col in self._rows:
            ww = w.width() * v / self._win if self._win else 0
            if ww > 0:
                p.fillRect(QRectF(x, 0, ww + 0.5, w.height()), QColor(col))
                x += ww
        p.end()

    def popup_at(self, anchor):
        self.adjustSize()
        g = anchor.mapToGlobal(QPoint(anchor.width(), 0))
        x = g.x() - self.width()
        y = g.y() - self.sizeHint().height() - 8
        if y < 10:
            y = anchor.mapToGlobal(QPoint(0, anchor.height())).y() + 8
        self.move(max(10, x), y)
        self.show()


class CtxRing(QPushButton):
    """Bağlam penceresi: ortada yüzde, etrafında doluluk halkası."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pct = 0
        self.setFixedSize(QSize(48, 48))
        self.setCursor(Qt.PointingHandCursor)

    def set_pct(self, pct: int):
        self._pct = max(0, min(100, int(pct)))
        self.update()

    def paintEvent(self, e):
        from PySide6.QtGui import QPainter, QPen, QColor, QFont
        from PySide6.QtCore import QRectF
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(3, 3, self.width() - 6, self.height() - 6)
        p.setPen(QPen(QColor(th.get("border2")), 1))
        p.setBrush(QColor(th.get("surface2")))
        p.drawEllipse(r)
        ring = r.adjusted(5, 5, -5, -5)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(th.get("border2")), 3.2, Qt.SolidLine, Qt.RoundCap))
        p.drawEllipse(ring)
        col = th.get("error") if self._pct >= 90 else th.get("warning") if self._pct >= 70 else th.get("accent")
        if self._pct > 0:
            p.setPen(QPen(QColor(col), 3.2, Qt.SolidLine, Qt.RoundCap))
            p.drawArc(ring, 90 * 16, -int(max(2, self._pct) * 3.6 * 16))
        f = QFont(self.font())
        f.setPixelSize(10)
        f.setBold(True)
        p.setFont(f)
        p.setPen(QColor(th.get("text_dim") if self.underMouse() is False else th.get("text")))
        p.drawText(r, Qt.AlignCenter, f"%{self._pct}")
        p.end()


def context_mod():
    import context
    return context


COMMANDS = [
    ("/yardim", "Komutları ve becerileri gösterir"),
    ("/yeni", "Yeni sohbet açar"),
    ("/temizle", "Bu sohbeti temizler"),
    ("/compact", "Konuşmayı özetleyip bağlamı küçültür (/compact <odak>)"),
    ("/autocompact", "Otomatik sıkıştırma: aç, kapat ya da eşik (/autocompact 70)"),
    ("/baglam", "Bağlam penceresinin doluluğunu gösterir"),
    ("/model", "Model seçer (/model yerel)"),
    ("/skill", "Beceri: oluştur, yükle <adres>, sil <ad>"),
    ("/skills", "Kayıtlı becerileri listeler"),
    ("/ara", "İnternette arar (/ara <sorgu>)"),
    ("/dosya", "Dosya ekler, model okur"),
    ("/tema", "Gece / gündüz"),
    ("/renk", "Vurgu rengi (/renk mavi)"),
    ("/kullanim", "Kullanım bilgisi"),
    ("/guncelle", "GitHub'da yeni sürüm var mı bakar"),
    ("/disa-aktar", "Sohbeti markdown olarak kaydeder"),
    ("/klasor", "Göktürk Kod çalışma klasörünü değiştirir"),
    ("/ayarlar", "Ayarları açar"),
]


def kod_root() -> str:
    import os
    root = mem.get_pref("kod_root") or os.path.join(os.path.expanduser("~"), "Göktürk Projeler")
    os.makedirs(root, exist_ok=True)
    return root


# ── Sohbet Paneli ─────────────────────────────────────────────────────────────
class ChatPanel(QWidget):
    def __init__(self, user_name: str, main_win, mode: str = "sohbet", parent=None):
        super().__init__(parent)
        self._mode    = mode if mode in ("projebot", "kod") else "sohbet"
        self._main    = main_win
        self._user    = user_name
        self._session = ""
        self._worker  = None
        self._stream_buf = ""

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._chat_view = ChatView()
        self._chat_view.ai_name = "Projebot" if self._mode == "projebot" else "Göktürk"
        self._chat_view.edit_submitted.connect(self._on_edit)
        self._chat_view.speak_requested.connect(self._speak_text)
        lay.addWidget(self._chat_view, stretch=1)

        self._stream_bubble_widget = None

        # ── Girdi alanı ───────────────────────────────────────────────────────
        input_wrapper = QWidget()
        input_wrapper.setStyleSheet("background:transparent;")
        ilay = QVBoxLayout(input_wrapper)
        ilay.setContentsMargins(24, 8, 24, 10)
        ilay.setSpacing(8)

        # Ek çipleri (eklenen dosyalar)
        self._attachments = []
        self._chips = QHBoxLayout()
        self._chips.setSpacing(6)
        self._chips.addStretch()
        ilay.addLayout(self._chips)

        # Input satırı
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self._attach_btn = QPushButton("+")
        self._attach_btn.setFixedSize(QSize(48, 48))
        self._attach_btn.setCursor(Qt.PointingHandCursor)
        self._attach_btn.setToolTip("Dosya ekle (/dosya)")
        self._attach_btn.clicked.connect(self._attach_files)
        input_row.addWidget(self._attach_btn)

        self._input = QLineEdit()
        self._input.setPlaceholderText(
            {"projebot": "Projebot'a proje fikrini anlat...",
             "kod": "Ne kodlayalım? Örn: hesap makinesi yaz ve çalıştır"}.get(self._mode, "Göktürk'e bir şey yaz..."))
        if self._mode == "kod":
            ilay.addLayout(self._build_kod_bar())
        self._input.setFixedHeight(48)
        self._input.setStyleSheet(
            f"QLineEdit{{background:{th.get('surface2')}; color:{th.get('text')}; "
            f"border:1px solid {th.get('border2')}; border-radius:24px; "
            f"padding:0px 22px; font-size:13px;}}"
            f"QLineEdit:focus{{border:1px solid {th.get('accent')};}}"
        )
        self._input.returnPressed.connect(self._send)
        self._setup_completer()
        input_row.addWidget(self._input)

        # Model seçici: anlık model değiştirme
        self._model_btn = QPushButton()
        self._model_btn.setFixedHeight(48)
        self._model_btn.setCursor(Qt.PointingHandCursor)
        self._model_btn.setToolTip("Modeli değiştir")
        self._model_btn.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; "
            f"border-radius:24px; padding:0 16px; color:{th.get('text_dim')}; font-size:12px;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')}; color:{th.get('text')};}}"
            f"QPushButton::menu-indicator{{image:none; width:0;}}"
        )
        self._model_btn.clicked.connect(self._pick_model)
        input_row.addWidget(self._model_btn)
        self.paint_model_btn()

        # Bağlam penceresi göstergesi
        self._ctx_btn = CtxRing()
        self._ctx_btn.clicked.connect(self._show_ctx_popup)
        input_row.addWidget(self._ctx_btn)

        from widgets import mic_icon, send_icon
        self._voice_btn = QPushButton()
        self._voice_btn.setFixedSize(QSize(48, 48))
        self._voice_btn.setToolTip("Sesle yaz (Windows dikte)")
        self._voice_btn.setCursor(Qt.PointingHandCursor)
        self._voice_btn.setIcon(mic_icon(th.get("text_dim")))
        self._voice_btn.setIconSize(QSize(22, 22))
        self._voice_btn.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; "
            f"border-radius:24px;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')};}}"
        )
        self._voice_btn.clicked.connect(self._toggle_voice)
        input_row.addWidget(self._voice_btn)

        from widgets import speaker_icon
        self._speak_btn = QPushButton()
        self._speak_btn.setFixedSize(QSize(48, 48))
        self._speak_btn.setCursor(Qt.PointingHandCursor)
        self._speak_btn.setIconSize(QSize(22, 22))
        self._speak_btn.clicked.connect(self._toggle_speak)
        self._paint_speak()
        input_row.addWidget(self._speak_btn)

        self._send_btn = QPushButton()
        self._send_btn.setFixedSize(QSize(48, 48))
        self._send_btn.setToolTip("Gonder (Enter)")
        self._send_btn.setCursor(Qt.PointingHandCursor)
        self._send_btn.setIcon(send_icon(th.logo_path(), th.get("accent_text")))
        self._send_btn.setIconSize(QSize(46, 46))
        self._send_btn.setStyleSheet(
            f"QPushButton{{background:transparent; border:1px solid {th.get('border2')}; border-radius:24px;}}"
            f"QPushButton:hover{{border:1px solid {th.get('accent')};}}"
            f"QPushButton:disabled{{border:1px dashed {th.get('text_muted')};}}"
        )
        self._send_btn.clicked.connect(self._send)
        input_row.addWidget(self._send_btn)

        ilay.addLayout(input_row)

        disclaimer = QLabel("Göktürk bir yapay zekadır. Hatali olabilir.")
        disclaimer.setAlignment(Qt.AlignCenter)
        disclaimer.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:10px; background:transparent;"
        )
        ilay.addWidget(disclaimer)
        lay.addWidget(input_wrapper)
        self._style_controls()
        self._skill_create = False

    def set_session(self, session_id: str):
        self._session = session_id

    def load_history(self):
        from context import display_text
        self._chat_view.clear()
        for msg in mem.get_history_rows(self._session):
            self._chat_view.add_bubble(msg["role"], display_text(msg["content"]), msg["id"])
        if context_mod().compaction(self._session).get("summary"):
            self._notice("*Bu sohbetin eski kısmı sıkıştırıldı; model özetini ve sonraki mesajları görüyor.*")
        self._paint_ctx()

    def insert_message(self, text: str):
        self._input.setText(text)
        self._send()

    def _send(self):
        text = self._input.text().strip()
        if (not text and not self._attachments) or self._worker:
            return
        self._input.clear()
        self._skill_create = False
        shown = None
        if text.startswith("/") and not self._attachments:
            shown = text
            text = self._run_command(text)
            if not text:
                return
        if self._attachments:
            from context import attach_block
            text = (text or "Bu dosyalara bak.") + "\n\n" + "\n\n".join(attach_block(n, c) for n, c in self._attachments)
            self._clear_attachments()
        self._send_text(text, shown)

    def _send_text(self, text: str, shown: str | None = None):
        from context import display_text, attach_block
        if shown:   # komutla üretilen istem: ekranda komutu göster, modele istemi gönder
            text = shown + "\n\n" + attach_block("komut", text)
        mid = mem.save_message(self._session, "user", text)
        self._chat_view.add_bubble("user", display_text(text), mid)

        self._stream_buf = ""
        self._agent_steps = []
        self._send_btn.setEnabled(False)
        self._chat_view.add_streaming_bubble()

        from llm import (active_option, projebot_endpoint, build_projebot_messages,
                         OpenAICompatWorker, local_available, groq_key as _gk)
        opt = active_option(self._mode)
        history = self._fit_history(context_mod().model_history(self._session)[:-1], opt)
        if self._mode == "kod":
            self._send_kod(history, text, opt)
            return
        if self._mode == "projebot":
            messages = build_projebot_messages(history, text)
            if opt is None:
                self._on_error("Projebot'a henüz model eklenmedi. Ayarlar > Groq API > Projebot modeli'ni seç.")
                return
        else:
            messages = build_messages(history, text)

        # ── Seçili model: yerel / Groq / Projebot modeli ──
        def _start(worker):
            self._worker = worker
            worker.token.connect(self._on_token)
            worker.finished.connect(self._on_done)
            worker.error.connect(self._on_error)
            worker.start()

        if opt is not None and opt["kind"] == "pb":
            ep = projebot_endpoint()
            _start(OpenAICompatWorker(messages, ep["api"], ep["key"], ep["model"]))
            return
        if self._mode == "projebot" and opt is not None:
            if opt["kind"] == "local" and local_available():
                _start(GenerateWorker(messages, backend="ollama"))
            else:
                _start(GenerateWorker(messages, backend="groq", model=opt["model"] if opt["kind"] == "groq" else None))
            return

        # ── Sohbet sekmesi: yerel Göktürk 9B (varsa) ya da Groq ──
        # Araç gerektiren istekler (alarm, arama, dosya…) Groq'un araç kullanan ajanına gider;
        # düz sohbet yerel model kuruluysa yerelde kalır.
        from agent import should_use_agent, CodeAgentWorker
        from llm import groq_key as _gk
        local_sel = opt is not None and opt["kind"] == "local" and local_available()
        use_agent = should_use_agent(text) and (bool(_gk()) or local_sel)

        if use_agent and local_sel and not _local_action(text) and not _local_smart():
            # Yerel sohbet: büyük araç listesi küçük modeli şaşırtıyor; bilgi sorusuysa uygulama
            # önce internette arar, sonuçları modele verir
            from llm import LocalChatWorker
            self._worker = LocalChatWorker(messages, text)
            self._worker.step.connect(self._on_agent_step)
        elif use_agent and local_sel:
            # Yerel Göktürk de ajan olarak çalışır: araçları (arama, dosya, alarm…) kendisi çağırır
            from llm import local_agent_api
            api, lm = local_agent_api()
            self._worker = CodeAgentWorker(messages, "", lm, local_api=api)
            self._worker.step.connect(self._on_agent_step)
        elif use_agent:
            from config import GROQ_API_KEY, GROQ_MODEL
            groq_key   = mem.get_pref("groq_api_key") or GROQ_API_KEY
            groq_model = (opt["model"] if opt is not None and opt["kind"] == "groq" else None) \
                or mem.get_pref("groq_model") or GROQ_MODEL
            self._worker = CodeAgentWorker(messages, groq_key, groq_model)
            self._worker.step.connect(self._on_agent_step)
        elif opt is not None and opt["kind"] == "local" and local_available():
            self._worker = GenerateWorker(messages, backend="ollama")
        elif opt is not None and opt["kind"] == "groq" and _gk():
            self._worker = GenerateWorker(messages, backend="groq", model=opt["model"])
        else:
            self._worker = GenerateWorker(messages)

        self._worker.token.connect(self._on_token)
        self._worker.finished.connect(self._on_done)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    # ── Kod sekmesi ──────────────────────────────────────────────────────────
    def _build_kod_bar(self):
        row = QHBoxLayout()
        row.setSpacing(8)
        self._root_lbl = QLabel()
        self._root_lbl.setStyleSheet(f"color:{th.get('text_dim')}; font-size:12px; background:transparent;")
        pick = QPushButton("Klasör seç")
        pick.setCursor(Qt.PointingHandCursor)
        pick.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; border-radius:14px; "
            f"padding:4px 14px; color:{th.get('text')}; font-size:12px;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')};}}")
        pick.clicked.connect(self._pick_root)
        opn = QPushButton("Aç")
        opn.setCursor(Qt.PointingHandCursor)
        opn.setStyleSheet(pick.styleSheet())
        opn.clicked.connect(lambda: __import__("os").startfile(kod_root()) if hasattr(__import__("os"), "startfile") else None)
        from PySide6.QtWidgets import QCheckBox
        self._auto_cb = QCheckBox("Komutları sormadan çalıştır")
        self._auto_cb.setChecked(mem.get_pref("kod_auto", "0") == "1")
        self._auto_cb.setStyleSheet(f"color:{th.get('text_dim')}; font-size:12px; background:transparent;")
        self._auto_cb.toggled.connect(lambda v: mem.set_pref("kod_auto", "1" if v else "0"))
        row.addWidget(QLabel("Klasör:", styleSheet=f"color:{th.get('text_muted')}; font-size:12px; background:transparent;"))
        row.addWidget(self._root_lbl, stretch=1)
        row.addWidget(self._auto_cb)
        row.addWidget(opn)
        row.addWidget(pick)
        self._paint_root()
        return row

    def _paint_root(self):
        r = kod_root()
        self._root_lbl.setText(self._root_lbl.fontMetrics().elidedText(r, Qt.ElideMiddle, 420))
        self._root_lbl.setToolTip(r)

    def _pick_root(self):
        from PySide6.QtWidgets import QFileDialog
        d = QFileDialog.getExistingDirectory(self, "Çalışma klasörü", kod_root())
        if d:
            mem.set_pref("kod_root", d)
            self._paint_root()

    def _endpoint(self, opt):
        """Seçili modelin OpenAI uyumlu uç noktası: (api, key, model, groq) ya da None."""
        from llm import groq_key as _gk, GROQ_CHAT_URL, local_available, local_model_name, projebot_endpoint
        from config import OLLAMA_HOST, GROQ_MODEL
        if opt is not None and opt["kind"] == "local" and local_available():
            from llm import local_kind
            if local_kind() == "engine":
                import engine
                return engine.CHAT_URL, "", engine.MODEL_NAME, False
            host = mem.get_pref("ollama_host") or OLLAMA_HOST
            return host.rstrip("/") + "/v1/chat/completions", "", local_model_name(), False
        if opt is not None and opt["kind"] == "pb":
            ep = projebot_endpoint()
            return ep["api"], ep["key"], ep["model"], ep["groq"]
        if _gk():
            model = (opt["model"] if opt is not None and opt["kind"] == "groq" else None) \
                or mem.get_pref("groq_model") or GROQ_MODEL
            return GROQ_CHAT_URL, _gk(), model, True
        return None

    def _send_kod(self, history, text, opt):
        from code_agent import KodAgentWorker, kod_system
        root = kod_root()
        ep = self._endpoint(opt if (opt is None or opt["kind"] != "pb") else None)
        if ep is None:
            self._on_error("Göktürk Kod için model yok. Ayarlar > Yerel model'den Göktürk modelini indir ya da Groq API anahtarı gir.")
            return
        api, key, model, groq = ep
        msgs = [{"role": "system", "content": kod_system(root)}]
        msgs += [{"role": m["role"], "content": m["content"]} for m in history if m.get("role") in ("user", "assistant")]
        msgs.append({"role": "user", "content": text})
        w = KodAgentWorker(msgs, api, key, model, root, auto_approve=self._auto_cb.isChecked(), groq=groq)
        self._worker = w
        w.step.connect(self._on_agent_step)
        w.ask.connect(self._ask_command)
        w.finished.connect(self._on_done)
        w.error.connect(self._on_error)
        w.start()

    def _ask_command(self, cmd: str):
        b = dialogs.choose(self, "Komut onayı", "Göktürk şu komutu çalıştırmak istiyor:",
                           [("Reddet", "cancel"), ("Hep izin ver", "normal"), ("Çalıştır", "primary")], detail=cmd)
        if b == 1:
            self._auto_cb.setChecked(True)
            if self._worker is not None:
                self._worker._auto = True
        if self._worker is not None and hasattr(self._worker, "answer"):
            self._worker.answer(b in (1, 2))

    # ── Komutlar, bağlam, ekler ──────────────────────────────────────────────
    def _style_controls(self):
        pill = (f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; "
                f"border-radius:24px; padding:0 14px; color:{th.get('text_dim')}; font-size:12px;}}"
                f"QPushButton:hover{{border-color:{th.get('accent')}; color:{th.get('text')};}}"
                f"QPushButton::menu-indicator{{image:none; width:0;}}")
        self._input.setStyleSheet(
            f"QLineEdit{{background:{th.get('surface2')}; color:{th.get('text')}; "
            f"border:1px solid {th.get('border2')}; border-radius:24px; padding:0px 22px; font-size:13px;}}"
            f"QLineEdit:focus{{border:1px solid {th.get('accent')};}}")
        self._pill = pill
        self._model_btn.setStyleSheet(pill)
        self._attach_btn.setStyleSheet(pill.replace("font-size:12px", "font-size:20px").replace("padding:0 14px", "padding:0"))
        self._voice_btn.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; border-radius:24px;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')};}}")
        self._send_btn.setStyleSheet(
            f"QPushButton{{background:transparent; border:1px solid {th.get('border2')}; border-radius:24px;}}"
            f"QPushButton:hover{{border:1px solid {th.get('accent')};}}"
            f"QPushButton:disabled{{border:1px dashed {th.get('text_muted')};}}")
        self._paint_speak()
        self._paint_ctx()

    def _setup_completer(self):
        from PySide6.QtWidgets import QCompleter
        import skills
        words = [c for c, _ in COMMANDS] + ["/" + s["name"] for s in skills.list_skills()]
        comp = QCompleter(words, self)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        comp.setFilterMode(Qt.MatchStartsWith)
        comp.popup().setStyleSheet(
            f"QListView{{background:{th.get('surface')}; color:{th.get('text')}; border:1px solid {th.get('border2')}; "
            f"border-radius:12px; padding:4px;}} QListView::item{{padding:6px 10px; border-radius:8px;}}"
            f"QListView::item:selected{{background:{th.get('accent_glow')}; color:{th.get('text')};}}")
        self._input.setCompleter(comp)

    def _notice(self, text: str):
        """Modele gitmeyen, kaydedilmeyen bilgi balonu."""
        b = self._chat_view.add_bubble("assistant", text, None)
        try:
            b.set_actions_visible(False)
        except Exception:
            pass

    # Ekler
    def _attach_files(self):
        from PySide6.QtWidgets import QFileDialog
        paths, _ = QFileDialog.getOpenFileNames(self, "Dosya ekle", kod_root() if self._mode == "kod" else "")
        from context import read_any
        import os
        for pth in paths:
            self._attachments.append((os.path.basename(pth), read_any(pth)))
        self._paint_chips()

    def _clear_attachments(self):
        self._attachments = []
        self._paint_chips()

    def _paint_chips(self):
        while self._chips.count() > 1:
            it = self._chips.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for i, (name, content) in enumerate(self._attachments):
            b = QPushButton(f"{name}  ·  {len(content) // 1000 + 1}K   ×")
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip("Kaldırmak için tıkla")
            b.setStyleSheet(
                f"QPushButton{{background:{th.get('accent_glow')}; border:1px solid {th.get('accent_dim')}; "
                f"border-radius:14px; padding:4px 12px; color:{th.get('text')}; font-size:12px;}}")
            b.clicked.connect(lambda _=False, k=i: (self._attachments.pop(k), self._paint_chips()))
            self._chips.insertWidget(self._chips.count() - 1, b)

    # Bağlam
    def _system_text(self) -> str:
        try:
            if self._mode == "kod":
                from code_agent import kod_system
                return kod_system(kod_root())
            from llm import build_messages
            return build_messages([], "")[0]["content"]
        except Exception:
            return ""

    def _fit_history(self, history, opt):
        """Bağlam penceresine sığmayan en eski mesajları at (sıkıştırma kapalıyken güvence)."""
        cm = context_mod()
        limit = int(cm.window(opt) * 0.85) - cm.tokens(self._system_text()) - 1500
        while history and sum(cm.tokens(m["content"]) for m in history) > max(limit, 1000):
            history = history[1:]
        return history

    def _paint_ctx(self):
        if not hasattr(self, "_ctx_btn") or not self._session:
            return
        from llm import active_option
        cm = context_mod()
        u = cm.usage(self._session, self._system_text())
        win = cm.window(active_option(self._mode))
        pct = min(100, round(u["total"] * 100 / win))
        self._ctx_btn.set_pct(pct)
        self._ctx_btn.setToolTip(f"Bağlam penceresi: ~{u['total']:,} / {win:,} token".replace(",", ".")
                                 + ("\nEski kısım sıkıştırıldı" if u["compacted"] else "") + "\nAyrıntı için tıkla")
        self._ctx_btn.update()

    def _show_ctx_popup(self):
        """Bağlam kullanımını sohbete yazmadan, açılır pencerede ayrıntılı göster."""
        from llm import active_option
        import json as _json
        cm = context_mod()
        opt = active_option(self._mode)
        win = cm.window(opt)
        tools_text = ""
        try:
            if self._mode == "kod":
                from kod_tools import ALL_TOOLS
                tools_text = _json.dumps(ALL_TOOLS, ensure_ascii=False)
            else:
                from agent import TOOLS
                tools_text = _json.dumps(TOOLS, ensure_ascii=False)
        except Exception:
            pass
        try:
            import skills
            sk_text = skills.prompt_list()
        except Exception:
            sk_text = ""
        d = cm.usage_detail(self._session, self._system_text(), tools_text, sk_text) if self._session else \
            {"parts": [], "total": 0, "count": 0, "compacted": False}
        auto = mem.get_pref("autocompact", True)
        esik = int(mem.get_pref("autocompact_pct", cm.AUTO_DEFAULT))
        CtxPopup(self, d, win, auto, esik, opt.get("label", "") if opt else "").popup_at(self._ctx_btn)

    def _maybe_autocompact(self):
        if not mem.get_pref("autocompact", True):
            return
        from llm import active_option
        cm = context_mod()
        u = cm.usage(self._session, self._system_text())
        esik = int(mem.get_pref("autocompact_pct", cm.AUTO_DEFAULT))
        if u["total"] * 100 / cm.window(active_option(self._mode)) >= esik and u["count"] > 4:
            self._notice(f"*Bağlam %{esik} sınırını geçti, otomatik sıkıştırılıyor…*")
            self._compact("")

    def _compact(self, focus: str):
        from llm import active_option
        from code_agent import OneShotWorker
        cm = context_mod()
        msgs, upto = cm.summary_request(self._session, focus)
        if not msgs:
            self._notice("Sıkıştırılacak mesaj yok.")
            return
        opt = active_option(self._mode)
        ep = self._endpoint(opt)
        if ep is None:
            self._notice("Sıkıştırmak için model yok.")
            return
        once = cm.usage(self._session, self._system_text())["total"]
        api, key, model, groq = ep
        w = OneShotWorker(msgs, api, key, model, groq)
        self._worker = w
        self._send_btn.setEnabled(False)

        def bitti(summary):
            cm.set_compaction(self._session, upto, summary)
            sonra = cm.usage(self._session, self._system_text())["total"]
            self._worker = None
            self._send_btn.setEnabled(True)
            self._notice(f"**Konuşma sıkıştırıldı** (~{once:,} → ~{sonra:,} token).".replace(",", ".")
                         + "\n\n" + summary)
            self._paint_ctx()

        def hata(e):
            self._worker = None
            self._send_btn.setEnabled(True)
            self._notice("Sıkıştırılamadı: " + e)

        w.finished.connect(bitti)
        w.error.connect(hata)
        w.start()

    def _run_command(self, text: str):
        """Eğik çizgi komutu. Modele gidecek metin dönerse gönderilir; None ise komut burada bitti."""
        import skills
        import webbrowser
        from llm import active_option
        cm = context_mod()
        parts = text.strip().split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""
        tr = str.maketrans("çğıöşü", "cgiosu")
        key = cmd.translate(tr)
        main = self._main

        if key in ("/yardim", "/help", "/komutlar"):
            rows = "\n".join(f"- `{c}`  {d.replace('<', '‹').replace('>', '›')}" for c, d in COMMANDS)
            ss = skills.list_skills()
            extra = ("\n\n**Beceriler:** " + ", ".join(f"`/{s['name']}`" for s in ss)) if ss else ""
            self._notice("**Komutlar**\n\n" + rows + extra)
        elif key in ("/yeni", "/new"):
            main._chat_container.new_chat()
        elif key in ("/temizle", "/clear"):
            mem.clear_session(self._session)
            mem.set_pref(f"compact_{self._session}", {})
            self._chat_view.clear()
            self._paint_ctx()
            self._notice("Sohbet temizlendi.")
        elif key in ("/sikistir", "/compact"):
            self._compact(arg)
        elif key == "/autocompact":
            a = arg.lower().translate(tr)
            if a in ("kapat", "off", "kapali"):
                mem.set_pref("autocompact", False)
            elif a in ("ac", "on", "acik", "auto", "auto all", ""):
                mem.set_pref("autocompact", True)
            if a.rstrip("%").isdigit():
                mem.set_pref("autocompact", True)
                mem.set_pref("autocompact_pct", max(30, min(95, int(a.rstrip("%")))))
            on = mem.get_pref("autocompact", True)
            self._notice(f"Otomatik sıkıştırma **{'açık' if on else 'kapalı'}**"
                         + (f": bağlam %{mem.get_pref('autocompact_pct', cm.AUTO_DEFAULT)} dolunca eski kısım özetlenir." if on else ".")
                         + "\n\n`/autocompact kapat` · `/autocompact aç` · `/autocompact 70`")
        elif key in ("/baglam", "/context"):
            u = cm.usage(self._session, self._system_text())
            win = cm.window(active_option(self._mode))
            pct = u["total"] * 100 / win
            bar = "█" * round(pct / 5) + "░" * (20 - round(pct / 5))
            sk = skills.list_skills()
            self._notice(
                f"**Bağlam penceresi** · %{pct:.0f}\n\n`{bar}`\n\n"
                f"| Bölüm | Token (tahmini) |\n|---|---|\n"
                f"| Sistem istemi | {u['system']:,} |\n| Mesajlar ({u['count']}) | {u['messages']:,} |\n"
                f"| Toplam | {u['total']:,} / {win:,} |\n\n".replace(",", ".")
                + f"Beceri: {len(sk)} · Sıkıştırılmış: {'evet' if u['compacted'] else 'hayır'} · "
                f"Otomatik sıkıştırma: {'açık' if mem.get_pref('autocompact', True) else 'kapalı'}\n\n"
                "`/compact` ile şimdi sıkıştırabilirsin.")
        elif key == "/model":
            if arg:
                from llm import model_options, set_active_option
                hit = [o for o in model_options(self._mode) if arg.lower() in (o["label"] + o["key"]).lower()]
                if hit:
                    set_active_option(self._mode, hit[0]["key"])
                    self.paint_model_btn()
                    main._chat_container._paint_status()
                    self._notice(f"Model: **{hit[0]['label']}**")
                else:
                    self._notice("Bu ada uyan model yok.")
            else:
                self._pick_model()
        elif key in ("/tema", "/theme"):
            a = arg.lower().translate(tr)
            th.set_mode("light" if a in ("gunduz", "acik", "light") else "dark" if a in ("gece", "koyu", "dark")
                        else ("light" if th.get("mode") == "dark" else "dark"))
            main._apply_theme()
        elif key in ("/renk", "/color"):
            a = arg.lower().translate(tr)
            if a in th.ACCENTS:
                th.set_accent(a)
                main._apply_theme()
            else:
                self._notice("Renkler: " + ", ".join(f"`/renk {k}`" for k in th.ACCENTS))
        elif key in ("/skills", "/beceriler"):
            ss = skills.list_skills()
            self._notice("**Beceriler**\n\n" + ("\n".join(f"- `/{s['name']}`: {s['description']}" for s in ss) if ss
                         else "Henüz beceri yok.") +
                         "\n\n`/skill oluştur <ne yapsın>` · `/skill yükle <adres>` · `/skill sil <ad>`")
        elif key in ("/skill", "/beceri"):
            sub, _, rest = arg.partition(" ")
            sub = sub.lower().translate(tr)
            if sub in ("olustur", "create", "yap", "yeni"):
                if not rest:
                    self._notice("Ne yapan bir beceri istediğini yaz: `/skill oluştur Deneyap başvuru formu dolduran`")
                    return None
                self._skill_create = True
                return skills.CREATE_PROMPT.format(tarif=rest)
            if sub in ("yukle", "install", "ekle", "indir"):
                try:
                    n = skills.install(rest)
                    self._setup_completer()
                    self._notice(f"Beceri yüklendi: `/{n}`")
                except Exception as e:
                    self._notice(f"Yüklenemedi: {e}\n\nSKILL.md dosyasının adresini ya da GitHub klasör adresini ver.")
            elif sub in ("sil", "delete", "kaldir"):
                self._notice("Silindi." if skills.delete(rest) else "Bu adda beceri yok.")
                self._setup_completer()
            else:
                return self._run_command("/skills")
        elif key in ("/ara", "/search"):
            if not arg:
                self._notice("Ne arayayım? `/ara Python liste sıralama`")
                return None
            return f"İnternette ara ve kaynaklarıyla özetle: {arg}"
        elif key in ("/disa-aktar", "/disaaktar", "/export"):
            import os
            from config import OUTPUTS_DIR
            from context import display_text
            rows = mem.get_history_rows(self._session, limit=1000)
            path = os.path.join(OUTPUTS_DIR, f"sohbet_{self._session}.md")
            with open(path, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(("## Sen\n\n" if r["role"] == "user" else "## Göktürk\n\n") + display_text(r["content"]) + "\n\n")
            self._notice(f"Dışa aktarıldı: `{path}`")
            try:
                os.startfile(OUTPUTS_DIR)
            except Exception:
                pass
        elif key in ("/kullanim", "/usage", "/cost"):
            main._show_usage()
        elif key in ("/guncelle", "/update", "/surum"):
            main._check_updates(manual=True)
        elif key in ("/dosya", "/file", "/ekle"):
            self._attach_files()
        elif key in ("/klasor", "/cd") and self._mode == "kod":
            if arg:
                import os
                if os.path.isdir(arg):
                    mem.set_pref("kod_root", arg)
                    self._paint_root()
                    self._notice(f"Çalışma klasörü: `{arg}`")
                else:
                    self._notice("Böyle bir klasör yok.")
            else:
                self._pick_root()
        elif key in ("/ayarlar", "/settings", "/config"):
            main._show_panel("settings")
        else:
            s = skills.get(cmd[1:])
            if s:
                return f"{skills.as_instructions(s)}\n\nBu beceriye uyarak şunu yap: {arg or 'beceriyi uygula'}"
            self._notice(f"`{cmd}` diye bir komut yok. `/yardim` yaz.")
        return None

    def paint_model_btn(self):
        from llm import active_option
        opt = active_option(self._mode)
        if opt is None:
            text = "Model seç"
        else:
            name = opt["model"].split("/")[-1]
            text = ("Yerel · " if opt["kind"] == "local" else "") + (name if len(name) <= 22 else name[:21] + "…")
        self._model_btn.setText(text + "  ▾")

    def _pick_model(self):
        from llm import model_options, active_option, set_active_option
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu{{background:{th.get('surface')}; color:{th.get('text')}; border:1px solid {th.get('border2')}; "
            f"border-radius:16px; padding:8px;}}"
            f"QMenu::item{{padding:8px 22px 8px 28px; border-radius:12px;}}"
            f"QMenu::item:selected{{background:{th.get('accent_glow')}; color:{th.get('text')};}}"
            f"QMenu::indicator{{width:14px; left:8px;}}"
            f"QMenu::separator{{height:1px; background:{th.get('border')}; margin:6px 10px;}}"
        )
        cur = active_option(self._mode)
        opts = model_options(self._mode)
        if not opts:
            a = menu.addAction("Henüz model yok · Ayarlar'dan ekle")
            a.triggered.connect(lambda: self._main._show_panel("settings"))
        for o in opts:
            label = o["label"] + ("" if o["ok"] else "  (kurulu değil)")
            a = menu.addAction(label)
            a.setCheckable(True)
            a.setChecked(cur is not None and o["key"] == cur["key"])
            a.triggered.connect(lambda _=False, k=o["key"]: self._choose_model(k))
        menu.addSeparator()
        menu.addAction("Modelleri düzenle…").triggered.connect(lambda: self._main._show_panel("settings"))
        menu.exec(self._model_btn.mapToGlobal(self._model_btn.rect().topLeft()) - QPoint(0, menu.sizeHint().height() + 6))

    def _choose_model(self, key: str):
        from llm import set_active_option
        set_active_option(self._mode, key)
        self.paint_model_btn()
        self._main._chat_container._paint_status()

    def _on_agent_step(self, step_desc: str):
        """CodeAgent bir araç çalıştırıyor — kullanıcıya adım bilgisi göster."""
        self._agent_steps.append(step_desc)
        n = 10 if self._mode == "kod" else 6
        steps = "\n".join(f"- `{x}`" for x in self._agent_steps[-n:])
        self._chat_view.update_streaming_bubble(f"**Çalışıyor** · {len(self._agent_steps)} adım\n\n{steps}")

    def _on_token(self, tok):
        self._stream_buf += tok
        shown = self._stream_buf
        if self._mode == "projebot" and "```proje" in shown:
            shown = shown.split("```proje", 1)[0] + "\n\n*Projelere ekleniyor…*"
        self._chat_view.update_streaming_bubble(shown)

    def _on_done(self, full):
        from widgets import clean_ai_text
        full = clean_ai_text(full)
        if self._mode == "projebot":
            import projects as pr
            clean, found = pr.extract(full)
            if found:
                names = pr.save_all(found, self._session)
                full = clean + "\n\n**Projelere eklendi:** " + ", ".join(names)
        if self._skill_create:
            import skills
            clean, names = skills.from_reply(full)
            self._skill_create = False
            if names:
                full = clean + "\n\n**Beceri kaydedildi:** " + ", ".join(f"`{n}`" for n in names) + \
                    "\n\nKullanmak için `/" + names[0] + "` yaz; ilgili isteklerde model kendisi de kullanır."
                self._setup_completer()
        if self._mode == "kod" and getattr(self._worker, "tools", None) is not None:
            ch = list(dict.fromkeys(self._worker.tools.changed))
            if ch:
                full += "\n\n**Değişen dosyalar:** " + ", ".join(f"`{c}`" for c in ch)
        shown = full
        steps = [x for x in (getattr(self, "_agent_steps", None) or []) if not x.startswith("Yerel model")]
        if steps:
            used = ", ".join(sorted(set(x.split("(")[0].split()[0] for x in steps)))
            shown = f"*{len(steps)} adım: {used}*\n\n{full}"
        self._stream_buf = ""
        mid = mem.save_message(self._session, "assistant", full)
        try:
            from artifact_panel import extract, strip_blocks
            arts = extract(full)
        except Exception:
            arts = []
        self._chat_view.finalize_streaming_bubble(strip_blocks(shown) if arts else shown, mid)
        try:
            for a in arts:
                self._chat_view.add_artifact_card(
                    a["name"], a["type"], lambda a=a: self._main.show_artifact(a["name"], a["type"], a["content"]))
            if arts:
                a = arts[-1]
                self._main.show_artifact(a["name"], a["type"], a["content"])
        except Exception as e:
            print("[artifact]", e)
        self._worker = None
        self._send_btn.setEnabled(True)
        self._main.left.refresh_sessions()
        self._paint_ctx()
        self._maybe_autocompact()
        if mem.get_pref("voice_reply", False):
            import speech
            speech.speak(full)

    def _on_error(self, msg):
        self._skill_create = False
        self._chat_view.finalize_streaming_bubble(f"Hata: {msg}")
        self._stream_buf = ""
        self._worker = None
        self._send_btn.setEnabled(True)

    def _paint_speak(self):
        from widgets import speaker_icon
        on = bool(mem.get_pref("voice_reply", False))
        self._speak_btn.setIcon(speaker_icon(th.get("accent") if on else th.get("text_dim"), on))
        self._speak_btn.setToolTip("Sesli cevap: " + ("acik" if on else "kapali"))
        self._speak_btn.setStyleSheet(
            f"QPushButton{{background:{th.get('surface2')}; border:1px solid "
            f"{th.get('accent') if on else th.get('border2')}; border-radius:24px;}}"
            f"QPushButton:hover{{border-color:{th.get('accent')};}}"
        )

    def _toggle_speak(self):
        on = not bool(mem.get_pref("voice_reply", False))
        mem.set_pref("voice_reply", on)
        if not on:
            import speech
            speech.stop()
        self._paint_speak()

    def _on_edit(self, bubble, new_text: str):
        """Mesaj düzenlendi: o mesaj ve sonrası silinir, yeni haliyle tekrar sorulur."""
        if self._worker:
            dialogs.info(self, "Biraz bekle", "Göktürk şu an cevap yazıyor; bitince tekrar dene.")
            return
        if bubble.msg_id is not None:
            mem.delete_from(self._session, bubble.msg_id)
        self._chat_view.remove_from(bubble)
        self._input.setText(new_text)
        self._send()

    def _speak_text(self, text: str):
        import speech
        speech.speak(text)

    def _toggle_voice(self):
        """Windows'un yerleşik dikte özelliğini (Win+H) açar; konuştuğun metin kutuya yazılır."""
        self._input.setFocus()
        try:
            import pyautogui
            QTimer.singleShot(120, lambda: pyautogui.hotkey("win", "h"))
        except Exception:
            self._chat_view.add_bubble(
                "assistant", "Sesle yazmak icin klavyede **Windows + H** tusuna bas."
            )


# ── App Lab Paneli ────────────────────────────────────────────────────────────
class AppLabPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(52)
        header.setStyleSheet(
            f"background:{th.get('surface')}; border-bottom:1px solid {th.get('border')};"
        )
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(16, 0, 16, 0)
        title = QLabel("App Lab")
        title.setStyleSheet(f"color:{th.get('text')}; font-size:15px; font-weight:bold;")
        ref_btn = QPushButton("Yenile")
        ref_btn.clicked.connect(self.refresh)
        hlay.addWidget(title)
        hlay.addStretch()
        hlay.addWidget(ref_btn)
        lay.addWidget(header)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet("border:none;")
        self._inner     = QWidget()
        self._inner_lay = QVBoxLayout(self._inner)
        self._inner_lay.setAlignment(Qt.AlignTop)
        self._scroll.setWidget(self._inner)
        lay.addWidget(self._scroll)

        self._output = QLabel("")
        self._output.setWordWrap(True)
        self._output.setStyleSheet(
            f"background:{th.get('surface2')}; color:{th.get('text_dim')}; "
            f"border-radius:8px; padding:8px; font-family:Consolas; font-size:11px;"
        )
        self._output.setVisible(False)
        lay.addWidget(self._output)

        self.refresh()

    def refresh(self):
        while self._inner_lay.count():
            item = self._inner_lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for app in list_apps():
            card = AppLabCard(app["name"], app["path"], app["description"])
            card.run_requested.connect(self._run)
            self._inner_lay.addWidget(card)

    def _run(self, path):
        result = run_app(path)
        self._output.setText(result.output or result.error or "(çıktı yok)")
        self._output.setVisible(True)


# ── gloWeb Paneli ─────────────────────────────────────────────────────────────
class GloWebPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(52)
        header.setStyleSheet(
            f"background:{th.get('surface')}; border-bottom:1px solid {th.get('border')};"
        )
        hlay = QHBoxLayout(header)
        hlay.setContentsMargins(16, 0, 16, 0)
        title = QLabel("gloWeb")
        title.setStyleSheet(f"color:{th.get('text')}; font-size:15px; font-weight:bold;")
        hlay.addWidget(title)
        lay.addWidget(header)

        row = QWidget()
        row.setStyleSheet(f"background:{th.get('surface2')}; border-bottom:1px solid {th.get('border')};")
        rlay = QHBoxLayout(row)
        rlay.setContentsMargins(12, 10, 12, 10)
        self._inp = QLineEdit()
        self._inp.setPlaceholderText("URL veya arama…")
        self._inp.returnPressed.connect(self._go)
        btn = QPushButton("Git")
        btn.setObjectName("primary")
        btn.clicked.connect(self._go)
        rlay.addWidget(self._inp)
        rlay.addWidget(btn)
        lay.addWidget(row)

        self._out = QTextEdit()
        self._out.setReadOnly(True)
        self._out.setStyleSheet(
            f"background:{th.get('surface')}; color:{th.get('text_dim')}; "
            f"border:none; padding:12px; font-size:12px;"
        )
        lay.addWidget(self._out)

    def _go(self):
        from glo_web import GloWebWorker
        self._w = GloWebWorker(self._inp.text().strip())
        self._w.result.connect(self._out.setPlainText)
        self._w.error.connect(lambda e: self._out.setPlainText(f"Hata: {e}"))
        self._w.start()


# ── Çok-Sohbet Konteyneri ─────────────────────────────────────────────────────
class ChatTabsContainer(QWidget):
    """Her sohbet ayrı bir sekme — + butonu yeni sohbet açar, X kapatır."""

    def __init__(self, user_name: str, main_win, parent=None):
        super().__init__(parent)
        self._user = user_name
        self._main = main_win

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self._chat_tabs = QTabWidget()
        self._chat_tabs.setTabsClosable(True)
        self._chat_tabs.setMovable(True)
        self._chat_tabs.setDocumentMode(True)
        self._chat_tabs.setStyleSheet("QTabWidget::pane{border:none; background:transparent;}")
        self._chat_tabs.tabCloseRequested.connect(self._close_tab)

        self._chat_tabs.tabBar().hide()

        # ── Sekmeler: Sohbet | Projebot ──
        self.mode  = mem.get_pref("chat_mode", "sohbet")
        if self.mode not in ("sohbet", "projebot", "kod"):
            self.mode = "sohbet"
        self._last = {"sohbet": None, "projebot": None, "kod": None}
        self._build_header()            # MainWindow sol panele yerleştirir
        lay.addWidget(self._chat_tabs, stretch=1)

        # İlk sohbet
        self.new_chat()
        self._paint_tabs()
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._paint_status)
        self._status_timer.start(15000)

    def _build_header(self) -> QWidget:
        hdr = QWidget()
        hdr.setObjectName("chat_header")
        self._header = hdr
        h = QVBoxLayout(hdr)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(6)
        group = QFrame()
        group.setObjectName("tab_group")
        g = QHBoxLayout(group)
        g.setContentsMargins(3, 3, 3, 3)
        g.setSpacing(2)
        self._tab_btns = {}
        for key, label in (("sohbet", "Sohbet"), ("kod", "Göktürk Kod"), ("projebot", "Projebot")):
            b = QPushButton(label)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setToolTip(f"{label}  ·  Ctrl+Sol / Ctrl+Sağ ile modlar arasında geç")
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.clicked.connect(lambda _=False, k=key: self.set_mode(k))
            g.addWidget(b)
            self._tab_btns[key] = b
        h.addWidget(group)
        from fx import SlideSeg
        self._seg = SlideSeg(group, list(self._tab_btns.values()))
        st = QHBoxLayout()
        st.setContentsMargins(8, 0, 0, 0)
        st.setSpacing(6)
        self._status_dot = QLabel("●")
        self._status_lbl = QLabel("")
        self._status_lbl.setMinimumWidth(1)
        st.addWidget(self._status_dot)
        st.addWidget(self._status_lbl, stretch=1)
        h.addLayout(st)
        self._style_header()
        return hdr

    def _style_header(self):
        self._header.setStyleSheet(
            f"QFrame#tab_group{{background:{th.get('surface2')}; border:1px solid {th.get('border2')}; border-radius:17px;}}"
            f"QPushButton#tab{{background:transparent; border:none; border-radius:13px; padding:6px 2px; "
            f"color:{th.get('text_dim')}; font-size:12px; font-weight:500; min-height:18px;}}"
            f"QPushButton#tab:hover{{color:{th.get('text')};}}"
            f"QPushButton#tab:checked{{color:{th.get('accent')};}}"
            f"QLabel{{background:transparent; color:{th.get('text_muted')}; font-size:11px;}}"
        )

    def _paint_tabs(self):
        for k, b in self._tab_btns.items():
            b.setChecked(k == self.mode)
        if hasattr(self, "_seg"):
            self._seg.restyle()
            self._seg.select(self._tab_btns[self.mode])
        self._paint_status()

    def _paint_status(self):
        from llm import backend_label
        try:
            text = backend_label(self.mode)
        except Exception:
            text = ""
        ok = not text.startswith(("Model", "Hiç"))
        local = text.startswith("Yerel")
        fm = self._status_lbl.fontMetrics()
        self._status_lbl.setText(fm.elidedText(text, Qt.ElideRight, 180))
        self._status_lbl.setToolTip(text)
        self._status_dot.setStyleSheet(
            f"background:transparent; font-size:9px; color:{th.get('accent') if ok else th.get('warning')};")
        for p in self.findChildren(ChatPanel):
            if hasattr(p, "_model_btn"):
                p.paint_model_btn()

    MODE_ORDER = ("sohbet", "kod", "projebot")

    def step_mode(self, d: int):
        """Ctrl+Sol / Ctrl+Sağ ile sekmeler arasında gezinme (kenarlarda döner)."""
        order = self.MODE_ORDER
        i = order.index(self.mode) if self.mode in order else 0
        self.set_mode(order[(i + d) % len(order)])
        if hasattr(self, "_tab_btns"):
            self._paint_tabs()

    def set_mode(self, mode: str):
        mode = mode if mode in ("projebot", "kod") else "sohbet"
        cur = self.current_panel()
        if cur is not None and cur._worker is not None and mode != self.mode:
            self._paint_tabs()       # cevap bitmeden sekme değişmesin
            return
        self.mode = mode
        mem.set_pref("chat_mode", mode)
        self._main._stack.setCurrentIndex(0)
        panel = self._last.get(mode)
        if panel is not None and self._chat_tabs.indexOf(panel) >= 0:
            self._chat_tabs.setCurrentWidget(panel)
        else:
            sessions = [s["session"] for s in mem.list_sessions()
                        if mode_of(s["session"]) == mode]
            self.new_chat(sessions[0] if sessions else "")
        self._paint_tabs()
        self._main.left.refresh_sessions()

    def new_chat(self, session_id: str = "") -> ChatPanel:
        import time
        if session_id:
            for i in range(self._chat_tabs.count()):
                w = self._chat_tabs.widget(i)
                if getattr(w, "_session", None) == session_id:
                    self._chat_tabs.setCurrentIndex(i)
                    self.mode = w._mode
                    self._last[self.mode] = w
                    if hasattr(self, "_tab_btns"):
                        self._paint_tabs()
                    return w
        if session_id:
            self.mode = mode_of(session_id)
        sid   = session_id or ({"projebot": "pb", "kod": "kd"}.get(self.mode, "") + str(int(time.time() * 10))[-9:])
        panel = ChatPanel(self._user, self._main, self.mode)
        panel.set_session(sid)
        if session_id:
            panel.load_history()
            # Önizleme için ilk mesaj
            hist = mem.get_history(sid, limit=1)
            label = (hist[0]["content"][:18] + "…") if hist else sid
        else:
            label = "Yeni Sohbet"
        self._chat_tabs.addTab(panel, label)
        self._chat_tabs.setCurrentWidget(panel)
        self._last[self.mode] = panel
        if hasattr(self, "_tab_btns"):
            self._paint_tabs()
        return panel

    def current_panel(self) -> "ChatPanel | None":
        return self._chat_tabs.currentWidget()

    def _close_tab(self, idx: int):
        if self._chat_tabs.count() == 1:
            # Son sekme — temizle ama kapatma
            panel = self._chat_tabs.widget(idx)
            panel._chat_view.clear()
            self._chat_tabs.setTabText(idx, "Yeni Sohbet")
            return
        self._chat_tabs.removeTab(idx)

    def rename_current(self, text: str):
        idx = self._chat_tabs.currentIndex()
        if idx >= 0:
            self._chat_tabs.setTabText(idx, text[:20])


# ── Ana Pencere ───────────────────────────────────────────────────────────────
_ACTION_RE = None


def _local_smart() -> bool:
    """Seçili yerel model (Qwen gibi) araçları güvenilir kullanıyorsa her mesaj ajandan geçer."""
    try:
        import engine
        from llm import local_kind
        return local_kind() == "engine" and engine.smart()
    except Exception:
        return False


def _local_action(text: str) -> bool:
    """Yerel modelde araç gerektiren işler (alarm, uygulama açma, dosya…) ajana gider."""
    global _ACTION_RE
    import re
    if _ACTION_RE is None:
        _ACTION_RE = re.compile(r"\b(alarm\w*|hatırlat\w*|zamanlayıcı|uygulama\w*|programı|aç(ar mısın)?|kapat\w*|"
                                r"başlat|dosya\w*|klasör\w*|masaüstü\w*|ekran görüntüsü|ses(i|ini)? (aç|kapa|kıs)|"
                                r"müzik|şarkı|youtube|whatsapp|mesaj gönder|ara(?= \+?\d)|not al|takvim\w*)\b", re.I)
    return bool(_ACTION_RE.search(text or ""))


class MainWindow(QMainWindow):
    def eventFilter(self, obj, ev):
        """Ctrl+Sol / Ctrl+Sağ: soldaki / sağdaki moda geçer.
        Yazı alanında metin varsa kelime atlama bozulmasın diye kısayol devreye girmez."""
        from PySide6.QtCore import QEvent
        if ev.type() != QEvent.KeyPress or ev.key() not in (Qt.Key_Left, Qt.Key_Right):
            return False
        if ev.modifiers() & ~Qt.KeypadModifier != Qt.ControlModifier:
            return False
        app = QApplication.instance()
        top = self.window()          # pencere bir QStackedWidget içinde açılıyor
        if not self.isVisible() or app.activeWindow() is not top \
                or app.activeModalWidget() or app.activePopupWidget():
            return False
        if any(w.isVisible() for w in top.findChildren(QWidget, "dlg_overlay")):
            return False
        fw = app.focusWidget()
        if fw is not None and fw is not self and not self.isAncestorOf(fw):
            return False
        from PySide6.QtWidgets import QPlainTextEdit
        if isinstance(fw, QLineEdit) and fw.text():
            return False
        if isinstance(fw, (QTextEdit, QPlainTextEdit)) and not fw.isReadOnly() and fw.toPlainText():
            return False
        cc = getattr(self, "_chat_container", None)
        if cc is None:
            return False
        cc.step_mode(-1 if ev.key() == Qt.Key_Left else 1)
        return True

    def __init__(self, user_name: str, no_model: bool = False):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(960, 640)
        self.resize(1200, 740)
        self._user = user_name

        th.load()
        QApplication.instance().setStyleSheet(th.build_qss())

        root = QWidget()
        root.setObjectName("main_root")
        self.setCentralWidget(root)
        # İmlecin etrafında hafif ışıltı (imleç sistemin normal imleci)
        try:
            from fx import CursorGlow
            if mem.get_pref("cursor_glow", False):
                self._glow = CursorGlow(self)
        except Exception as e:
            print("[fx]", e)
        root_lay = QHBoxLayout(root)
        root_lay.setContentsMargins(10, 10, 10, 10)
        root_lay.setSpacing(10)

        # Sol panel
        self.left = LeftPanel(user_name, self)
        root_lay.addWidget(self.left)

        # Sağ: sekmesiz QStackedWidget
        self._stack = QStackedWidget()
        self._stack.setObjectName("main_stack")
        self._stack.setStyleSheet(
            f"QStackedWidget#main_stack{{background:{th.get('surface')}; "
            f"border:1px solid {th.get('border')}; border-radius:18px;}}"
        )

        self._chat_container = ChatTabsContainer(user_name, self)
        # Sohbet + sağda açılan Artifact paneli (Claude'daki gibi)
        self._chat_split = QSplitter(Qt.Horizontal)
        self._chat_split.setChildrenCollapsible(False)
        self._chat_split.setHandleWidth(10)
        self._chat_split.setStyleSheet("QSplitter::handle{background:transparent;}")
        self._chat_split.addWidget(self._chat_container)
        self._artifact = ArtifactPanel()
        self._artifact.setMinimumWidth(340)
        self._artifact.close_requested.connect(lambda: self._artifact.hide())
        self._chat_split.addWidget(self._artifact)
        self._artifact.hide()
        self._stack.addWidget(self._chat_split)       # idx 0
        self.left.add_mode_switch(self._chat_container._header)
        from PySide6.QtGui import QShortcut, QKeySequence
        QShortcut(QKeySequence("Ctrl+,"), self, activated=lambda: self._show_panel("settings"))
        # Ctrl+Sol / Ctrl+Sağ: soldaki / sağdaki moda geç
        QApplication.instance().installEventFilter(self)
        self.left.refresh_sessions()

        self._stack.addWidget(QWidget())               # idx 1 (artifact artık sohbetin yanında)

        self._files = FileReaderPanel()
        self._stack.addWidget(self._files)             # idx 2

        self._settings = SettingsPanel(user_name)
        self._settings.theme_changed.connect(self._apply_theme)
        self._stack.addWidget(self._settings)          # idx 3

        self._stack.setCurrentIndex(0)
        root_lay.addWidget(self._stack, stretch=1)

        # Tour — sadece ilk açılışta
        if not mem.get_pref("tour_done"):
            self._tour = TourOverlay(root)
            self._tour.resize(root.size())
            self._tour.say_hello.connect(
                lambda: self._chat_container.current_panel().insert_message("Merhaba Göktürk!")
            )
            self._tour.finished_tour.connect(lambda: mem.set_pref("tour_done", "1"))
            self._tour.show()

        # Yerel model kontrolünü arka planda başlat (arayüz beklemez)
        try:
            import llm as _llm
            _llm.ollama_has_model()
        except Exception:
            pass

        # Telemetri: pencere küçükken ölçüm yapılmaz
        self._tel_worker = TelemetryWorker(2000)
        self._tel_worker.stats.connect(self.left.telemetry_bar.update_stats)
        self._tel_worker.start()

        # Radar
        self._start_radar()

        # Groq anahtarı yoksa ilk açılışta sor (Ayarlar'a girmeye gerek kalmasın)
        QTimer.singleShot(900, self._ask_groq_key)

        # Alarm / hatırlatıcılar + sistem tepsisi
        self._really_quit = False
        self._setup_tray()
        from reminders import ReminderService
        self._reminders = ReminderService(self)
        self._reminders.fired.connect(self._on_reminder)

        # Güncelleme kontrolü
        from updater import start_update_check
        self._update_worker = start_update_check(self)
        # Yerel Göktürk modeli yayınlandıysa ve kurulu değilse bir kez önerelim
        QTimer.singleShot(12000, self._offer_local_model)

    def _offer_local_model(self):
        from llm import local_available
        if mem.get_pref("model_offer_off", False) or local_available():
            return

        class _Find(QThread):
            found = Signal(str)
            def run(self):
                try:
                    import engine
                    self.found.emit(engine.find_model_repo())
                except Exception:
                    self.found.emit("")

        def _ask(repo):
            if not repo:
                return
            b = dialogs.choose(self, "Göktürk yerel modeli",
                               "Göktürk'ün kendi modeli hazır (Bilge 9B tabanlı, yaklaşık 6 GB). İndirip bu bilgisayara "
                               "kurayım mı? Ollama gerekmez; internetsiz ve sınırsız çalışır.\n\n"
                               "Bilge ile geliştirilmiştir · bilge.gov.tr/license",
                               [("Şimdi değil", "cancel"), ("İndir ve kur", "primary")])
            mem.set_pref("model_offer_off", True)
            if b == 1:
                self._show_panel("settings")
                self._settings._install_engine()

        self._find_w = _Find(self)
        self._find_w.found.connect(_ask)
        self._find_w.start()

    # ── Sistem tepsisi ──────────────────────────────────────────────────────
    def _setup_tray(self):
        from PySide6.QtWidgets import QSystemTrayIcon, QMenu
        self._tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(QApplication.instance().windowIcon(), self)
        self._tray.setToolTip("Göktürk")
        menu = QMenu()
        menu.addAction("Göktürk'ü ac", self._show_from_tray)
        menu.addAction("Alarmlar", self._show_alarm_list)
        menu.addSeparator()
        menu.addAction("Cikis", self._quit_app)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(
            lambda r: self._show_from_tray() if r == QSystemTrayIcon.Trigger else None
        )
        self._tray.show()

    def _show_from_tray(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_app(self):
        self._really_quit = True
        self.close()
        QApplication.instance().quit()

    def _show_alarm_list(self):
        import reminders as rm
        items = rm.list_pending()
        txt = "\n".join(f"{rm.fmt(x['due'])}  —  {x['label']}" for x in items) or "Kurulu alarm yok."
        dialogs.info(self, "Alarmlar", txt)

    def _on_reminder(self, item: dict):
        title = {"alarm": "Alarm", "timer": "Sure doldu", "reminder": "Hatirlatici"}.get(item.get("kind"), "Göktürk")
        label = item.get("label", "")
        if self._tray:
            from PySide6.QtWidgets import QSystemTrayIcon
            self._tray.showMessage(f"Göktürk — {title}", label, QSystemTrayIcon.Information, 15000)
        try:
            import winsound
            for _ in range(3):
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except Exception:
            QApplication.beep()
        if mem.get_pref("voice_reply", False):
            import speech
            speech.speak(f"{title}. {label}")
        self._show_from_tray()
        dialogs.notify(self, title, label or title)

    def _ask_groq_key(self):
        from config import GROQ_API_KEY
        if (mem.get_pref("groq_api_key") or GROQ_API_KEY or "").strip():
            return
        key, ok = dialogs.get_text(
            self, "Groq API anahtarı",
            "Ücretsiz anahtar: console.groq.com > API Keys > Create API Key. "
            "Oluşan anahtarı (gsk_ ile başlar) buraya yapıştır. Yerel Göktürk modeli kuruluysa boş geçebilirsin.",
            password=True, placeholder="gsk_...", ok="Kaydet")
        key = (key or "").strip()
        if ok and key:
            mem.set_pref("groq_api_key", key)
            if not mem.get_pref("groq_model"):
                from config import GROQ_MODEL
                mem.set_pref("groq_model", GROQ_MODEL)

    def _show_panel(self, name: str):
        if name == "artifact":
            self._stack.setCurrentIndex(0)
            self.toggle_artifact()
            return
        idx = {"chat": 0, "files": 2, "settings": 3}.get(name, 0)
        self._stack.setCurrentIndex(idx)

    def toggle_artifact(self, show: bool | None = None):
        vis = (not self._artifact.isVisible()) if show is None else show
        if vis and not self._artifact.isVisible():
            self._artifact.show()
            w = self._chat_split.width()
            self._chat_split.setSizes([int(w * 0.56), int(w * 0.44)])
        elif not vis:
            self._artifact.hide()

    def show_artifact(self, name: str, kind: str, content: str):
        self._stack.setCurrentIndex(0)
        self._artifact.add_artifact(name, kind, content)
        self.toggle_artifact(True)

    def _apply_theme(self):
        th.load()
        QApplication.instance().setStyleSheet(th.build_qss())
        self.left.refresh_theme()
        self.left._paint_user_btn()
        self._artifact.refresh_theme()
        if self._artifact._idx >= 0:
            self._artifact._render()
        self._chat_container._style_header()
        self._chat_container._paint_tabs()
        self._chat_container._paint_status()
        for p in self._chat_container.findChildren(ChatPanel):
            p._style_controls()

    # ── Hesap menüsü işlemleri ───────────────────────────────────────────────
    def _cmd(self, text: str):
        self._show_panel("chat")
        p = self._chat_container.current_panel()
        if p is not None:
            p._run_command(text)

    def _show_usage(self):
        import context
        sessions = mem.list_sessions()
        msgs = toks = 0
        for s_ in sessions:
            for r in mem.get_history_rows(s_["session"], limit=2000):
                msgs += 1
                toks += context.tokens(r["content"])
        p = self._chat_container.current_panel()
        cur = context.usage(p._session, p._system_text())["total"] if p else 0
        dialogs.info(self, "Kullanım",
            f"Sohbet sayısı: {len(sessions)}\nMesaj sayısı: {msgs}\n"
            f"Toplam metin: ~{toks:,} token\nBu sohbetin bağlamı: ~{cur:,} token\n\n".replace(",", ".")
            + "Groq'un günlük ve dakikalık sınırlarını console.groq.com adresinden görebilirsin. "
              "Yerel Göktürk modeli sınırsızdır.")

    def _about(self):
        from config import APP_VERSION
        dialogs.info(self, "Göktürk", f"Sürüm {APP_VERSION}\nGeliştiren: Ahmet Selim Şentürk\n\n"
                     "Göktürk bir yapay zekadır. Hatalı olabilir.")

    def _check_updates(self, manual: bool = False):
        from updater import UpdateCheckWorker, UpdateDialog
        from config import APP_VERSION
        w = UpdateCheckWorker(self)
        self._upd_worker = w
        w.update_available.connect(lambda v, n, u, pg: dialogs.present(UpdateDialog(v, n, u, pg, self)))
        if manual:
            w.no_update.connect(lambda: dialogs.info(self, "Güncelleme", f"Göktürk güncel ({APP_VERSION})."))
            w.check_failed.connect(lambda e: dialogs.info(self, "Güncelleme", f"Kontrol edilemedi: {e[:200]}"))
        w.start()

    def _skills_dialog(self):
        import skills
        from PySide6.QtWidgets import QDialog, QListWidget
        dlg = QDialog(self)
        dlg.setWindowTitle("Beceriler")
        dlg.resize(520, 420)
        v = QVBoxLayout(dlg)
        info = QLabel("Beceriler, Göktürk'ün belirli işlerde uyduğu talimatlardır. Sohbette /ad ile çağırırsın; "
                      "ilgili isteklerde model kendisi de kullanır.")
        info.setWordWrap(True)
        v.addWidget(info)
        lst = QListWidget()
        v.addWidget(lst, 1)

        def doldur():
            lst.clear()
            for s_ in skills.list_skills():
                it = QListWidgetItem(f"/{s_['name']}  ·  {s_['description']}")
                it.setData(Qt.UserRole, s_["name"])
                lst.addItem(it)
        doldur()
        row = QHBoxLayout()
        b_new = QPushButton("Yeni beceri")
        b_url = QPushButton("İnternetten yükle")
        b_del = QPushButton("Sil")
        b_open = QPushButton("Klasörü aç")
        for b in (b_new, b_url, b_del, b_open):
            row.addWidget(b)
        v.addLayout(row)

        def yeni():
            t, ok = dialogs.get_text(dlg, "Yeni beceri", "Beceri ne yapsın? (Göktürk yazar)", ok="Yazdır")
            if ok and t.strip():
                dlg.accept()
                self._show_panel("chat")
                p = self._chat_container.current_panel()
                p._input.setText("/skill oluştur " + t.strip())
                p._send()

        def yukle():
            t, ok = dialogs.get_text(dlg, "İnternetten yükle", "SKILL.md ya da GitHub klasör adresi:", ok="Yükle")
            if ok and t.strip():
                try:
                    n = skills.install(t.strip())
                    dialogs.info(dlg, "Beceriler", f"Yüklendi: /{n}")
                    doldur()
                except Exception as e:
                    dialogs.info(dlg, "Beceriler", f"Yüklenemedi: {e}")

        def sil():
            it = lst.currentItem()
            if it and dialogs.ask(dlg, "Beceriyi sil", f"/{it.data(Qt.UserRole)} silinsin mi?", yes="Sil", danger=True):
                skills.delete(it.data(Qt.UserRole))
                doldur()

        def klasor():
            try:
                __import__("os").startfile(skills.SKILLS_DIR)
            except Exception:
                pass
        b_new.clicked.connect(yeni)
        b_url.clicked.connect(yukle)
        b_del.clicked.connect(sil)
        b_open.clicked.connect(klasor)
        dialogs.present(dlg)
        for p in self._chat_container.findChildren(ChatPanel):
            p._setup_completer()

    def _logout(self):
        if not dialogs.ask(self, "Oturumu kapat",
                           "Kullanıcı adın ve Groq anahtarın silinip Göktürk kapanacak. Sohbetlerin kalır. Emin misin?",
                           yes="Oturumu kapat", danger=True):
            return
        for k in ("user_name", "groq_api_key", "tour_done"):
            mem.set_pref(k, "")
        QApplication.instance().quit()

    def _start_radar(self):
        return                      # uçak haritası kaldırıldı (yerine Türk bayrağı)
        self._radar_w = RadarWorker()
        self._radar_w.done.connect(self._on_radar_data)
        self._radar_w.start()
        self._radar_timer = QTimer(self)
        self._radar_timer.timeout.connect(self._start_radar)
        self._radar_timer.start(120_000)

    def _on_radar_data(self, lat, lon, flights):
        self.left._radar_lat  = lat
        self.left._radar_lon  = lon
        self.left._radar_data = flights
        if hasattr(self.left, "radar_map"):
            self.left.radar_map.update_data(lat, lon, flights)

    def _new_session(self):
        self._stack.setCurrentIndex(0)
        self._chat_container.new_chat()
        self.left.refresh_sessions()

    def _load_session(self, session_id: str):
        self._stack.setCurrentIndex(0)
        self._chat_container.new_chat(session_id)

    def closeEvent(self, event):
        # Kurulu alarm varsa kapatma yerine tepsiye küçül (alarm çalabilsin)
        try:
            import reminders as rm
            if not self._really_quit and self._tray and rm.list_pending():
                event.ignore()
                self.hide()
                self._tray.showMessage(
                    "Göktürk arka planda", "Kurulu alarmlarin icin calismaya devam ediyorum. "
                    "Tamamen kapatmak icin tepsideki ikona sag tikla > Cikis.", 
                    self._tray.MessageIcon.Information, 6000)
                return
        except Exception:
            pass
        try:
            import speech
            speech.stop()
        except Exception:
            pass
        # Worker'ları durdur, uygulama temiz kapansın
        try:
            self._tel_worker.stop()
        except Exception:
            pass
        try:
            self._radar_timer.stop()
        except Exception:
            pass
        event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_tour"):
            self._tour.resize(self.centralWidget().size())


# ── Giriş Noktası ─────────────────────────────────────────────────────────────
def main():
    args = _parse_args()
    mem.init_db()

    # Windows görev çubuğunda Python ikonu yerine Göktürk ikonu görünsün
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Gokturk.App")
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    import os
    from PySide6.QtGui import QIcon
    from config import RES_DIR
    _ico = os.path.join(RES_DIR, "coode.ico")
    if os.path.isfile(_ico):
        app.setWindowIcon(QIcon(_ico))

    th.load()
    app.setStyleSheet(th.build_qss())

    stacked = QStackedWidget()
    stacked.setWindowTitle(APP_NAME)
    stacked.resize(1200, 740)

    def _on_name(user_name: str):
        mem.set_pref("user_name", user_name)
        mem.set_pref("v4_name_asked", True)
        if not args.no_model:
            threading.Thread(target=load_local, daemon=True).start()
        win = MainWindow(user_name, no_model=args.no_model)
        stacked.addWidget(win)
        stacked.setCurrentWidget(win)
        stacked.showMaximized()

    def _after_splash():
        """Splash kapandıktan sonra onboarding veya ana pencereyi göster."""
        saved_name = mem.get_pref("user_name")
        # 4.0: Coode artık Göktürk; güncellemeden sonra adı bir kez yeniden sor
        if saved_name and mem.get_pref("v4_name_asked", False):
            _on_name(saved_name)
            stacked.show()
        else:
            onboard = OnboardingScreen()
            if saved_name:
                onboard._input.setText(saved_name)
            onboard.done.connect(lambda name: (_on_name(name),))
            stacked.addWidget(onboard)
            stacked.setCurrentWidget(onboard)
            stacked.resize(1100, 720)
            stacked.show()

    # Önce logo splash (1 sn), sonra devam
    from splash import SplashScreen
    splash = SplashScreen()
    splash.finished.connect(_after_splash)
    splash.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
