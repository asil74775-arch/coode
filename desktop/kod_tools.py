# kod_tools.py — Göktürk Kod sekmesinin araçları (Qt'siz, saf Python)
# Bu dosya hem uygulamada hem Colab eğitim verisinde aynen kullanılır:
# modelin eğitimde gördüğü araçlar ile çalışırken gördüğü araçlar birebir aynı olsun.

import fnmatch
import json
import os
import re
import subprocess
import sys

KOD_SYSTEM = (
    "Sen Göktürk'sün: Ahmet Selim Şentürk'ün yaptığı, kullanıcının bilgisayarında çalışan bir kod asistanısın. "
    "Kullanıcıyla Türkçe konuş, emoji kullanma. Çalışma klasöründeki dosyaları araçlarla okur, yazar, düzenler "
    "ve komut çalıştırırsın. Kurallar: Önce bak, sonra değiştir: bir dosyayı düzenlemeden önce read_file ile oku. "
    "Küçük değişikliklerde edit_file, yeni dosyada write_file kullan. Yazdığın kodu mümkünse run_command ile "
    "çalıştırıp dene; hata çıkarsa düzelt ve tekrar dene. Tahmin etme, araçla kontrol et. İş bitince ne yaptığını "
    "kısaca anlat: hangi dosyalar değişti, nasıl çalıştırılır."
)


