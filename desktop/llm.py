# llm.py — Model yükleme ve üretim
#
# Sohbet sekmesi öncelik sırası:
#   1. Yerel fine-tune model (config.FINETUNED_MODEL_PATH dolu ise, transformers)
#   2. Yerel Göktürk 9B     (Bilge 9B tabanlı GGUF; Ollama'da "gokturk-9b" ya da yerleşik llama.cpp motoru)
#   3. Groq API             (API key girildiyse)
#   4. Hugging Face API     (config.HF_API_URL dolu ise)
#   5. Ollama               (son çare; yoksa anlaşılır hata)
#
# Projebot sekmesi: kullanıcının eklediği OpenAI uyumlu model (OpenAICompatWorker).
#
# GenerateWorker arayüzü her üç durumda da aynıdır:
#   token    Signal(str)   — her yeni token'da tetiklenir
#   finished Signal(str)   — cevap tamamlandığında
#   error    Signal(str)   — hata durumunda

import json
import threading
import requests
from PySide6.QtCore import QThread, Signal
import memory as mem
from config import (
    SYSTEM_PROMPT, FINETUNED_MODEL_PATH,
    OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_TIMEOUT, LOCAL_MODEL,
    HF_API_URL, HF_API_KEY, HF_TIMEOUT,
    GROQ_API_KEY, GROQ_MODEL,
)

# ── Yerel model (opsiyonel) ───────────────────────────────────────────────────
_tokenizer = None
_model     = None


def load_local():
    global _tokenizer, _model
    if not FINETUNED_MODEL_PATH:
        return False
    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM
        import torch
        _tokenizer = AutoTokenizer.from_pretrained(FINETUNED_MODEL_PATH)
        _model     = AutoModelForCausalLM.from_pretrained(
            FINETUNED_MODEL_PATH,
            torch_dtype=torch.float16,
            device_map="auto",
        )
        _model.eval()
        print("[llm] Yerel model yüklendi.")
        return True
    except Exception as e:
        print(f"[llm] Yerel model yüklenemedi: {e}")
        return False


def unload_local():
    global _tokenizer, _model
    import torch, gc
    _tokenizer = None
    _model     = None
    gc.collect()
    torch.cuda.empty_cache()


# ── Yerel Ollama modeli ───────────────────────────────────────────────────────
import time as _time
_local_cache = {"t": 0.0, "ok": False, "name": "", "busy": False}


def local_model_name() -> str:
    return (mem.get_pref("local_model") or LOCAL_MODEL).strip()


def local_available(force: bool = False) -> bool:
    """Yerel model kullanılabilir mi: Ollama'da kurulu ya da yerleşik motorda (Ollama'sız) hazır."""
    return ollama_has_model(force) or _engine_installed(force)


def _engine_installed(force: bool = False) -> bool:
    try:
        import engine
        return engine.installed(force)
    except Exception:
        return False


def local_kind() -> str:
    """'ollama' | 'engine' | ''"""
    try:
        import engine
        if engine.model_key() != "gokturk" and _engine_installed():
            return "engine"             # seçili hazır model (Qwen) her zaman yerleşik motorda
    except Exception:
        pass
    if ollama_has_model():
        return "ollama"
    return "engine" if _engine_installed() else ""


def _local_label() -> str:
    try:
        import engine
        return engine.model_label()
    except Exception:
        return "Göktürk 9B"


def local_agent_api() -> tuple[str, str]:
    """Yerel modelin araç kullanabilen OpenAI uyumlu ucu: (url, model adı)."""
    kind = local_kind()
    if kind == "ollama":
        host = (mem.get_pref("ollama_host") or OLLAMA_HOST).rstrip("/")
        return host + "/v1/chat/completions", local_model_name()
    if kind == "engine":
        import engine
        return engine.CHAT_URL, engine.MODEL_NAME
    return "", ""


