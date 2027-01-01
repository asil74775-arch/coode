# engine.py — Yerleşik yerel model motoru (Ollama gerekmez)
#
# Göktürk'ün yerel modeli (Bilge 9B tabanlı, GGUF) llama.cpp'nin llama-server programıyla
# bu bilgisayarda çalışır. Uygulama gerekenleri kendisi indirir:
#   1. llama-server  → GitHub'daki llama.cpp sürümünden (Windows: Vulkan, olmazsa CPU)
#   2. Model (GGUF)  → Hugging Face'teki "Gokturk-Bilge-9B-GGUF" deposundan
# Sunucu 127.0.0.1:8089'da OpenAI uyumlu /v1/chat/completions sunar.
#
# Bilge ile geliştirilmiştir: https://bilge.gov.tr/license

import glob
import json
import os
import platform
import subprocess
import sys
import threading
import time
import urllib.request
import zipfile

import memory as mem
from config import DATA_DIR

ENGINE_DIR = os.path.join(DATA_DIR, "engine")
MODELS_DIR = os.path.join(DATA_DIR, "models")
PORT       = 8089
BASE_URL   = f"http://127.0.0.1:{PORT}"
CHAT_URL   = BASE_URL + "/v1/chat/completions"
STOP = ["<|im_end|>", "<|im_start|>"]
MODEL_NAME = "gokturk-9b"
HF_REPO_NAME = "Gokturk-Bilge-9B-GGUF"
ATTRIBUTION = "Bilge ile geliştirilmiştir"
LICENSE_URL = "https://bilge.gov.tr/license"
_UA = {"User-Agent": "GokturkApp"}

# Kurulabilir yerel modeller. "zeki" modeller araçları (ajan, bilgisayar kullanma) güvenilir kullanır.
# moe: uzman katmanlar sistem belleğinde tutulur, 8 GB ekran kartında büyük model çalışır.
MODELS = {
    "qwen36_35b": {"ad": "Qwen3.6 35B-A3B", "repo": "unsloth/Qwen3.6-35B-A3B-GGUF",
                   "pick": ["ud-iq4_xs", "iq4_xs", "ud-q4_k_xl", "q4_k_m"], "moe": True, "zeki": True, "ctx": 32768,
                   "not": "En zeki seçenek; ajan ve bilgisayar kullanma için önerilir. Yaklaşık 18 GB indirir, "
                          "ekran kartı (8 GB) ile sistem belleğini birlikte kullanır. En az 32 GB RAM önerilir."},
    "qwen35_9b":  {"ad": "Qwen3.5 9B", "repo": "unsloth/Qwen3.5-9B-GGUF",
                   "pick": ["ud-q4_k_xl", "q4_k_m"], "moe": False, "zeki": True, "ctx": 32768,
                   "not": "Hızlı; tamamen ekran kartında çalışır (yaklaşık 6 GB). 16 GB RAM yeterli."},
    "gokturk":    {"ad": "Göktürk 9B", "repo": "", "pick": ["q4_k_m"], "moe": False, "zeki": False, "ctx": 16384,
                   "not": "Bilge 9B tabanlı kendi modelin (yaklaşık 6 GB). Bilge ile geliştirilmiştir."},
}


def model_key() -> str:
    k = mem.get_pref("engine_model", "gokturk") or "gokturk"
    return k if k in MODELS else "gokturk"


def model_label(key: str = "") -> str:
    return MODELS[key or model_key()]["ad"]


def smart() -> bool:
    """Seçili yerel model araçları güvenilir kullanabilir mi?"""
    return MODELS[model_key()]["zeki"]


def set_model(key: str):
    if key in MODELS and key != model_key():
        mem.set_pref("engine_model", key)
        stop()
        _inst["t"] = 0.0


_proc = None
_lock = threading.Lock()
_health = {"t": 0.0, "ok": False}


# ── Dosyalar ─────────────────────────────────────────────────────────────────
def gguf_path(key: str = "") -> str:
    key = key or model_key()
    p = (mem.get_pref("gguf_path" if key == "gokturk" else f"gguf_path_{key}") or "").strip()
    if p and os.path.isfile(p):
        return p
    if key != "gokturk":
        files = sorted(glob.glob(os.path.join(MODELS_DIR, key, "*.gguf")))
        return files[0] if files else ""
    files = sorted(glob.glob(os.path.join(MODELS_DIR, "*.gguf")), key=os.path.getsize, reverse=True)
    return files[0] if files else ""


