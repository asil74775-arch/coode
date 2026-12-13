# context.py — bağlam penceresi: token tahmini, sıkıştırma (/compact), dosya ekleri
import json
import re

import memory as mem

# Model başına bağlam penceresi (token)
LOCAL_CTX = 8192          # Modelfile: num_ctx 8192
GROQ_CTX  = 131072
AUTO_DEFAULT = 80         # /autocompact eşiği (%)

ATTACH_RE = re.compile(r"<<ek:([^>]+)>>\n.*?\n<</ek>>", re.S)


def tokens(text: str) -> int:
    """Kaba tahmin: Türkçe ve kodda ~3,5 karakter = 1 token."""
    return int(len(text or "") / 3.5) + 1


def window(opt: dict | None) -> int:
    if opt and opt.get("kind") == "local":
        return LOCAL_CTX
    return GROQ_CTX


# ── Sıkıştırma ────────────────────────────────────────────────────────────────
def _key(session):
    return f"compact_{session}"


def compaction(session: str) -> dict:
    return mem.get_pref(_key(session), {}) or {}


def set_compaction(session: str, upto_id: int, summary: str):
    mem.set_pref(_key(session), {"upto": int(upto_id), "summary": summary})


def model_history(session: str) -> list[dict]:
    """Modele gidecek geçmiş: sıkıştırma özeti + özetten sonraki mesajlar."""
    rows = mem.get_history_rows(session, limit=400)
    c = compaction(session)
    upto = int(c.get("upto", 0) or 0)
    hist = [{"role": r["role"], "content": r["content"]} for r in rows
            if r["id"] > upto and r["role"] in ("user", "assistant")]
    if c.get("summary"):
        hist = [{"role": "user", "content": "[Önceki konuşmanın özeti; buna göre devam et]\n" + c["summary"]},
                {"role": "assistant", "content": "Tamam, özeti aldım. Kaldığımız yerden devam ediyorum."}] + hist
    return hist


def usage(session: str, system_text: str = "") -> dict:
    hist = model_history(session)
    msg_tok = sum(tokens(m["content"]) for m in hist)
    sys_tok = tokens(system_text)
    return {"system": sys_tok, "messages": msg_tok, "total": sys_tok + msg_tok, "count": len(hist),
            "compacted": bool(compaction(session).get("summary"))}


def usage_detail(session: str, system_text: str = "", tools_text: str = "", skills_text: str = "") -> dict:
    """Bağlamı neyin ne kadar kapladığı (tahmini token)."""
    hist = model_history(session)
    summ = att = msg = 0
    for i, m in enumerate(hist):
        c = m["content"] or ""
        if i == 0 and compaction(session).get("summary") and c.startswith("[Önceki konuşmanın özeti"):
            summ += tokens(c)
            continue
        a = sum(tokens(x.group(0)) for x in ATTACH_RE.finditer(c))
        att += a
        msg += max(0, tokens(c) - a)
    sk = tokens(skills_text) if skills_text else 0
    sys_tok = max(0, tokens(system_text) - sk)
    tl = tokens(tools_text) if tools_text else 0
    parts = [("Sistem istemi", sys_tok), ("Beceriler", sk), ("Araç tanımları", tl),
             ("Önceki özet", summ), ("Dosya ekleri", att), ("Mesajlar", msg)]
    return {"parts": parts, "total": sum(v for _, v in parts), "count": len(hist),
            "compacted": bool(compaction(session).get("summary"))}


SUMMARY_PROMPT = (
    "Aşağıdaki konuşmayı, sonradan kaldığı yerden devam edilebilecek şekilde özetle. Türkçe yaz. "
    "Şunları mutlaka koru: kullanıcının amacı ve istekleri, alınan kararlar, yazılan/değişen dosyalar ve "
    "önemli kod parçaları, açık kalan işler, kullanıcının tercihleri. Gereksiz selamlaşmaları at. "
    "Madde madde, en fazla 400 kelime.{odak}\n\n--- KONUŞMA ---\n{metin}"
)


def summary_request(session: str, focus: str = "") -> tuple[list[dict], int]:
    """Özet isteği mesajları ve özetin kapsayacağı son mesaj id'si."""
    rows = mem.get_history_rows(session, limit=400)
    if not rows:
        return [], 0
    c = compaction(session)
    parts = []
    if c.get("summary"):
        parts.append("[Önceki özet]\n" + c["summary"])
    for r in rows:
        if r["id"] > int(c.get("upto", 0) or 0):
            parts.append(("Kullanıcı: " if r["role"] == "user" else "Göktürk: ") + r["content"][:6000])
    metin = "\n\n".join(parts)[-60000:]
    odak = f" Özellikle şuna odaklan: {focus}" if focus else ""
    return [{"role": "user", "content": SUMMARY_PROMPT.format(odak=odak, metin=metin)}], rows[-1]["id"]


# ── Dosya ekleri ─────────────────────────────────────────────────────────────
def attach_block(name: str, content: str) -> str:
    return f"<<ek:{name}>>\n{content}\n<</ek>>"


def display_text(text: str) -> str:
    """Ekranda ek içeriğini gizle, yalnızca adını göster."""
    return ATTACH_RE.sub(lambda m: "" if m.group(1) == "komut" else f"**Ek:** `{m.group(1)}`", text or "").strip()


TEXT_EXT = {".txt", ".md", ".py", ".js", ".ts", ".html", ".css", ".json", ".csv", ".xml", ".yml", ".yaml",
            ".ini", ".cfg", ".toml", ".java", ".kt", ".c", ".cpp", ".h", ".cs", ".go", ".rs", ".php", ".rb",
            ".sh", ".bat", ".ps1", ".sql", ".log", ".ipynb", ".tsx", ".jsx", ".vue", ".swift", ".dart"}


def read_any(path: str, limit: int = 60000) -> str:
    import os
    ext = os.path.splitext(path)[1].lower()
    if ext in TEXT_EXT:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(limit)
    try:
        from file_reader import _read_file
        return _read_file(path)[:limit]
    except Exception as e:
        return f"[Okunamadı: {e}]"