def _ollama_probe(name: str) -> bool:
    try:
        host = mem.get_pref("ollama_host") or OLLAMA_HOST
        tags = requests.get(host + "/api/tags", timeout=1.5).json().get("models", [])
        base = name.split(":")[0]
        return any(m.get("name") == name or m.get("name", "").split(":")[0] == base for m in tags)
    except Exception:
        return False


def _ollama_refresh(name: str):
    ok = _ollama_probe(name)
    _local_cache.update(t=_time.time(), ok=ok, name=name, busy=False)


def ollama_has_model(force: bool = False) -> bool:
    """Ollama çalışıyor ve yerel model kurulu mu?

    Arayüzü dondurmamak için ağ kontrolü arka planda yapılır; önbellekteki son sonuç hemen döner.
    force=True olduğunda (kurulum sonrası gibi) beklenerek kontrol edilir."""
    name = local_model_name()
    if not name:
        return False
    if force:
        _ollama_refresh(name)
        return _local_cache["ok"]
    now = _time.time()
    fresh = _local_cache["name"] == name and now - _local_cache["t"] < 30
    if not fresh and not _local_cache.get("busy"):
        _local_cache["busy"] = True
        if _local_cache["name"] != name:
            _local_cache.update(ok=False, name=name)
        import threading as _th
        _th.Thread(target=_ollama_refresh, args=(name,), daemon=True).start()
    return _local_cache["ok"]


def groq_key() -> str:
    return (mem.get_pref("groq_api_key") or GROQ_API_KEY or "").strip()


# ── Aktif backend tespiti ─────────────────────────────────────────────────────
def _get_backend() -> str:
    """
    Sohbet sekmesinin backend'i: 'local' | 'ollama' | 'groq' | 'hf'
    Öncelik: yerel fine-tune > yerel Göktürk 9B (Ollama ya da yerleşik motor) > Groq > HF > Ollama
    """
    if _model is not None:
        return "local"
    if mem.get_pref("prefer_local", True) and local_available():
        return "ollama"
    groq_key = mem.get_pref("groq_api_key") or GROQ_API_KEY
    if groq_key and groq_key.strip():
        return "groq"
    hf_url = mem.get_pref("hf_api_url") or HF_API_URL
    if hf_url and hf_url.strip():
        return "hf"
    return "ollama"


# ── Mesaj zinciri ─────────────────────────────────────────────────────────────
def build_messages(history: list[dict], user_msg: str) -> list[dict]:
    user_name = (mem.get_pref("user_name") or "Ahmet Selim").strip(" ,.;:")
    prompt = SYSTEM_PROMPT.replace("{user_name}", user_name)
    from datetime import datetime
    _now = datetime.now()
    prompt += f"\n\nSu an: {_now.strftime('%d.%m.%Y %H:%M')} (ISO: {_now.strftime('%Y-%m-%dT%H:%M')}, gun: {['Pazartesi','Sali','Carsamba','Persembe','Cuma','Cumartesi','Pazar'][_now.weekday()]})."
    facts = mem.get_pref("contacts", {}) or {}
    if facts:
        prompt += "\nKayitli kisiler: " + ", ".join(facts.keys())
    try:
        import skills
        prompt += skills.prompt_list()
    except Exception:
        pass
    msgs = [{"role": "system", "content": prompt}]
    msgs.extend(history)                # geçmiş: context.model_history (sıkıştırma özeti dahil)
    msgs.append({"role": "user", "content": user_msg})
    return msgs


# ── Ollama stream ─────────────────────────────────────────────────────────────
def _ollama_stream(messages: list[dict]):
    """Ollama /api/chat endpoint'ine streaming POST atar; token token yield eder."""
    host  = mem.get_pref("ollama_host")  or OLLAMA_HOST
    model = local_model_name() or OLLAMA_MODEL
    url   = f"{host}/api/chat"
    payload = {
        "model":    model,
        "messages": messages,
        "stream":   True,
        "options":  {"temperature": 0.7, "top_p": 0.9},
        "keep_alive": "15m",
    }
    with requests.post(url, json=payload, stream=True, timeout=OLLAMA_TIMEOUT) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            data  = json.loads(line)
            token = data.get("message", {}).get("content", "")
            if token:
                yield token
            if data.get("done"):
                break


