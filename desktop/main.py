# main.py — Coode masaüstü uygulaması v3
# Sekmeler: Sohbet · Artifact · Araştırma · Dosya · App Lab · gloWeb · Ayarlar

import sys
import argparse
import threading
from PySide6.QtCore    import Qt, QSize, QTimer, QPoint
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
        title_lbl = QLabel("COODE")
        title_lbl.setStyleSheet(
            f"color:{th.get('text')}; font-size:14px; font-weight:800; "
            f"letter-spacing:3px; background:transparent;"
        )
        ver_lbl = QLabel(f"v{APP_VERSION}")
        ver_lbl.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; "
            f"letter-spacing:1px; background:transparent;"
        )
        title_col.addWidget(title_lbl)
        title_col.addWidget(ver_lbl)
        logo_row.addLayout(title_col)
        logo_row.addStretch()
        lay.addLayout(logo_row)
        lay.addSpacing(14)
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
        lay.addWidget(_nav_btn("Ayarlar",   "◎", lambda: main_win._show_panel("settings")))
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
        lay.addWidget(sec_lbl)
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
        lay.addWidget(self._session_list, stretch=1)
        lay.addSpacing(10)

        # ── Radar ─────────────────────────────────────────────────────────────
        radar_hdr = QHBoxLayout()
        radar_hdr.setContentsMargins(0, 0, 0, 0)
        sec_radar = QLabel("YAKIN UCAKLAR")
        sec_radar.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; font-weight:700; "
            f"letter-spacing:1.5px; background:transparent;"
        )
        radar_hdr.addWidget(sec_radar)
        radar_hdr.addStretch()
        exp_btn = QPushButton("⤢")
        exp_btn.setFixedSize(20, 20)
        exp_btn.setToolTip("Buyut")
        exp_btn.setStyleSheet(
            f"background:transparent; color:{th.get('text_muted')}; "
            f"border:none; font-size:12px;"
        )
        exp_btn.clicked.connect(self._expand_radar)
        radar_hdr.addWidget(exp_btn)
        lay.addLayout(radar_hdr)
        lay.addSpacing(4)

        self.radar_map = RadarMap()
        self.radar_map.setFixedHeight(110)
        self.radar_map.flight_clicked.connect(self._on_flight_click)
        lay.addWidget(self.radar_map)
        lay.addSpacing(12)

        self._radar_lat  = 41.0
        self._radar_lon  = 28.9
        self._radar_data = []

        # ── Telemetri ─────────────────────────────────────────────────────────
        sec_tel = QLabel("SISTEM")
        sec_tel.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:9px; font-weight:700; "
            f"letter-spacing:1.5px; background:transparent;"
        )
        lay.addWidget(sec_tel)
        lay.addSpacing(4)
        self.telemetry_bar = TelemetryBar()
        lay.addWidget(self.telemetry_bar)
        lay.addSpacing(10)

        # ── Kullanıcı adı ─────────────────────────────────────────────────────
        uname_row = QHBoxLayout()
        dot = QLabel("●")
        dot.setStyleSheet(f"color:{th.get('accent')}; font-size:8px; background:transparent;")
        uname_lbl = QLabel(user_name)
        uname_lbl.setStyleSheet(
            f"color:{th.get('text_dim')}; font-size:11px; font-weight:500; background:transparent;"
        )
        uname_row.addWidget(dot)
        uname_row.addWidget(uname_lbl)
        uname_row.addStretch()
        lay.addLayout(uname_row)

        self.refresh_sessions()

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
            item    = QListWidgetItem(name[:26] + ("…" if len(name) > 26 else ""))
            item.setToolTip(name)
            item.setData(Qt.UserRole, s["session"])
            self._session_list.addItem(item)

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
        dlg.exec()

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
        name, ok = QInputDialog.getText(self, "Yeniden Adlandır",
                                        "Yeni isim:", text=item.text())
        if ok and name.strip():
            mem.rename_session(sid, name.strip())
            self.refresh_sessions()

    def _delete_session(self, item, sid):
        r = QMessageBox.question(self, "Sil",
                                 f"Bu sohbet silinsin mi?",
                                 QMessageBox.Yes | QMessageBox.No)
        if r == QMessageBox.Yes:
            mem.delete_session(sid)
            self.refresh_sessions()

    def _on_flight_click(self, flight):
        FlightDetailDialog(flight, self).exec()

    def _expand_radar(self):
        dlg = RadarFullDialog(self._radar_lat, self._radar_lon, self._radar_data, self)
        dlg.exec()


def mode_of(session_id: str) -> str:
    """Oturum kimliğinden sekme: pb… Projebot, kd… Kod, diğerleri Sohbet."""
    s = session_id or ""
    return "projebot" if s.startswith("pb") else "kod" if s.startswith("kd") else "sohbet"