def server_exe() -> str:
    name = "llama-server.exe" if os.name == "nt" else "llama-server"
    hits = glob.glob(os.path.join(ENGINE_DIR, "**", name), recursive=True)
    return hits[0] if hits else ""


_inst = {"t": 0.0, "ok": False}


def installed(force: bool = False) -> bool:
    """Model ve sunucu programı bu bilgisayarda var mı? (diski sık taramamak için 15 sn önbellekli)"""
    now = time.time()
    if force or now - _inst["t"] > 15:
        _inst.update(t=now, ok=bool(gguf_path() and server_exe()))
    return _inst["ok"]


def running(force: bool = False) -> bool:
    now = time.time()
    if not force and now - _health["t"] < 4:
        return _health["ok"]
    ok = False
    try:
        with urllib.request.urlopen(BASE_URL + "/health", timeout=1.5) as r:
            ok = r.status == 200
    except Exception:
        ok = False
    _health.update(t=now, ok=ok)
    return ok


# ── Sunucu ───────────────────────────────────────────────────────────────────
def _attempts(key: str) -> list[list[str]]:
    """Sunucuyu açma denemeleri, en hızlıdan en garantiye."""
    m = MODELS[key]
    ctx = int(mem.get_pref(f"engine_ctx_{key}", m["ctx"]) or m["ctx"])
    if m["moe"]:
        # 1) llama.cpp belleğe göre kendisi yerleştirsin  2) uzmanlar RAM'de, geri kalanı ekran kartında  3) yalnız işlemci
        return [["-c", str(ctx)],
                ["-c", str(ctx), "-ngl", "99", "--cpu-moe"],
                ["-c", "16384", "-ngl", "99", "--cpu-moe"],
                ["-c", "8192", "-ngl", "0"]]
    gpu = str(mem.get_pref("engine_gpu_layers", 99))
    out = [["-c", str(ctx), "-ngl", gpu]]
    if ctx > 8192:
        out.append(["-c", "8192", "-ngl", gpu])
    out.append(["-c", "8192", "-ngl", "0"])
    return out


def start(timeout: float = 300) -> bool:
    """Sunucu çalışmıyorsa başlatır ve model yüklenene kadar bekler. Açılamazsa daha hafif ayarlarla dener."""
    global _proc
    if running(force=True):
        return True
    with _lock:
        if running(force=True):
            return True
        key = model_key()
        exe, model = server_exe(), gguf_path(key)
        if not exe or not model:
            return False
        import localfix
        localfix._CTX["n"] = 0
        base = [exe, "-m", model, "--host", "127.0.0.1", "--port", str(PORT), "--jinja", "--alias", MODEL_NAME]
        tpl = os.path.join(MODELS_DIR, "chat_template.jinja")
        if key == "gokturk" and os.path.isfile(tpl):
            base += ["--chat-template-file", tpl]
        if key != "gokturk" and not mem.get_pref("engine_think", False):
            base += ["--chat-template-kwargs", '{"enable_thinking": false}']   # düşünme kapalı: hızlı cevap
        tries = _attempts(key)
        first = min(int(mem.get_pref(f"engine_try_{key}", 0) or 0), len(tries) - 1)
        t0 = time.time()
        for i in range(first, len(tries)):
            if _proc is None or _proc.poll() is not None:
                flags = 0x08000000 if os.name == "nt" else 0      # CREATE_NO_WINDOW
                log = open(os.path.join(ENGINE_DIR, "server.log"), "w", encoding="utf-8", errors="replace")
                _proc = subprocess.Popen(base + tries[i], cwd=os.path.dirname(exe), stdout=log, stderr=subprocess.STDOUT,
                                         stdin=subprocess.DEVNULL, creationflags=flags)
            while time.time() - t0 < timeout:
                if _proc.poll() is not None:
                    break                       # açılamadı: sıradaki ayarla dene
                if running(force=True):
                    mem.set_pref(f"engine_try_{key}", i)
                    return True
                time.sleep(1.0)
            else:
                return False
            _proc = None
        return False


def stop():
    global _proc
    if _proc is not None and _proc.poll() is None:
        try:
            _proc.terminate()
        except Exception:
            pass
    _proc = None


import atexit
atexit.register(stop)