# ── HF API stream ─────────────────────────────────────────────────────────────
def _hf_stream(messages: list[dict]):
    """
    HF Spaces'te çalışan Göktürk API sunucusuna streaming POST atar.
    Sunucu SSE (Server-Sent Events) formatında token gönderir:
        data: {"token": "merhaba"}
        data: [DONE]
    """
    hf_url = (mem.get_pref("hf_api_url") or HF_API_URL).rstrip("/")
    hf_key = mem.get_pref("hf_api_key")  or HF_API_KEY

    url     = f"{hf_url}/chat"
    headers = {"Content-Type": "application/json"}
    if hf_key:
        headers["Authorization"] = f"Bearer {hf_key}"

    payload = {
        "messages":    messages,
        "temperature": 0.7,
        "top_p":       0.9,
        "max_tokens":  512,
    }

    with requests.post(url, json=payload, headers=headers,
                       stream=True, timeout=HF_TIMEOUT) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line:
                continue
            # SSE satırı: "data: {...}" veya "data: [DONE]"
            text = line.decode("utf-8") if isinstance(line, bytes) else line
            if not text.startswith("data:"):
                continue
            raw = text[5:].strip()
            if raw == "[DONE]":
                break
            try:
                data  = json.loads(raw)
                token = data.get("token", "")
                if token:
                    yield token
            except json.JSONDecodeError:
                continue


