# settings_panel.py — Ayarlar paneli
# Tema toggle (siyah/beyaz), Ollama modeli, ses, hakkında.

from PySide6.QtCore    import Signal, QThread
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QFrame, QComboBox,
    QScrollArea,
)
import theme as th
import memory as mem
from config import OLLAMA_HOST, OLLAMA_MODEL, LOCAL_MODEL, HF_API_URL, HF_API_KEY, GROQ_API_KEY, GROQ_MODEL


class SettingsPanel(QWidget):
    theme_changed = Signal()   # Ana pencere QSS'i yeniden uygulasın

    def __init__(self, user_name: str, parent=None):
        super().__init__(parent)
        self._user = user_name
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("border:none;")
        inner = QWidget()
        lay   = QVBoxLayout(inner)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(16)
        scroll.setWidget(inner)
        outer.addWidget(scroll)

        # ── Tema ──────────────────────────────────────────────────────────────
        lay.addWidget(self._section("Tema"))
        theme_card = self._card()
        tc_lay     = QHBoxLayout(theme_card)

        self._theme_btn = QPushButton()
        self._theme_btn.setFixedHeight(44)
        self._theme_btn.setObjectName("primary")
        self._theme_btn.clicked.connect(self._toggle_theme)
        self._update_theme_btn()
        tc_lay.addWidget(self._theme_btn)

        hint = QLabel("Tema değişince uygulama anında güncellenir.")
        hint.setStyleSheet(f"color:{th.get('muted')}; font-size:11px;")
        tc_lay.addWidget(hint)
        tc_lay.addStretch()
        lay.addWidget(theme_card)

        # ── Groq API ──────────────────────────────────────────────────────────
        lay.addWidget(self._section("Groq API (ücretsiz)"))
        groq_card = self._card()
        gc_lay    = QVBoxLayout(groq_card)

        groq_info = QLabel(
            "console.groq.com'dan ücretsiz API anahtarı al.\n"
            "Yerel Göktürk modeli kurulu değilse Sohbet sekmesi Groq'u kullanır.\n"
            "Araç gerektiren işler (alarm, arama, dosya…) her zaman Groq'taki ajanla çalışır."
        )
        groq_info.setWordWrap(True)
        groq_info.setStyleSheet(f"color:{th.get('text_dim')}; font-size:11px;")
        gc_lay.addWidget(groq_info)

        row_gk = QHBoxLayout()
        lbl_gk = QLabel("API Key:")
        lbl_gk.setFixedWidth(80)
        self._groq_key_input = QLineEdit(mem.get_pref("groq_api_key") or GROQ_API_KEY)
        self._groq_key_input.setPlaceholderText("gsk_xxxx...")
        self._groq_key_input.setEchoMode(QLineEdit.Password)
        row_gk.addWidget(lbl_gk)
        row_gk.addWidget(self._groq_key_input)
        gc_lay.addLayout(row_gk)

        # Modeller: iki sekmenin modeli aynı yerden, aynı Groq listesinden seçilir
        self._groq_model_input = self._model_combo(mem.get_pref("groq_model") or GROQ_MODEL)
        self._pb_model_input   = self._model_combo(mem.get_pref("pb_model") or "", "Model seç ya da yaz")
        for label, combo in (("Sohbet modeli:", self._groq_model_input),
                             ("Projebot modeli:", self._pb_model_input)):
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFixedWidth(110)
            row.addWidget(lbl)
            row.addWidget(combo, stretch=1)
            gc_lay.addLayout(row)
        models_hint = QLabel("Sohbet modeli, yerel Göktürk modeli kurulu değilken kullanılır. "
                             "Projebot modeli Projebot sekmesinde kullanılır.")
        models_hint.setWordWrap(True)
        models_hint.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        gc_lay.addWidget(models_hint)

        groq_btn_row = QHBoxLayout()
        btn_save_groq = QPushButton("Kaydet")
        btn_save_groq.setObjectName("primary")
        btn_save_groq.clicked.connect(self._save_groq)
        btn_test_groq = QPushButton("Test Et")
        btn_test_groq.clicked.connect(self._test_groq)
        btn_list = QPushButton("Modelleri yenile")
        btn_list.clicked.connect(self._refresh_models)
        groq_btn_row.addWidget(btn_save_groq)
        groq_btn_row.addWidget(btn_test_groq)
        groq_btn_row.addWidget(btn_list)
        groq_btn_row.addStretch()
        gc_lay.addLayout(groq_btn_row)

        self._groq_status = QLabel("")
        self._groq_status.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        gc_lay.addWidget(self._groq_status)
        lay.addWidget(groq_card)

        # ── Yerel model (Sohbet sekmesi) ──────────────────────────────────────
        lay.addWidget(self._section("Yerel model · Sohbet sekmesi"))
        model_card = self._card()
        mc_lay     = QVBoxLayout(model_card)
        local_info = QLabel(
            "Model bu bilgisayarda, internetsiz ve sınırsız çalışır. Ollama gerekmez: aşağıdaki düğme modeli ve "
            "çalıştırıcıyı kendisi indirir. Kuruluysa Sohbet sekmesi önce yerel modeli kullanır, yoksa Groq'a geçer."
        )
        local_info.setWordWrap(True)
        local_info.setStyleSheet(f"color:{th.get('text_dim')}; font-size:11px;")
        mc_lay.addWidget(local_info)

        import engine as _eng
        self._eng_combo = QComboBox()
        for k, m in _eng.MODELS.items():
            self._eng_combo.addItem(m["ad"], k)
        self._eng_combo.setCurrentIndex(max(0, self._eng_combo.findData(_eng.model_key())))
        mc_lay.addWidget(self._eng_combo)
        self._eng_note = QLabel()
        self._eng_note.setWordWrap(True)
        self._eng_note.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        mc_lay.addWidget(self._eng_note)
        self._repo_in = QLineEdit(mem.get_pref("hf_model_repo") or "")
        self._repo_in.setPlaceholderText("Model deposu (boşsa otomatik bulunur): kullaniciadi/Gokturk-Bilge-9B-GGUF")
        self._repo_in.editingFinished.connect(lambda: mem.set_pref("hf_model_repo", self._repo_in.text().strip()))
        mc_lay.addWidget(self._repo_in)
        inst_row = QHBoxLayout()
        self._inst_btn = QPushButton("Seçili modeli indir ve kur")
        self._inst_btn.setObjectName("primary")
        self._inst_btn.clicked.connect(self._install_engine)
        inst_row.addWidget(self._inst_btn)
        inst_row.addStretch()
        mc_lay.addLayout(inst_row)
        self._inst_status = QLabel(self._engine_text())
        self._inst_status.setWordWrap(True)
        self._inst_status.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        mc_lay.addWidget(self._inst_status)
        self._eng_combo.currentIndexChanged.connect(self._engine_model_changed)
        self._engine_model_changed()
        attr = QLabel('Bilge ile geliştirilmiştir · <a href="https://bilge.gov.tr/license">bilge.gov.tr/license</a>')
        attr.setOpenExternalLinks(True)
        attr.setStyleSheet(f"color:{th.get('text_dim')}; font-size:11px;")
        mc_lay.addWidget(attr)
        ol_lbl = QLabel("Ollama ile kullanmak istersen (isteğe bağlı):")
        ol_lbl.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        mc_lay.addWidget(ol_lbl)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Ollama sunucu:"))
        self._host_input = QLineEdit(mem.get_pref("ollama_host") or OLLAMA_HOST)
        row1.addWidget(self._host_input)
        mc_lay.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Model:"))
        self._model_input = QLineEdit(mem.get_pref("local_model") or LOCAL_MODEL)
        self._model_input.setPlaceholderText("gokturk-9b")
        row2.addWidget(self._model_input)
        mc_lay.addLayout(row2)

        local_btns = QHBoxLayout()
        btn_save_model = QPushButton("Kaydet")
        btn_save_model.setObjectName("primary")
        btn_save_model.clicked.connect(self._save_model)
        btn_check_local = QPushButton("Kontrol et")
        btn_check_local.clicked.connect(self._check_local)
        local_btns.addWidget(btn_save_model)
        local_btns.addWidget(btn_check_local)
        local_btns.addStretch()
        mc_lay.addLayout(local_btns)
        self._local_status = QLabel("")
        self._local_status.setWordWrap(True)
        self._local_status.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        mc_lay.addWidget(self._local_status)
        lay.addWidget(model_card)

        # ── Projebot sekmesi ──────────────────────────────────────────────────
        lay.addWidget(self._section("Projebot · başka sağlayıcı (isteğe bağlı)"))
        pb_card = self._card()
        pb_lay  = QVBoxLayout(pb_card)
        pb_info = QLabel("Projebot modelini yukarıdan seçersin. Groq dışında bir yer kullanacaksan adresi buraya yaz; "
                         "boşsa Groq ve Groq anahtarın kullanılır. Yerel Ollama için: http://localhost:11434/v1")
        pb_info.setWordWrap(True)
        pb_info.setStyleSheet(f"color:{th.get('text_dim')}; font-size:11px;")
        pb_lay.addWidget(pb_info)
        self._pb_inputs = {}
        for key, label, ph, secret in (("pb_url", "API adresi:", "Boş = Groq", False),
                                       ("pb_key", "API anahtarı:", "Boş = Groq anahtarın", True)):
            row = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFixedWidth(90)
            inp = QLineEdit(mem.get_pref(key) or "")
            inp.setPlaceholderText(ph)
            if secret:
                inp.setEchoMode(QLineEdit.Password)
            row.addWidget(lbl)
            row.addWidget(inp)
            pb_lay.addLayout(row)
            self._pb_inputs[key] = inp
        pb_btns = QHBoxLayout()
        btn_pb_save = QPushButton("Kaydet")
        btn_pb_save.setObjectName("primary")
        btn_pb_save.clicked.connect(self._save_pb)
        btn_pb_test = QPushButton("Test et")
        btn_pb_test.clicked.connect(self._test_pb)
        pb_btns.addWidget(btn_pb_save)
        pb_btns.addWidget(btn_pb_test)
        pb_btns.addStretch()
        pb_lay.addLayout(pb_btns)
        self._pb_status = QLabel("")
        self._pb_status.setWordWrap(True)
        self._pb_status.setStyleSheet(f"color:{th.get('text_muted')}; font-size:11px;")
        pb_lay.addWidget(self._pb_status)
        lay.addWidget(pb_card)

        # ── Hugging Face API ──────────────────────────────────────────────────
        lay.addWidget(self._section("Hugging Face API (GPU'suz)"))
        hf_card = self._card()
        hf_lay  = QVBoxLayout(hf_card)

        hf_info = QLabel(
            "4060 GPU'suz sistemler icin HF Spaces uzerindeki Göktürk API'sine baglanabilirsin.\n"
            "HF_API_URL doluysa Ollama yerine HF kullanilir."
        )
        hf_info.setWordWrap(True)
        hf_info.setStyleSheet(f"color:{th.get('muted')}; font-size:11px;")
        hf_lay.addWidget(hf_info)

        row_hf1 = QHBoxLayout()
        lbl_url = QLabel("API URL:")
        lbl_url.setFixedWidth(80)
        self._hf_url_input = QLineEdit(mem.get_pref("hf_api_url") or HF_API_URL)
        self._hf_url_input.setPlaceholderText("https://kullanici-coode-api.hf.space")
        row_hf1.addWidget(lbl_url)
        row_hf1.addWidget(self._hf_url_input)
        hf_lay.addLayout(row_hf1)

        row_hf2 = QHBoxLayout()
        lbl_key = QLabel("HF Token:")
        lbl_key.setFixedWidth(80)
        self._hf_key_input = QLineEdit(mem.get_pref("hf_api_key") or HF_API_KEY)
        self._hf_key_input.setPlaceholderText("hf_xxxx... (opsiyonel)")
        self._hf_key_input.setEchoMode(QLineEdit.Password)
        row_hf2.addWidget(lbl_key)
        row_hf2.addWidget(self._hf_key_input)
        hf_lay.addLayout(row_hf2)

        hf_btn_row = QHBoxLayout()
        btn_save_hf = QPushButton("Kaydet")
        btn_save_hf.setObjectName("primary")
        btn_save_hf.clicked.connect(self._save_hf)
        btn_test_hf = QPushButton("Baglantıyı Test Et")
        btn_test_hf.clicked.connect(self._test_hf)
        hf_btn_row.addWidget(btn_save_hf)
        hf_btn_row.addWidget(btn_test_hf)
        hf_btn_row.addStretch()
        hf_lay.addLayout(hf_btn_row)

        self._hf_status = QLabel("")
        self._hf_status.setStyleSheet(f"color:{th.get('muted')}; font-size:11px;")
        hf_lay.addWidget(self._hf_status)
        lay.addWidget(hf_card)

        # ── Hesap ─────────────────────────────────────────────────────────────
        lay.addWidget(self._section("Hesap"))
        acc_card = self._card()
        ac_lay   = QVBoxLayout(acc_card)

        name_row = QHBoxLayout()
        name_row.addWidget(QLabel("Kullanıcı adı:"))
        name_lbl = QLabel(self._user)
        name_lbl.setStyleSheet(f"color:{th.get('accent')}; font-weight:bold;")
        name_row.addWidget(name_lbl)
        name_row.addStretch()
        ac_lay.addLayout(name_row)

        btn_reset = QPushButton("Yeniden Kur (isim / sunucu değiştir)")
        btn_reset.clicked.connect(self._reset)
        ac_lay.addWidget(btn_reset)
        lay.addWidget(acc_card)

        # ── Hakkında ──────────────────────────────────────────────────────────
        lay.addWidget(self._section("Hakkında"))
        about_card = self._card()
        ab_lay     = QVBoxLayout(about_card)
        from config import APP_VERSION, AUTHOR
        ab_lay.addWidget(QLabel(f"Göktürk v{APP_VERSION}"))
        ab_lay.addWidget(QLabel(f"Geliştirici: {AUTHOR}"))
        attr2 = QLabel('Yerel model: Bilge ile geliştirilmiştir · <a href="https://bilge.gov.tr/license">bilge.gov.tr/license</a>')
        attr2.setOpenExternalLinks(True)
        ab_lay.addWidget(attr2)
        lbl = QLabel("Göktürk bir yapay zekadır. Hatalı olabilir. Kusuruna bakmayın.")
        lbl.setStyleSheet(f"color:{th.get('muted')}; font-size:11px;")
        ab_lay.addWidget(lbl)
        lay.addWidget(about_card)

        lay.addStretch()

    # ── Yardımcı ──────────────────────────────────────────────────────────────
    def _section(self, title: str) -> QLabel:
        lbl = QLabel(title)
        lbl.setStyleSheet(
            f"color:{th.get('text')}; font-size:14px; font-weight:bold; background:transparent;"
        )
        return lbl

    def _card(self) -> QFrame:
        f = QFrame()
        f.setObjectName("card")
        # Yalnızca kartın kendisine: içindeki QLabel'lar (QFrame türevi) çerçeve almasın
        f.setStyleSheet(
            f"QFrame#card{{background:{th.get('surface')}; border:1px solid {th.get('border')}; "
            f"border-radius:20px; padding:6px;}}"
            f"QLabel{{background:transparent; border:none;}}"
        )
        return f

    def _update_theme_btn(self):
        mode = th.get("mode", "dark")
        if mode == "dark":
            self._theme_btn.setText("Aydınlık Mod")
        else:
            self._theme_btn.setText("Karanlık Mod")

    def _toggle_theme(self):
        th.toggle_mode()
        self._update_theme_btn()
        self.theme_changed.emit()

    def _status(self, lbl: QLabel, ok: bool, text: str):
        lbl.setStyleSheet(f"color:{th.get('success') if ok else th.get('error')}; font-size:11px;")
        lbl.setText(text)

    def _save_model(self):
        mem.set_pref("ollama_host",  self._host_input.text().strip() or OLLAMA_HOST)
        mem.set_pref("local_model",  self._model_input.text().strip() or LOCAL_MODEL)
        self._status(self._local_status, True, "Kaydedildi.")
        self._check_local()

    # ── Yerleşik motor (Ollama'sız) ───────────────────────────────────────────
    def _engine_text(self, key: str = "") -> str:
        try:
            import engine
            import os
            p = engine.gguf_path(key)
            if p and engine.server_exe():
                return "Kurulu: " + os.path.basename(p) + (" · kullanılıyor" if (key or engine.model_key()) == engine.model_key() else "")
        except Exception:
            pass
        return "Henüz kurulmadı."

    def _engine_model_changed(self, *_):
        import engine
        key = self._eng_combo.currentData()
        m = engine.MODELS[key]
        note = m["not"]
        try:
            import psutil
            ram = psutil.virtual_memory().total / 1e9
            note += f" Bu bilgisayarda {ram:.0f} GB RAM var."
            if m["moe"] and ram < 30:
                note += " RAM az olduğu için yavaş çalışabilir; Qwen3.5 9B daha uygun olabilir."
        except Exception:
            pass
        self._eng_note.setText(note)
        self._repo_in.setVisible(key == "gokturk")
        if engine.gguf_path(key):
            engine.set_model(key)           # kuruluysa hemen geç
        self._inst_status.setText(self._engine_text(key))

    def _install_engine(self):
        if getattr(self, "_inst_w", None) is not None and self._inst_w.isRunning():
            return
        self._inst_btn.setEnabled(False)
        mem.set_pref("hf_model_repo", self._repo_in.text().strip())
        self._inst_status.setText("Hazırlanıyor...")
        self._inst_w = EngineInstallWorker(self._eng_combo.currentData())
        self._inst_w.progress.connect(lambda pct, t: self._inst_status.setText(t))
        self._inst_w.done.connect(self._install_done)
        self._inst_w.start()

    def _install_done(self, ok: bool, text: str):
        self._inst_btn.setEnabled(True)
        self._status(self._inst_status, ok, text)
        if ok:
            self._check_local()

    def _check_local(self):
        from llm import local_available, local_model_name
        name = local_model_name()
        try:
            import engine
            if engine.installed(force=True):
                self._status(self._local_status, True, f"{engine.model_label()} yerleşik motorla kurulu (Ollama gerekmez).")
                return
        except Exception:
            pass
        if local_available(force=True):
            self._status(self._local_status, True, f"{name} kurulu. Sohbet sekmesi yerel modeli kullanıyor.")
        else:
            self._status(self._local_status, False,
                         f"{name} bulunamadı. Ollama açık mı, model 'ollama create {name}' ile kuruldu mu? "
                         "Kurulana kadar Sohbet sekmesi Groq'u kullanır.")

    def _pb_values(self) -> dict:
        v = {k: w.text().strip() for k, w in self._pb_inputs.items()}
        v["pb_model"] = self._pb_model_input.currentText().strip()
        return v

    def _model_combo(self, current: str, placeholder: str = "") -> QComboBox:
        cb = QComboBox()
        cb.setEditable(True)
        cb.setInsertPolicy(QComboBox.NoInsert)
        if placeholder:
            cb.lineEdit().setPlaceholderText(placeholder)
        cached = mem.get_pref("groq_models_cache", []) or []
        for m in cached:
            cb.addItem(m)
        cb.setCurrentText(current)
        return cb

    def _refresh_models(self):
        """Groq'taki sohbet modellerini iki listeye de doldurur."""
        import requests
        key = self._groq_key_input.text().strip() or mem.get_pref("groq_api_key") or ""
        if not key:
            self._status(self._groq_status, False, "Önce Groq anahtarını gir.")
            return
        try:
            r = requests.get("https://api.groq.com/openai/v1/models",
                             headers={"Authorization": f"Bearer {key}"}, timeout=10)
            r.raise_for_status()
            skip = ("whisper", "guard", "tts", "embed", "distil")
            ids = sorted(m["id"] for m in r.json().get("data", [])
                         if not any(x in m["id"].lower() for x in skip))
        except Exception as e:
            self._status(self._groq_status, False, f"Model listesi alınamadı: {str(e)[:60]}")
            return
        mem.set_pref("groq_models_cache", ids)
        for cb in (self._groq_model_input, self._pb_model_input):
            cur = cb.currentText()
            cb.clear()
            cb.addItems(ids)
            cb.setCurrentText(cur)
        self._status(self._groq_status, True, f"{len(ids)} model listelendi.")

    def _save_pb(self):
        v = self._pb_values()
        if not v["pb_model"]:
            self._status(self._pb_status, False, "Model adı boş.")
            return
        for k in ("pb_model", "pb_url"):
            mem.set_pref(k, v[k])
        if v["pb_key"]:
            mem.set_pref("pb_key", v["pb_key"])
        self._status(self._pb_status, True, f"Kaydedildi: {v['pb_model']} · {v['pb_url'] or 'Groq'}")

    def _test_pb(self):
        from llm import _chat_url, groq_key, test_endpoint
        v = self._pb_values()
        if not v["pb_model"]:
            self._status(self._pb_status, False, "Model adı boş.")
            return
        key = v["pb_key"] or mem.get_pref("pb_key") or ("" if v["pb_url"] else groq_key())
        err = test_endpoint(_chat_url(v["pb_url"]), key, v["pb_model"])
        self._status(self._pb_status, err is None, err or "Projebot bağlantısı başarılı.")

    def showEvent(self, event):
        """Ayarlar her açıldığında kayıtlı değerleri yeniden yükle
        (ilk açılışta girilen anahtar burada da görünsün)."""
        super().showEvent(event)
        from config import GROQ_MODEL as _GM
        key = mem.get_pref("groq_api_key") or GROQ_API_KEY or ""
        if not self._groq_key_input.hasFocus():
            self._groq_key_input.setText(key)
            self._groq_model_input.setCurrentText(mem.get_pref("groq_model") or _GM)
        if key:
            self._groq_status.setStyleSheet(f"color:{th.get('success')}; font-size:11px;")
            self._groq_status.setText(f"Kayitli anahtar: {key[:6]}...{key[-4:]}")

    def _save_groq(self):
        key   = self._groq_key_input.text().strip()
        model = self._groq_model_input.currentText().strip() or GROQ_MODEL
        if not key:
            self._groq_status.setStyleSheet(f"color:{th.get('error')}; font-size:11px;")
            self._groq_status.setText("Anahtar bos — mevcut anahtar korunuyor.")
            return
        mem.set_pref("groq_api_key", key)
        mem.set_pref("groq_model",   model)
        mem.set_pref("pb_model",     self._pb_model_input.currentText().strip())
        self._groq_status.setStyleSheet(f"color:{th.get('success')}; font-size:11px;")
        self._groq_status.setText(f"Kaydedildi: {key[:6]}...{key[-4:]}")

    def _test_groq(self):
        key   = self._groq_key_input.text().strip()
        model = self._groq_model_input.currentText().strip() or GROQ_MODEL
        if not key:
            self._groq_status.setText("API key bos!")
            return
        try:
            from groq import Groq
            client = Groq(api_key=key)
            resp   = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": "Merhaba, cevap ver: 1+1 kac?"}],
                max_tokens=300,
            )
            from widgets import clean_ai_text
            ans = clean_ai_text(resp.choices[0].message.content or "")
            self._groq_status.setStyleSheet(f"color:{th.get('success')}; font-size:11px;")
            self._groq_status.setText(f"Baglanti basarili! Cevap: {ans[:40]}")
        except Exception as e:
            self._groq_status.setStyleSheet(f"color:{th.get('error')}; font-size:11px;")
            self._groq_status.setText(f"Hata: {str(e)[:80]}")

    def _save_hf(self):
        mem.set_pref("hf_api_url", self._hf_url_input.text().strip())
        mem.set_pref("hf_api_key", self._hf_key_input.text().strip())
        self._hf_status.setText("Kaydedildi.")

    def _test_hf(self):
        import requests
        url = (self._hf_url_input.text().strip() or "").rstrip("/")
        key = self._hf_key_input.text().strip()
        if not url:
            self._hf_status.setText("URL bos!")
            return
        try:
            headers = {}
            if key:
                headers["Authorization"] = f"Bearer {key}"
            r = requests.get(f"{url}/health", headers=headers, timeout=8)
            if r.status_code == 200:
                self._hf_status.setStyleSheet(f"color:{th.get('success')}; font-size:11px;")
                self._hf_status.setText("Baglanti basarili!")
            else:
                self._hf_status.setStyleSheet(f"color:{th.get('error')}; font-size:11px;")
                self._hf_status.setText(f"Hata: HTTP {r.status_code}")
        except Exception as e:
            self._hf_status.setStyleSheet(f"color:{th.get('error')}; font-size:11px;")
            self._hf_status.setText(f"Baglanilamadi: {e}")

    def _reset(self):
        mem.set_pref("user_name", None)
        from PySide6.QtWidgets import QApplication
        from onboarding import OnboardingScreen
        # Ana pencereyi kapat, onboarding aç
        for w in QApplication.topLevelWidgets():
            w.close()
        ob = OnboardingScreen()
        ob.show()


class EngineInstallWorker(QThread):
    """llama.cpp çalıştırıcısını ve Göktürk GGUF modelini indirir."""
    progress = Signal(int, str)
    done     = Signal(bool, str)

    def __init__(self, key: str = ""):
        super().__init__()
        self._key = key

    def run(self):
        try:
            import engine
            engine.install_all(lambda p, t: self.progress.emit(p, t), key=self._key)
            self.done.emit(True, f"Kuruldu. Sohbet sekmesi artık {engine.model_label()} modelini kullanır (Ollama gerekmez).")
        except Exception as e:
            self.done.emit(False, f"Kurulamadı: {str(e)[:200]}")
