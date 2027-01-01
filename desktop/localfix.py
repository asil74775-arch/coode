# localfix.py — yerel Göktürk modelinin çıktısını toparlar.
# Küçük model bazen cevabını bitirdikten sonra durmaz; araç etiketleri (<tool_call>…),
# sohbet işaretleri (<|im_end|>) ve yarım JSON kalıntıları üretir. Bunlar kullanıcıya gösterilmez.
import json
import re

TOOL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)
JUNK = ("<tool_call>", "</tool_call>", "<|im_end|>", "<|im_start|>", "<|endoftext|>",
        "<tool_response>", "</tool_response>", "<|eot_id|>", "<|end|>")

# Yerel model için daha tutarlı örnekleme (tekrar ve dağılmayı azaltır)
SAMPLING = {"temperature": 0.3, "top_p": 0.9, "repeat_penalty": 1.15}
QWEN_SAMPLING = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.5}


def _smart() -> bool:
    try:
        import engine
        return engine.smart()
    except Exception:
        return False


def sampling() -> dict:
    """Seçili yerel modele uygun örnekleme ayarları."""
    return dict(QWEN_SAMPLING if _smart() else SAMPLING)


def max_tokens(n: int) -> int:
    """Güçlü modeller uzun cevap ve çok adımlı araç kullanımı için daha fazla token alır."""
    return max(n, 4096) if _smart() else min(n, 2048)


STOP = ["<|im_end|>", "<|im_start|>", "<|endoftext|>", "<tool_response>"]
STOP_NO_TOOLS = STOP + ["<tool_call>", "</tool_call>"]


def parse_calls(content: str, known: set) -> list[dict]:
    """Model araç çağrısını düz metin yazdıysa yakalar; yalnızca gerçekten var olan araçlar kabul edilir."""
    calls = []
    for raw in TOOL_RE.findall(content or ""):
        try:
            d = json.loads(raw)
        except Exception:
            continue
        name = d.get("name", "")
        if name not in known:
            continue
        args = d.get("arguments", {})
        calls.append({"id": f"call_{len(calls)}", "type": "function",
                      "function": {"name": name,
                                   "arguments": args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)}})
    return calls


def clean(text: str) -> str:
    """Cevabı ilk kalıntı işaretinde keser, tekrar eden satırları atar."""
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    t = t.lstrip()
    # baştaki işaretleri at
    while True:
        for j in JUNK:
            if t.startswith(j):
                t = t[len(j):].lstrip()
                break
        else:
            break
    cut = min((i for i in (t.find(j) for j in JUNK) if i >= 0), default=-1)
    if cut >= 0:
        t = t[:cut]
    # aynı satır art arda tekrar ediyorsa kes
    out, seen = [], {}
    for line in t.split("\n"):
        k = line.strip()
        if k:
            seen[k] = seen.get(k, 0) + 1
            if seen[k] > 2:
                break
        out.append(line)
    t = "\n".join(out).rstrip()
    # kapanmamış kod bloğu kaldıysa kapat
    if t.count("```") % 2:
        t += "\n```"
    return t.strip()


# ── Bağlam sınırı ────────────────────────────────────────────────────────────
# Yerel sunucunun bağlamı (n_ctx) sınırlı. Uzun sohbet ya da büyük araç çıktısı bunu aşınca
# sunucu 400 "exceed_context_size" döner. Mesajlar gönderilmeden önce sığacak kadar kısaltılır.
_CTX = {"n": 0}


def n_ctx(base: str = "http://127.0.0.1:8089") -> int:
    if _CTX["n"]:
        return _CTX["n"]
    try:
        import requests
        d = requests.get(base + "/props", timeout=3).json()
        n = int((d.get("default_generation_settings") or {}).get("n_ctx") or d.get("n_ctx") or 0)
    except Exception:
        n = 0
    if n:
        _CTX["n"] = n
    return n or 8192


def _toks(x) -> int:
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)
    return len(s) // 3 + 4          # Türkçe için temkinli tahmin


def _msg_toks(m: dict) -> int:
    t = _toks(m.get("content") or "")
    if m.get("tool_calls"):
        t += _toks(m["tool_calls"])
    return t


def _cut(text: str, keep: int) -> str:
    """Uzun metni baştan ve sondan koruyarak kısaltır (keep: yaklaşık token)."""
    chars = max(200, keep * 3)
    if len(text) <= chars:
        return text
    h = chars * 2 // 3
    return text[:h] + "\n…(kısaltıldı)…\n" + text[-(chars - h):]