# ── QThread Worker ────────────────────────────────────────────────────────────
class GenerateWorker(QThread):
    token    = Signal(str)
    finished = Signal(str)
    error    = Signal(str)

    def __init__(self, messages: list[dict], backend: str | None = None, model: str | None = None):
        super().__init__()
        self._messages = messages
        self._backend  = backend      # None = otomatik (_get_backend)
        self._model    = model        # Groq için model zorlaması
        self._full     = ""

    def _finish(self):
        self.finished.emit(self._full)

    def run(self):
        try:
            backend = self._backend or _get_backend()
            if backend == "local":
                self._run_local()
            elif backend == "groq":
                self._run_groq()
            elif backend == "hf":
                self._run_hf()
            else:
                self._run_ollama()
        except Exception as e:
            self.error.emit(str(e))

    def _run_groq(self):
        """Groq API — streaming. Hata olursa anlaşılır mesaj verir (Ollama'ya düşmez)."""
        from groq import Groq
        from agent import _friendly_error
        groq_key   = mem.get_pref("groq_api_key") or GROQ_API_KEY
        groq_model = self._model or mem.get_pref("groq_model") or GROQ_MODEL
        try:
            client = Groq(api_key=groq_key, timeout=60)
            kwargs = dict(model=groq_model, messages=self._messages,
                          stream=True, max_tokens=2048, temperature=0.7)
            try:
                stream = client.chat.completions.create(reasoning_format="hidden", **kwargs)
            except Exception as e:
                if "reasoning" not in str(e).lower():
                    raise
                stream = client.chat.completions.create(**kwargs)
            for chunk in stream:
                if not chunk.choices:
                    continue
                tok = chunk.choices[0].delta.content or ""
                if tok:
                    self._full += tok
                    self.token.emit(tok)
            self._finish()
        except Exception as e:
            self.error.emit(_friendly_error(e))

    def _run_engine(self):
        import engine
        try:
            for tok in engine.stream_chat(self._messages):
                self._full += tok
                self.token.emit(tok)
        except Exception as e:
            self.error.emit(f"Yerel model hatası: {str(e)[:200]}")
            return
        self._finish()

    def _run_ollama(self):
        if local_kind() == "engine":
            self._run_engine()          # yerleşik motor (Ollama gerekmez)
            return
        try:
            requests.get((mem.get_pref("ollama_host") or OLLAMA_HOST) + "/api/tags", timeout=3)
        except Exception:
            self.error.emit(
                "Hiçbir model bağlı değil. Ayarlar > Groq API bölümüne ücretsiz API anahtarını "
                "yapıştırıp Kaydet'e bas (console.groq.com) ya da Ayarlar > Yerel model'den Göktürk modelini indir."
            )
            return
        try:
            for tok in _ollama_stream(self._messages):
                self._full += tok
                self.token.emit(tok)
        except requests.HTTPError as e:
            code = e.response.status_code if e.response is not None else 0
            if code == 404:
                self.error.emit(f"Yerel model bulunamadı ({local_model_name()}). "
                                "Ayarlar > Yerel model'den Göktürk modelini indir (Ollama gerekmez) ya da model adını düzelt.")
            else:
                self.error.emit(f"Yerel model hatası ({code}).")
            return
        except requests.RequestException:
            self.error.emit("Yerel modele ulaşılamadı. Ollama açık mı?")
            return
        self._finish()

    def _run_hf(self):
        try:
            for tok in _hf_stream(self._messages):
                self._full += tok
                self.token.emit(tok)
            self._finish()
        except Exception as e:
            # HF başarısız olursa Ollama'ya düş
            print(f"[llm] HF API başarısız ({e}), Ollama'ya geçiliyor...")
            self._full = ""
            self._run_ollama()

    def _run_local(self):
        import torch
        from transformers import TextIteratorStreamer
        inputs   = _tokenizer.apply_chat_template(
            self._messages, return_tensors="pt", add_generation_prompt=True
        ).to(_model.device)
        streamer = TextIteratorStreamer(_tokenizer, skip_prompt=True, skip_special_tokens=True)
        kwargs   = dict(
            input_ids=inputs,
            max_new_tokens=512,
            do_sample=True,
            temperature=0.7,
            streamer=streamer,
        )
        t = threading.Thread(target=_model.generate, kwargs=kwargs, daemon=True)
        t.start()
        for tok in streamer:
            self._full += tok
            self.token.emit(tok)
        self._finish()


class LocalChatWorker(GenerateWorker):
    """Yerel model sohbeti: soru bilgi istiyorsa önce internette arar, sonuçları modele verir."""
    step = Signal(str)

    def __init__(self, messages: list[dict], query: str):
        super().__init__([dict(m) for m in messages], backend="ollama")
        self._query = query
        self._src = []

    def _finish(self):
        # Kaynakları model yazmadıysa uygulama ekler
        if self._src and "http" not in self._full:
            extra = "\n\n**Kaynaklar**\n" + "\n".join(f"- [{t or u}]({u})" for t, u in self._src[:3])
            self._full += extra
            self.token.emit(extra)
        self.finished.emit(self._full)

    def run(self):
        try:
            import localfix
            if mem.get_pref("local_web_search", True) and localfix.needs_search(self._query):
                q = localfix.search_query(self._query)
                self.step.emit(f"web_search  {q[:60]}")
                ctx, self._src = localfix.web_context(q)
                if ctx:
                    if self._messages and self._messages[0].get("role") == "system":
                        self._messages[0]["content"] = (self._messages[0].get("content") or "") + "\n\n" + ctx
                    else:
                        self._messages.insert(0, {"role": "system", "content": ctx})
            self._run_ollama()
        except Exception as e:
            self.error.emit(str(e)[:300])