def kod_root() -> str:
    import os
    root = mem.get_pref("kod_root") or os.path.join(os.path.expanduser("~"), "Coode Projeler")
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
        self._chat_view.ai_name = "Projebot" if self._mode == "projebot" else "Coode"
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

        # Input satırı
        input_row = QHBoxLayout()
        input_row.setSpacing(8)

        self._input = QLineEdit()
        self._input.setPlaceholderText(
            {"projebot": "Projebot'a proje fikrini anlat...",
             "kod": "Ne kodlayalım? Örn: hesap makinesi yaz ve çalıştır"}.get(self._mode, "Coode'a bir şey yaz..."))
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

        disclaimer = QLabel("Coode bir yapay zekadır. Hatali olabilir.")
        disclaimer.setAlignment(Qt.AlignCenter)
        disclaimer.setStyleSheet(
            f"color:{th.get('text_muted')}; font-size:10px; background:transparent;"
        )
        ilay.addWidget(disclaimer)
        lay.addWidget(input_wrapper)

    def set_session(self, session_id: str):
        self._session = session_id

    def load_history(self):
        self._chat_view.clear()
        for msg in mem.get_history_rows(self._session):
            self._chat_view.add_bubble(msg["role"], msg["content"], msg["id"])

    def insert_message(self, text: str):
        self._input.setText(text)
        self._send()

    def _send(self):
        text = self._input.text().strip()
        if not text or self._worker:
            return
        self._input.clear()
        mid = mem.save_message(self._session, "user", text)
        self._chat_view.add_bubble("user", text, mid)

        self._stream_buf = ""
        self._agent_steps = []
        self._send_btn.setEnabled(False)
        self._chat_view.add_streaming_bubble()

        history  = mem.get_history(self._session, limit=20)[:-1]

        from llm import (active_option, projebot_endpoint, build_projebot_messages,
                         OpenAICompatWorker, local_available, groq_key as _gk)
        opt = active_option(self._mode)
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

        # ── Sohbet sekmesi: yerel Qwen 9B (varsa) ya da Groq ──
        # Araç gerektiren istekler (alarm, arama, dosya…) Groq'un araç kullanan ajanına gider;
        # düz sohbet yerel model kuruluysa yerelde kalır.
        from agent import should_use_agent, CodeAgentWorker
        from llm import groq_key as _gk
        use_agent = should_use_agent(text) and bool(_gk())
        if opt is not None and opt["kind"] == "local" and local_available():
            use_agent = False          # yerel model seçiliyse düz sohbet yerelde kalır

        if use_agent:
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

    def _send_kod(self, history, text, opt):
        from code_agent import KodAgentWorker, kod_system
        from llm import groq_key as _gk, GROQ_CHAT_URL, local_available, local_model_name
        from config import OLLAMA_HOST, GROQ_MODEL
        root = kod_root()
        if opt is not None and opt["kind"] == "local" and local_available():
            host = mem.get_pref("ollama_host") or OLLAMA_HOST
            api, key, model, groq = host.rstrip("/") + "/v1/chat/completions", "", local_model_name(), False
        elif _gk():
            model = (opt["model"] if opt is not None and opt["kind"] == "groq" else None) \
                or mem.get_pref("groq_model") or GROQ_MODEL
            api, key, groq = GROQ_CHAT_URL, _gk(), True
        else:
            self._on_error("Coodekod için model yok. Yerel coode-9b'yi kur ya da Ayarlar > Groq API'ye anahtar gir.")
            return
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
        box = QMessageBox(self)
        box.setWindowTitle("Komut onayı")
        box.setText("Coode şu komutu çalıştırmak istiyor:")
        box.setInformativeText(cmd)
        run = box.addButton("Çalıştır", QMessageBox.AcceptRole)
        always = box.addButton("Hep izin ver", QMessageBox.YesRole)
        box.addButton("Reddet", QMessageBox.RejectRole)
        box.exec()
        b = box.clickedButton()
        if b is always:
            self._auto_cb.setChecked(True)
            self._worker._auto = True
        if self._worker is not None and hasattr(self._worker, "answer"):
            self._worker.answer(b in (run, always))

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
        if self._mode == "kod" and getattr(self._worker, "tools", None) is not None:
            ch = list(dict.fromkeys(self._worker.tools.changed))
            if ch:
                full += "\n\n**Değişen dosyalar:** " + ", ".join(f"`{c}`" for c in ch)
        shown = full
        if getattr(self, "_agent_steps", None):
            used = ", ".join(sorted(set(x.split("(")[0].split()[0] for x in self._agent_steps)))
            shown = f"*{len(self._agent_steps)} adım: {used}*\n\n{full}"
        self._stream_buf = ""
        mid = mem.save_message(self._session, "assistant", full)
        self._chat_view.finalize_streaming_bubble(shown, mid)
        self._worker = None
        self._send_btn.setEnabled(True)
        self._main.left.refresh_sessions()
        if mem.get_pref("voice_reply", False):
            import speech
            speech.speak(full)

    def _on_error(self, msg):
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
            QMessageBox.information(self, "Coode", "Coode su an cevap yaziyor; bitince tekrar dene.")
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
        for key, label in (("sohbet", "Sohbet"), ("kod", "Coodekod"), ("projebot", "Projebot")):
            b = QPushButton(label)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.clicked.connect(lambda _=False, k=key: self.set_mode(k))
            g.addWidget(b)
            self._tab_btns[key] = b
        h.addWidget(group)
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
            f"QPushButton#tab:hover{{color:{th.get('text')}; background:{th.get('surface3')};}}"
            f"QPushButton#tab:checked{{color:{th.get('accent')}; background:{th.get('accent_glow')}; "
            f"border:1px solid {th.get('accent_dim')};}}"
            f"QLabel{{background:transparent; color:{th.get('text_muted')}; font-size:11px;}}"
        )

    def _paint_tabs(self):
        for k, b in self._tab_btns.items():
            b.setChecked(k == self.mode)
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
class MainWindow(QMainWindow):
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
        self._stack.addWidget(self._chat_container)   # idx 0
        self.left.add_mode_switch(self._chat_container._header)
        self.left.refresh_sessions()

        self._artifact = ArtifactPanel()
        self._stack.addWidget(self._artifact)          # idx 1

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
                lambda: self._chat_container.current_panel().insert_message("Merhaba Coode!")
            )
            self._tour.finished_tour.connect(lambda: mem.set_pref("tour_done", "1"))
            self._tour.show()

        # Telemetri
        self._tel_worker = TelemetryWorker()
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

    # ── Sistem tepsisi ──────────────────────────────────────────────────────
    def _setup_tray(self):
        from PySide6.QtWidgets import QSystemTrayIcon, QMenu
        self._tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self._tray = QSystemTrayIcon(QApplication.instance().windowIcon(), self)
        self._tray.setToolTip("Coode")
        menu = QMenu()
        menu.addAction("Coode'u ac", self._show_from_tray)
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
        QMessageBox.information(self, "Coode alarmlari", txt)

    def _on_reminder(self, item: dict):
        title = {"alarm": "Alarm", "timer": "Sure doldu", "reminder": "Hatirlatici"}.get(item.get("kind"), "Coode")
        label = item.get("label", "")
        if self._tray:
            from PySide6.QtWidgets import QSystemTrayIcon
            self._tray.showMessage(f"Coode — {title}", label, QSystemTrayIcon.Information, 15000)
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
        box = QMessageBox(self)
        box.setWindowTitle(f"Coode — {title}")
        box.setText(label or title)
        box.setStandardButtons(QMessageBox.Ok)
        box.setWindowModality(Qt.NonModal)
        box.show()

    def _ask_groq_key(self):
        from config import GROQ_API_KEY
        if (mem.get_pref("groq_api_key") or GROQ_API_KEY or "").strip():
            return
        key, ok = QInputDialog.getText(
            self, "Groq API anahtari",
            "console.groq.com > API Keys > Create API Key\n"
            "Olusan anahtari (gsk_ ile baslar) buraya yapistir:",
            QLineEdit.Password,
        )
        key = (key or "").strip()
        if ok and key:
            mem.set_pref("groq_api_key", key)
            if not mem.get_pref("groq_model"):
                from config import GROQ_MODEL
                mem.set_pref("groq_model", GROQ_MODEL)

    def _show_panel(self, name: str):
        idx = {"chat": 0, "artifact": 1, "files": 2, "settings": 3}.get(name, 0)
        self._stack.setCurrentIndex(idx)

    def _apply_theme(self):
        th.load()
        QApplication.instance().setStyleSheet(th.build_qss())
        self.left.refresh_theme()
        self._chat_container._style_header()
        self._chat_container._paint_status()

    def _start_radar(self):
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
                    "Coode arka planda", "Kurulu alarmlarin icin calismaya devam ediyorum. "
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

    # Windows görev çubuğunda Python ikonu yerine Coode ikonu görünsün
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Coode.App")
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
        if not args.no_model:
            threading.Thread(target=load_local, daemon=True).start()
        win = MainWindow(user_name, no_model=args.no_model)
        stacked.addWidget(win)
        stacked.setCurrentWidget(win)
        stacked.showMaximized()

    def _after_splash():
        """Splash kapandıktan sonra onboarding veya ana pencereyi göster."""
        saved_name = mem.get_pref("user_name")
        if saved_name:
            _on_name(saved_name)
            stacked.show()
        else:
            onboard = OnboardingScreen()
            onboard.done.connect(lambda name: (_on_name(name),))
            stacked.addWidget(onboard)
            stacked.setCurrentWidget(onboard)
            stacked.show()

    # Önce logo splash (1 sn), sonra devam
    from splash import SplashScreen
    splash = SplashScreen()
    splash.finished.connect(_after_splash)
    splash.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