def _fn(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": required}}}


KOD_TOOLS = [
    _fn("list_dir", "Çalışma klasöründeki bir klasörün içeriğini listeler.",
        {"path": {"type": "string", "description": "Klasör yolu, kök için ."}}, ["path"]),
    _fn("read_file", "Bir metin dosyasını satır numaralarıyla okur.",
        {"path": {"type": "string", "description": "Dosya yolu"}}, ["path"]),
    _fn("write_file", "Yeni dosya oluşturur ya da dosyanın tamamını yazar.",
        {"path": {"type": "string", "description": "Dosya yolu"},
         "content": {"type": "string", "description": "Dosyanın tam içeriği"}}, ["path", "content"]),
    _fn("edit_file", "Dosyada tek bir metin parçasını değiştirir. old metni dosyada tam olarak bir kez geçmeli.",
        {"path": {"type": "string", "description": "Dosya yolu"},
         "old": {"type": "string", "description": "Değişecek metin, birebir"},
         "new": {"type": "string", "description": "Yerine gelecek metin"}}, ["path", "old", "new"]),
    _fn("search", "Çalışma klasöründeki dosyalarda metin ya da düzenli ifade arar.",
        {"pattern": {"type": "string", "description": "Aranacak metin ya da regex"},
         "glob": {"type": "string", "description": "Dosya süzgeci, örn. *.py (isteğe bağlı)"}}, ["pattern"]),
    _fn("run_command", "Çalışma klasöründe terminal komutu çalıştırır ve çıktısını döner (örn. python main.py, pip install requests).",
        {"command": {"type": "string", "description": "Komut"}}, ["command"]),
]

# İnternet ve bilgisayar araçları (uygulamada açık; eğitim verisi yalnızca yukarıdakileri kullanır)
WEB_TOOLS = [
    _fn("web_search", "İnternette arar; başlık, adres ve özet döner. Güncel bilgi, belge, hata mesajı araştırmak için.",
        {"query": {"type": "string", "description": "Arama sorgusu"}}, ["query"]),
    _fn("fetch_url", "Bir web sayfasını açıp düz metnini okur (belge, makale, README).",
        {"url": {"type": "string", "description": "Tam adres"}}, ["url"]),
    _fn("open_url", "Kullanıcının tarayıcısında bir adres açar.",
        {"url": {"type": "string", "description": "Tam adres"}}, ["url"]),
    _fn("open_app", "Kullanıcının bilgisayarında bir uygulama, dosya ya da klasör açar (örn. notepad, calc, code, explorer, ya da çalışma klasöründeki bir dosya).",
        {"name": {"type": "string", "description": "Uygulama adı ya da dosya yolu"}}, ["name"]),
    _fn("use_skill", "Kayıtlı bir Göktürk becerisinin talimatlarını yükler. İstek bir beceriye uyuyorsa önce bunu çağır.",
        {"name": {"type": "string", "description": "Beceri adı"}}, ["name"]),
]
ALL_TOOLS = KOD_TOOLS + WEB_TOOLS

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def _http(url, data=None, timeout=15):
    import urllib.request
    import urllib.parse
    if data is not None:
        data = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=data, headers={"User-Agent": _UA, "Accept-Language": "tr,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(2_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")


def _strip_html(t):
    import html
    t = re.sub(r"(?is)<(script|style|noscript|svg|head)[^>]*>.*?</\1>", " ", t)
    t = re.sub(r"(?i)<br\s*/?>|</(p|div|li|h[1-6]|tr)>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n\n", t).strip()


def web_search(query: str) -> str:
    import urllib.parse
    out = []
    try:
        body = _http("https://html.duckduckgo.com/html/", {"q": query})
        for m in re.finditer(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</', body, re.S):
            href = m.group(1)
            if "uddg=" in href:
                href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
            out.append((_strip_html(m.group(2)), href, _strip_html(m.group(3))))
    except Exception:
        pass
    if not out:
        try:
            body = _http("https://www.bing.com/search?setlang=tr&q=" + urllib.parse.quote_plus(query))
            for block in re.findall(r'<li class="b_algo".*?</li>', body, re.S):
                a = re.search(r'<h2[^>]*><a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', block, re.S)
                p = re.search(r"<p[^>]*>(.*?)</p>", block, re.S)
                if a:
                    out.append((_strip_html(a.group(2)), a.group(1), _strip_html(p.group(1)) if p else ""))
        except Exception as e:
            return f"Arama yapılamadı: {e}"
    if not out:
        return "Sonuç bulunamadı."
    return "\n\n".join(f"- {t}\n  {u}\n  {s}" for t, u, s in out[:8])


def fetch_url(url: str) -> str:
    if not re.match(r"https?://", url or ""):
        url = "https://" + (url or "")
    try:
        return _cut(_strip_html(_http(url)), 10000)
    except Exception as e:
        return f"Sayfa açılamadı: {e}"

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build", ".idea", ".vscode"}
MAX_OUT = 6000


def _cut(s: str, n: int = MAX_OUT) -> str:
    return s if len(s) <= n else s[: n // 2] + f"\n… ({len(s) - n} karakter kısaltıldı) …\n" + s[-n // 2:]


class KodTools:
    """Çalışma klasörüne kilitli araçlar. Klasör dışına çıkan yollar reddedilir."""

    def __init__(self, root: str, approve=None, timeout: int = 120):
        self.root = os.path.realpath(root)
        self.approve = approve          # approve(command) -> bool ; None = hepsine izin
        self.timeout = timeout
        self.changed = []               # değişen dosyalar

    def _p(self, path: str) -> str:
        path = (path or ".").strip().strip('"')
        full = os.path.realpath(os.path.join(self.root, path))
        if full != self.root and not full.startswith(self.root + os.sep):
            raise ValueError("Çalışma klasörünün dışına erişilemez: " + path)
        return full

    def _rel(self, full: str) -> str:
        return os.path.relpath(full, self.root).replace("\\", "/")

    # ── araçlar ──
    def list_dir(self, path="."):
        d = self._p(path)
        if not os.path.isdir(d):
            return f"Klasör yok: {path}"
        rows = []
        for name in sorted(os.listdir(d), key=lambda n: (not os.path.isdir(os.path.join(d, n)), n.lower())):
            if name in SKIP_DIRS:
                continue
            f = os.path.join(d, name)
            if os.path.isdir(f):
                rows.append(name + "/")
            else:
                rows.append(f"{name}  ({os.path.getsize(f)} B)")
        return "\n".join(rows[:300]) or "(boş klasör)"

    def read_file(self, path):
        f = self._p(path)
        if not os.path.isfile(f):
            return f"Dosya yok: {path}"
        with open(f, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
        return _cut("\n".join(f"{i + 1:4}| {l}" for i, l in enumerate(lines)) or "(boş dosya)", 12000)

    def write_file(self, path, content):
        f = self._p(path)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        existed = os.path.exists(f)
        with open(f, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        self.changed.append(self._rel(f))
        return f"{'Güncellendi' if existed else 'Oluşturuldu'}: {self._rel(f)} ({len(content.splitlines())} satır)"

    def edit_file(self, path, old, new):
        f = self._p(path)
        if not os.path.isfile(f):
            return f"Dosya yok: {path}"
        with open(f, encoding="utf-8", errors="replace") as fh:
            s = fh.read()
        n = s.count(old)
        if n == 0:
            return "Hata: old metni dosyada bulunamadı. Önce read_file ile dosyayı oku, metni birebir kopyala."
        if n > 1:
            return f"Hata: old metni {n} kez geçiyor. Daha uzun, tek geçen bir parça ver."
        with open(f, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(s.replace(old, new, 1))
        self.changed.append(self._rel(f))
        return f"Düzenlendi: {self._rel(f)}"

    def search(self, pattern, glob=""):
        try:
            rx = re.compile(pattern)
        except re.error:
            rx = re.compile(re.escape(pattern))
        hits = []
        for dp, dns, fns in os.walk(self.root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for fn in fns:
                if glob and not fnmatch.fnmatch(fn, glob):
                    continue
                full = os.path.join(dp, fn)
                try:
                    if os.path.getsize(full) > 1_000_000:
                        continue
                    with open(full, encoding="utf-8") as fh:
                        for i, line in enumerate(fh, 1):
                            if rx.search(line):
                                hits.append(f"{self._rel(full)}:{i}: {line.rstrip()[:200]}")
                                if len(hits) >= 80:
                                    return "\n".join(hits) + "\n… (ilk 80 sonuç)"
                except Exception:
                    continue
        return "\n".join(hits) or "Sonuç yok."

    def run_command(self, command):
        if self.approve is not None and not self.approve(command):
            return "Kullanıcı bu komutu onaylamadı."
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        try:
            r = subprocess.run(command, shell=True, cwd=self.root, capture_output=True, stdin=subprocess.DEVNULL, timeout=self.timeout,
                               env=env, creationflags=0x08000000 if sys.platform == "win32" else 0)
        except subprocess.TimeoutExpired:
            return f"Zaman aşımı: komut {self.timeout} saniyede bitmedi."
        dec = lambda b: b.decode("utf-8", errors="replace") if b else ""
        out = (dec(r.stdout) + ("\n" + dec(r.stderr) if r.stderr else "")).strip()
        return _cut(f"çıkış kodu {r.returncode}\n{out}" if out else f"çıkış kodu {r.returncode} (çıktı yok)")

    # ── internet ve bilgisayar ──
    def web_search(self, query):
        return web_search(query)

    def fetch_url(self, url):
        return fetch_url(url)

    def open_url(self, url):
        import webbrowser
        if not re.match(r"https?://", url or ""):
            url = "https://" + (url or "")
        webbrowser.open(url)
        return f"Tarayıcıda açıldı: {url}"

    def open_app(self, name):
        name = (name or "").strip()
        local = os.path.join(self.root, name)
        target = local if os.path.exists(local) else name
        try:
            if sys.platform == "win32":
                os.startfile(target)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", target])
            else:
                subprocess.Popen(["xdg-open", target])
            return f"Açıldı: {name}"
        except Exception as e:
            return f"Açılamadı ({name}): {e}"

    def use_skill(self, name):
        try:
            import skills
        except Exception:
            return "Beceri sistemi bu ortamda yok."
        s = skills.get(name)
        if not s:
            have = ", ".join(x["name"] for x in skills.list_skills()) or "yok"
            return f"'{name}' adında beceri yok. Kayıtlı beceriler: {have}"
        return skills.as_instructions(s)

    def run(self, name: str, args: dict) -> str:
        fn = getattr(self, name, None) if name in {t["function"]["name"] for t in ALL_TOOLS} else None
        if fn is None:
            return f"Bilinmeyen araç: {name}"
        try:
            return fn(**{k: v for k, v in (args or {}).items()
                         if k in KOD_PARAMS[name]})
        except TypeError as e:
            return f"Eksik ya da hatalı parametre: {e}"
        except Exception as e:
            return f"Hata: {e}"


KOD_PARAMS = {t["function"]["name"]: set(t["function"]["parameters"]["properties"]) for t in KOD_TOOLS + WEB_TOOLS}


def parse_args(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        return json.loads(raw or "{}")
    except Exception:
        return {}