# ── Sekme bilgisi ─────────────────────────────────────────────────────────────
def backend_label(mode: str = "sohbet") -> str:
    """Sekme başlığında gösterilen kısa model bilgisi."""
    opt = active_option(mode)
    if opt is None:
        return "Model eklenmedi" if mode == "projebot" else "Model bağlı değil"
    if opt["kind"] == "local" and not local_available():
        from config import GROQ_MODEL as _GM
        return f"Groq · {mem.get_pref('groq_model') or _GM} (yerel kapalı)"
    return opt["label"]


# ── Projebot ──────────────────────────────────────────────────────────────────
GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


def _chat_url(base: str) -> str:
    base = (base or "").strip().rstrip("/")
    if not base:
        return GROQ_CHAT_URL
    if not base.startswith(("http://", "https://")):
        base = "https://" + base
    return base if base.endswith("/chat/completions") else base + "/chat/completions"


def projebot_endpoint() -> dict:
    from config import PROJEBOT_MODEL
    url   = (mem.get_pref("pb_url") or "").strip()
    key   = (mem.get_pref("pb_key") or "").strip() or ("" if url else groq_key())
    model = (mem.get_pref("pb_model") or PROJEBOT_MODEL or "").strip()
    api   = _chat_url(url)
    host  = api.split("//", 1)[-1].split("/", 1)[0]
    return {"api": api, "key": key, "model": model, "groq": api == GROQ_CHAT_URL, "host": host}


PROJEBOT_PROMPT = (
    "Sen Projebot'sun: Göktürk'ün proje asistanı. Ahmet Selim Şentürk tarafından geliştirildin. "
    "Konuştuğun kişinin adı {user_name}.\n"
    "Görevin Deneyap, TEKNOFEST, TÜBİTAK 4006, TÜBİTAK 2204 ve benzeri yarışmalar için özgün proje "
    "fikirleri üretmek, fikri geliştirmek, başvuru formu metinlerini yazmak ve projeyi jüri gözüyle değerlendirmek.\n"
    "- Her zaman Türkçe cevap ver. Net ve somut ol; bilmediğin şartname ayrıntısını uydurma, kontrol edilmesini söyle.\n"
    "- Fikirler özgün, uygulanabilir ve öğrencinin seviyesine uygun olsun; malzeme, maliyet ve takvim öner.\n"
    "- Form metinlerinde Amaç, Yöntem, Özgün değer, Yaygın etki, İş planı başlıklarını kullan."
)


def build_projebot_messages(history: list[dict], user_msg: str) -> list[dict]:
    from datetime import datetime
    user_name = (mem.get_pref("user_name") or "Ahmet Selim").strip(" ,.;:")
    prompt = PROJEBOT_PROMPT.replace("{user_name}", user_name)
    prompt += f"\n\nŞu an: {datetime.now().strftime('%d.%m.%Y %H:%M')}."
    import projects as _pr
    prompt += _pr.PROMPT_RULE
    names = [p.get("ad", "") for p in mem.list_projects()[:30]]
    if names:
        prompt += "\nKayıtlı projeler: " + ", ".join(n for n in names if n)
    return [{"role": "system", "content": prompt}, *history[-20:], {"role": "user", "content": user_msg}]


def test_endpoint(api: str, key: str, model: str) -> str | None:
    """Bağlantıyı dener; sorun yoksa None, varsa Türkçe hata döner."""
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    body = {"model": model, "messages": [{"role": "user", "content": "Sadece 'tamam' yaz."}], "max_tokens": 50}
    try:
        r = requests.post(api, json=body, headers=headers, timeout=30)
    except requests.RequestException:
        return "Adrese bağlanılamadı. İnternet bağlantını ve API adresini kontrol et."
    return None if r.ok else _http_error(r.status_code, r.text, model)


def _http_error(code: int, text: str, model: str) -> str:
    if code == 401:
        return "API anahtarı geçersiz."
    if code == 404:
        return f"Model bulunamadı ({model}). Model adını kontrol et."
    if code == 429:
        return "Limit doldu. Biraz bekleyip yeniden dene."
    try:
        msg = json.loads(text).get("error", {}).get("message", "")
    except Exception:
        msg = ""
    return (msg or f"Hata ({code})")[:240]


