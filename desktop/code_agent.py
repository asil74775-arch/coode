# code_agent.py — Göktürk Kod sekmesi: bilgisayarda kod yazan ajan (Groq ya da yerel Ollama)
import json
import re
import threading

import requests
from PySide6.QtCore import QThread, Signal

from kod_tools import KOD_SYSTEM, ALL_TOOLS, KodTools, parse_args

TOOL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def kod_system(root: str) -> str:
    try:
        import skills
        extra = skills.prompt_list()
    except Exception:
        extra = ""
    return (KOD_SYSTEM + " İnternette arama (web_search), sayfa okuma (fetch_url), tarayıcıda adres açma (open_url) "
            "ve bilgisayarda uygulama/dosya açma (open_app) araçların da var." + extra + f"\n\nÇalışma klasörü: {root}")


class OneShotWorker(QThread):
    """Tek seferlik, araçsız istek (özet, beceri yazımı vb.)."""
    finished = Signal(str)
    error    = Signal(str)

    def __init__(self, messages, api, key, model, groq=True, max_tokens=2048):
        super().__init__()
        self._m, self._api, self._key, self._model, self._groq, self._max = messages, api, key, model, groq, max_tokens

    def run(self):
        try:
            body = {"model": self._model, "messages": self._m, "temperature": 0.3, "max_tokens": self._max}
            if self._groq:
                body["reasoning_format"] = "hidden"
            h = {"Content-Type": "application/json"}
            if self._key:
                h["Authorization"] = f"Bearer {self._key}"
            r = requests.post(self._api, json=body, headers=h, timeout=180)
            if r.status_code >= 400:
                raise RuntimeError(f"{r.status_code}: {r.text[:300]}")
            t = r.json()["choices"][0]["message"].get("content") or ""
            self.finished.emit(re.sub(r"<think>.*?</think>", "", t, flags=re.S).strip())
        except Exception as e:
            self.error.emit(str(e)[:300])


class KodAgentWorker(QThread):
    step     = Signal(str)
    token    = Signal(str)          # ChatPanel ile uyum için (kullanılmıyor)
    finished = Signal(str)
    error    = Signal(str)
    ask      = Signal(str)          # komut onayı iste

    MAX_STEPS = 30

    def __init__(self, messages, api: str, key: str, model: str, root: str,
                 auto_approve: bool = False, groq: bool = True):
        super().__init__()
        self._msgs = [dict(m) for m in messages]
        self._api, self._key, self._model, self._groq = api, key, model, groq
        self._root = root
        self._auto = auto_approve
        self._answer = False
        self._ev = threading.Event()
        self._stop = False
        self.tools = KodTools(root, approve=self._approve)
        # Groq dışındaki yerel uçlar (yerleşik motor ya da Ollama)
        self._local = (not groq) and any(h in api for h in ("127.0.0.1", "localhost"))

    # UI'dan çağrılır
    def answer(self, ok: bool):
        self._answer = ok
        self._ev.set()

    def stop(self):
        self._stop = True
        self._ev.set()

    def _approve(self, cmd: str) -> bool:
        if self._auto:
            return True
        self._ev.clear()
        self.ask.emit(cmd)
        self._ev.wait()
        return self._answer and not self._stop

    def _post(self, msgs, tools=True):
        body = {"model": self._model, "messages": msgs, "temperature": 0.3, "max_tokens": 4096}
        if tools:
            body.update(tools=ALL_TOOLS, tool_choice="auto")
        if self._groq:
            body["reasoning_format"] = "hidden"
        if self._local:
            import localfix
            body.update(localfix.sampling())
            body["max_tokens"] = localfix.max_tokens(2048)
            body["stop"] = localfix.STOP if tools else localfix.STOP_NO_TOOLS
        h = {"Content-Type": "application/json"}
        if self._key:
            h["Authorization"] = f"Bearer {self._key}"
        if self._local:
            import localfix
            r = localfix.post(self._api, body, headers=h)
            if r.status_code >= 400:
                raise RuntimeError(localfix.friendly(r.status_code, r.text))
        else:
            r = requests.post(self._api, json=body, headers=h, timeout=600)
        if r.status_code >= 400:
            raise RuntimeError(f"{r.status_code}: {r.text[:400]}")
        return r.json()["choices"][0]["message"]

    def run(self):
        try:
            if ":8089/" in self._api:          # yerleşik motor: gerekirse başlat
                import engine
                self.step.emit("Yerel model açılıyor")
                if not engine.start():
                    raise RuntimeError("Yerel model başlatılamadı. Ayarlar > Yerel model'den kurulumu kontrol et.")
            self.finished.emit(self._loop())
        except Exception as e:
            s = str(e)
            if "401" in s[:4]:
                s = "API anahtarı geçersiz. Ayarlar > Groq API'den kontrol et."
            elif "404" in s[:4]:
                s = f"Model bulunamadı ({self._model}). Ayarlar'dan model adını kontrol et."
            elif "429" in s[:4]:
                s = "Groq limiti doldu, biraz bekleyip tekrar dene ya da yerel modele geç."
            elif "Connection" in s or "Max retries" in s:
                s = "Modele bağlanılamadı. Yerel modelse Ollama açık mı bak."
            self.error.emit(s[:400])

    def _loop(self) -> str:
        msgs = list(self._msgs)
        for _ in range(self.MAX_STEPS):
            if self._stop:
                return "Durduruldu."
            try:
                m = self._post(msgs)
            except RuntimeError as e:
                if "tool_use_failed" in str(e) or "failed to call" in str(e).lower():
                    msgs.append({"role": "user", "content": "Araç çağrın bozuktu. JSON argümanları düzgün vererek tekrar dene."})
                    m = self._post(msgs)
                else:
                    raise
            calls = m.get("tool_calls") or []
            content = m.get("content") or ""
            if self._local:
                # Yerel model: yalnızca gerçek araçlar; araç çağrısını düz metin yazdıysa yakala, kalıntıları temizle
                import localfix
                known = {t["function"]["name"] for t in ALL_TOOLS}
                calls = [c for c in calls if c.get("function", {}).get("name") in known]
                if not calls:
                    calls = localfix.parse_calls(content, known)
                content = localfix.clean(content)
            if not calls:
                return content.strip() or "(boş cevap)"
            for i, c in enumerate(calls):
                c.setdefault("id", f"call_{i}")
                c.setdefault("type", "function")
            msgs.append({"role": "assistant", "content": content, "tool_calls": calls})
            for c in calls:
                name = c["function"]["name"]
                args = parse_args(c["function"].get("arguments"))
                short = (args.get("path") or args.get("command") or args.get("pattern") or args.get("query")
                         or args.get("url") or args.get("name") or "")
                self.step.emit(f"{name}  {str(short)[:60]}")
                out = self.tools.run(name, args)
                msgs.append({"role": "tool", "tool_call_id": c["id"], "content": out})
        msgs.append({"role": "user", "content": "Adım sınırı doldu. Şu ana kadar yaptıklarını kısaca özetle."})
        return (self._post(msgs, tools=False).get("content") or "").strip()