# ── İndirme ──────────────────────────────────────────────────────────────────
def _json(url: str, headers: dict | None = None):
    req = urllib.request.Request(url, headers={**_UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def _download(url: str, dest: str, progress=None, label: str = ""):
    """Kaldığı yerden devam eden indirme. progress(yüzde, metin)."""
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    headers = dict(_UA)
    if have:
        headers["Range"] = f"bytes={have}-"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        if have and r.status != 206:
            have = 0
        total = have + int(r.headers.get("Content-Length") or 0)
        mode = "ab" if have else "wb"
        done, last = have, 0.0
        with open(part, mode) as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if progress and time.time() - last > 0.5:
                    last = time.time()
                    pct = int(done * 100 / total) if total else 0
                    progress(pct, f"{label} %{pct} ({done / 1e9:.2f} / {total / 1e9:.2f} GB)")
    os.replace(part, dest)


def _asset_pattern() -> list[str]:
    sysname = platform.system().lower()
    if sysname == "windows":
        return ["bin-win-vulkan-x64.zip", "bin-win-cpu-x64.zip", "bin-win-avx2-x64.zip"]
    if sysname == "darwin":
        return ["bin-macos-arm64.tar.gz" if platform.machine().lower() in ("arm64", "aarch64") else "bin-macos-x64.tar.gz"]
    return ["bin-ubuntu-vulkan-x64.tar.gz", "bin-ubuntu-x64.tar.gz"]


_LC = "https://github.com/ggml-org/llama.cpp"


def _find_server_asset() -> dict:
    """Bu bilgisayara uyan llama.cpp paketini bulur.

    llama.cpp her sürümü "ön sürüm" (prerelease) olarak yayınlar; bu yüzden /releases/latest kullanılmaz.
    1) GitHub API: son sürümler içinde dosyaları yüklenmiş ilk sürüm.
    2) API kullanılamazsa (istek sınırı vb.): sürüm akışından (releases.atom) etiket alınıp
       indirme adresi doğrudan kurulur."""
    pats = _asset_pattern()
    err = ""
    try:
        rels = _json("https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=10",
                     {"Accept": "application/vnd.github+json"})
        if isinstance(rels, dict):
            err = rels.get("message", "")
            rels = []
        for rel in rels:
            if rel.get("draft"):
                continue
            assets = rel.get("assets", [])
            for pat in pats:
                a = next((a for a in assets if a["name"].endswith(pat)), None)
                if a:
                    return {"name": a["name"], "browser_download_url": a["browser_download_url"]}
    except Exception as e:
        err = str(e)
    try:
        import re
        req = urllib.request.Request(_LC + "/releases.atom", headers=_UA)
        with urllib.request.urlopen(req, timeout=30) as r:
            feed = r.read().decode("utf-8", "replace")
        tags = list(dict.fromkeys(re.findall(r"/releases/tag/([A-Za-z0-9._-]+)", feed)))
        for tag in tags[:4]:
            for pat in pats:
                name = f"llama-{tag}-{pat}"
                url = f"{_LC}/releases/download/{tag}/{name}"
                try:
                    rq = urllib.request.Request(url, headers={**_UA, "Range": "bytes=0-0"})
                    with urllib.request.urlopen(rq, timeout=30):
                        return {"name": name, "browser_download_url": url}
                except Exception as e:
                    err = err or str(e)
    except Exception as e:
        err = err or str(e)
    raise RuntimeError("llama.cpp paketi indirilemedi" + (f" ({err})" if err else "") +
                       ". İnternet bağlantını kontrol edip birkaç dakika sonra tekrar dene.")


def install_server(progress=None) -> str:
    if server_exe():
        return server_exe()
    os.makedirs(ENGINE_DIR, exist_ok=True)
    asset = _find_server_asset()
    zpath = os.path.join(ENGINE_DIR, asset["name"])
    _download(asset["browser_download_url"], zpath, progress, "Motor indiriliyor")
    if zpath.endswith(".zip"):
        with zipfile.ZipFile(zpath) as z:
            z.extractall(ENGINE_DIR)
    else:
        import tarfile
        with tarfile.open(zpath) as t:
            t.extractall(ENGINE_DIR, filter="data")
    os.remove(zpath)
    exe = server_exe()
    if exe and os.name != "nt":
        os.chmod(exe, 0o755)
    if not exe:
        raise RuntimeError("llama-server paketten çıkmadı.")
    _inst["t"] = 0.0
    return exe


def find_model_repo() -> str:
    """Eğitilen modelin Hugging Face deposu: Ayarlar'daki değer ya da ada göre arama."""
    repo = (mem.get_pref("hf_model_repo") or "").strip()
    if repo:
        return repo
    try:
        hits = _json(f"https://huggingface.co/api/models?search={HF_REPO_NAME}&sort=lastModified&direction=-1&limit=20")
        for h in hits:
            mid = h.get("id") or h.get("modelId") or ""
            if mid.split("/")[-1].lower() == HF_REPO_NAME.lower():
                return mid
    except Exception:
        pass
    return ""


def install_model(progress=None, repo: str = "", key: str = "") -> str:
    key = key or model_key()
    m = MODELS[key]
    if key != "gokturk":
        repo = m["repo"]
    repo = repo or find_model_repo()
    if not repo:
        raise RuntimeError("Göktürk modeli Hugging Face'te henüz yok. Colab eğitimi bitince burada görünür.")
    info = _json(f"https://huggingface.co/api/models/{repo}")
    ggufs = [s["rfilename"] for s in info.get("siblings", [])
             if s["rfilename"].endswith(".gguf") and "mmproj" not in s["rfilename"].lower()]
    if not ggufs:
        raise RuntimeError(f"{repo} deposunda GGUF dosyası yok.")
    name = ""
    for pat in m["pick"]:
        hit = sorted(g for g in ggufs if pat in os.path.basename(g).lower())
        if hit:
            name = hit[0]
            break
    name = name or ggufs[0]
    # Büyük modeller parçalı olabilir (…-00001-of-00003.gguf): hepsi indirilir
    import re
    sp = re.search(r"-(\d{5})-of-(\d{5})\.gguf$", name)
    parts = sorted(g for g in ggufs if sp and g.startswith(name[:sp.start()]) and g.endswith(f"-of-{sp.group(2)}.gguf")) \
        if sp else [name]
    folder = MODELS_DIR if key == "gokturk" else os.path.join(MODELS_DIR, key)
    os.makedirs(folder, exist_ok=True)
    first = ""
    for i, part in enumerate(parts, 1):
        dest = os.path.join(folder, os.path.basename(part))
        first = first or dest
        if not os.path.exists(dest):
            label = f"{m['ad']} indiriliyor" + (f" ({i}/{len(parts)})" if len(parts) > 1 else "")
            _download(f"https://huggingface.co/{repo}/resolve/main/{part}", dest, progress, label)
    if key == "gokturk":
        # Sohbet şablonu (GGUF'a gömülmemişse de doğru biçim kullanılsın)
        if any(s["rfilename"] == "chat_template.jinja" for s in info.get("siblings", [])):
            try:
                _download(f"https://huggingface.co/{repo}/resolve/main/chat_template.jinja",
                          os.path.join(MODELS_DIR, "chat_template.jinja"), None, "")
            except Exception:
                pass
        mem.set_pref("gguf_path", first)
        mem.set_pref("hf_model_repo", repo)
    else:
        mem.set_pref(f"gguf_path_{key}", first)
    mem.set_pref(f"engine_try_{key}", 0)
    _inst["t"] = 0.0
    return first


def install_all(progress=None, key: str = "") -> str:
    install_server(progress)
    if key:
        set_model(key)
    path = install_model(progress, key=key)
    if progress:
        progress(100, "Kuruldu. Model ilk mesajda açılır.")
    return path


# ── Sohbet (OpenAI uyumlu akış) ──────────────────────────────────────────────
def stream_chat(messages: list[dict], temperature: float = 0.3, max_tokens: int = 1536):
    import requests
    import localfix
    if not start():
        raise RuntimeError("Yerel model başlatılamadı. Ayarlar > Yerel model'den kurulumu kontrol et.")
    body = {"model": MODEL_NAME, "messages": messages, "stream": True, **localfix.sampling(),
            "max_tokens": localfix.max_tokens(max_tokens), "stop": localfix.STOP_NO_TOOLS}
    with localfix.post(CHAT_URL, body, stream=True) as r:
        if r.status_code >= 400:
            raise RuntimeError(localfix.friendly(r.status_code, r.text))
        for line in r.iter_lines():
            if not line:
                continue
            text = line.decode("utf-8", errors="replace") if isinstance(line, bytes) else line
            if not text.startswith("data:"):
                continue
            raw = text[5:].strip()
            if raw == "[DONE]":
                break
            try:
                tok = json.loads(raw)["choices"][0]["delta"].get("content") or ""
            except Exception:
                continue
            if tok:
                yield tok