class OpenAICompatWorker(QThread):
    """Groq, Ollama /v1, OpenRouter vb. her OpenAI uyumlu uç noktaya akışlı istek."""
    token    = Signal(str)
    finished = Signal(str)
    error    = Signal(str)

    def __init__(self, messages: list[dict], api: str, key: str, model: str):
        super().__init__()
        self._messages, self._api, self._key, self._model = messages, api, key, model
        self._full = ""

    def run(self):
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["Authorization"] = f"Bearer {self._key}"
        body = {"model": self._model, "messages": self._messages, "stream": True,
                "max_tokens": 2048, "temperature": 0.7}
        if self._api == GROQ_CHAT_URL:
            body["reasoning_format"] = "hidden"
        try:
            r = requests.post(self._api, json=body, headers=headers, stream=True, timeout=90)
            if r.status_code == 400 and "reasoning" in r.text.lower():
                body.pop("reasoning_format", None)
                r = requests.post(self._api, json=body, headers=headers, stream=True, timeout=90)
            if not r.ok:
                self.error.emit(_http_error(r.status_code, r.text, self._model))
                return
            for line in r.iter_lines():
                if not line:
                    continue
                text = line.decode("utf-8", "ignore") if isinstance(line, bytes) else line
                if not text.startswith("data:"):
                    continue
                raw = text[5:].strip()
                if raw == "[DONE]":
                    break
                try:
                    tok = (json.loads(raw).get("choices") or [{}])[0].get("delta", {}).get("content") or ""
                except json.JSONDecodeError:
                    continue
                if tok:
                    self._full += tok
                    self.token.emit(tok)
            self.finished.emit(self._full)
        except requests.RequestException:
            self.error.emit("Projebot modeline bağlanılamadı. API adresini ve interneti kontrol et.")
        except Exception as e:
            self.error.emit(str(e)[:240])


# ── Yazma çubuğundaki model seçici ────────────────────────────────────────────
def model_options(mode: str = "sohbet") -> list[dict]:
    """Seçilebilir modeller: yerel Göktürk 9B, Sohbet modeli (Groq), Projebot modeli."""
    from config import GROQ_MODEL as _GM
    opts = []
    if local_model_name():
        opts.append({"key": "local", "kind": "local", "model": local_model_name(),
                     "label": "Yerel · " + _local_label(), "ok": local_available()})
    if groq_key():
        gm = mem.get_pref("groq_model") or _GM
        opts.append({"key": "chat", "kind": "groq", "model": gm, "label": f"Groq · {gm}", "ok": True})
    ep = projebot_endpoint()
    if ep["model"] and mode != "kod":
        where = "Groq" if ep["groq"] else ep["host"]
        opts.append({"key": "pb", "kind": "pb", "model": ep["model"], "label": f"{where} · {ep['model']}", "ok": True})
    # Aynı modeli iki kez gösterme (ör. Sohbet ve Projebot modeli aynıysa)
    seen, out = set(), []
    for o in opts:
        sig = (o["kind"] if o["kind"] == "local" else "remote", o["model"], o["label"])
        if sig in seen:
            continue
        seen.add(sig)
        out.append(o)
    return out


def active_option(mode: str = "sohbet") -> dict | None:
    opts = model_options(mode)
    if not opts:
        return None
    key = mem.get_pref(f"active_model_{mode}")
    by_key = {o["key"]: o for o in opts}
    if key in by_key:
        return by_key[key]
    if mode == "projebot":
        return by_key.get("pb") or by_key.get("chat") or opts[0]
    if "local" in by_key and by_key["local"]["ok"]:
        return by_key["local"]
    return by_key.get("chat") or opts[0]


def set_active_option(mode: str, key: str):
    mem.set_pref(f"active_model_{mode}", key)