def fit(messages: list[dict], max_tokens: int, tools=None, ctx: int = 0, scale: float = 1.0) -> list[dict]:
    """Mesajları bağlama sığacak şekilde kısaltır: önce uzun içerikleri, sonra en eski mesajları atar.
    Sistem mesajı ve son kullanıcı mesajı her zaman kalır."""
    ctx = ctx or n_ctx()
    budget = int((ctx - max_tokens - 300 - (_toks(tools) if tools else 0)) * scale)
    budget = max(budget, 600)
    msgs = [dict(m) for m in messages]
    sys_m = msgs[0] if msgs and msgs[0].get("role") == "system" else None
    rest = msgs[1:] if sys_m else msgs
    if sys_m and _msg_toks(sys_m) > budget // 2:
        sys_m["content"] = _cut(sys_m.get("content") or "", budget // 2)
    room = budget - (_msg_toks(sys_m) if sys_m else 0)
    # Tek bir mesaj bağlamın yarısından büyükse (dosya içeriği, komut çıktısı) kısalt
    for m in rest:
        if _msg_toks(m) > room // 2 and isinstance(m.get("content"), str):
            m["content"] = _cut(m["content"], room // 2)
    # En eskiden başlayarak at; araç çağrısı ile cevabını birlikte at
    while len(rest) > 1 and sum(_msg_toks(m) for m in rest) > room:
        rest.pop(0)
        while len(rest) > 1 and rest[0].get("role") == "tool":
            rest.pop(0)
    if rest and sum(_msg_toks(m) for m in rest) > room and isinstance(rest[0].get("content"), str):
        rest[0]["content"] = _cut(rest[0]["content"], max(200, room - 50))
    return ([sys_m] if sys_m else []) + rest


def overflow(err_text: str):
    """Sunucu bağlam hatasıysa (istenen, n_ctx) döner; değilse None."""
    if "exceed_context_size" not in err_text and "context size" not in err_text:
        return None
    try:
        d = json.loads(err_text[err_text.index("{"):]).get("error", {})
        return int(d.get("n_prompt_tokens") or 0), int(d.get("n_ctx") or 0)
    except Exception:
        return 0, 0


def post(url: str, body: dict, headers=None, stream: bool = False, timeout: int = 600):
    """Yerel sunucuya gönderir; bağlam aşılırsa mesajları daha da kısaltıp en fazla 3 kez yeniden dener."""
    import requests
    scale = 1.0
    base = dict(body)
    for _ in range(4):
        b = dict(base)
        b["messages"] = fit(base["messages"], int(b.get("max_tokens") or 1024), b.get("tools"), scale=scale)
        r = requests.post(url, json=b, headers=headers, stream=stream, timeout=timeout)
        if r.status_code != 400:
            return r
        ov = overflow(r.text)
        if ov is None:
            return r
        need, ctx = ov
        if ctx:
            _CTX["n"] = ctx
        base["max_tokens"] = max(512, int(base.get("max_tokens") or 1024) * 3 // 4)
        room = ctx - base["max_tokens"] - 200 if ctx else 0
        scale *= min(0.8, (room / need * 0.9) if need and room > 0 else 0.6)
        r.close()
    return r


def friendly(code: int, text: str) -> str:
    if overflow(text) is not None:
        return "Sohbet yerel modelin belleğine sığmadı. Yeni bir sohbet açıp tekrar dene."
    return f"{code}: {text[:300]}"


# ── İnternet araması (yerel sohbet) ──────────────────────────────────────────
# Küçük yerel model araç çağırmayı güvenilir yapamıyor. Bu yüzden bilgi isteyen sorularda
# uygulama önce kendisi arar, sonuçları sistem mesajına koyar; model bunlara dayanarak cevaplar.
_SELF = re.compile(r"\b(sen|seni|senin|sana|adın|kimsin|nasılsın|merhaba|selam|naber|teşekkür|sağ ?ol|eyvallah|"
                   r"günaydın|iyi geceler)\b", re.I)
_ACIK = re.compile(r"\b(ara|arat|araştır|internet\w*|google|web\w*|güncel|bugün\w*|şu an|son dakika|haber\w*|fiyat\w*|"
                   r"kaç (tl|lira|dolar)|dolar|euro|döviz|altın|borsa|hava durumu|maç\w*|skor\w*|deprem\w*|seçim\w*|"
                   r"202[0-9])\b", re.I)
_BILGI = re.compile(r"(\?\s*$|\b(kimdir|kim|nedir|ne demek|ne zaman|nerede|nereye|neden|niçin|nasıl|kaç|hangi|"
                    r"özetle|anlat|açıkla|hakkında|tarih\w*|bilgi ver|listele)\b)", re.I)
_KOD = re.compile(r"(```|\bdef |\bimport |\bprint\(|\bhata\b.*\bkod|\bkod\w*\b)", re.I)


def needs_search(text: str) -> bool:
    t = (text or "").strip()
    if len(t) < 6 or _KOD.search(t):
        return False
    if _ACIK.search(t):
        return True
    if _SELF.search(t) and len(t.split()) <= 6:
        return False
    return bool(_BILGI.search(t)) and len(t.split()) >= 2


def search_query(text: str) -> str:
    q = re.sub(r"\b(internette|google'?da|webde|ara(t|ştır)?|bana|lütfen|bul|söyle|anlat|açıkla|özetle)\b", " ",
               text or "", flags=re.I)
    q = re.sub(r"\s+", " ", q).strip(" ?.!,")
    return (q or text or "")[:120]


def web_context(query: str, pages: int = 2, per_page: int = 1800) -> tuple[str, list]:
    """Arar, ilk sayfaların metnini de okur. (sistem mesajına eklenecek metin, [(başlık, adres)]) döner."""
    from agent import _search_ddg, _search_bing
    from kod_tools import fetch_url
    res = []
    for eng in (_search_ddg, _search_bing):
        try:
            res = eng(query)
        except Exception:
            res = []
        if res:
            break
    res = [r for r in res if r[1].startswith("http")][:5]
    if not res:
        return "", []
    parts = []
    for i, (t, u, s) in enumerate(res, 1):
        body = ""
        if i <= pages:
            try:
                txt = fetch_url(u)
                if not txt.startswith("Sayfa açılamadı"):
                    body = re.sub(r"\s+", " ", txt)[:per_page]
            except Exception:
                pass
        parts.append(f"[{i}] {t}\nAdres: {u}\nÖzet: {s}" + (f"\nSayfadan: {body}" if body else ""))
    text = ("İnternette \"" + query + "\" için arama yaptın. Sonuçlar aşağıda. Cevabını bu sonuçlara dayandır, "
            "uydurma; sonuçlarda olmayanı bilmiyorsan söyle. Türkçe, düzenli ve kısa yaz. "
            "Kaynak listesi yazma, uygulama ekliyor.\n\n" + "\n\n".join(parts))
    return text, [(t, u) for t, u, _ in res]
