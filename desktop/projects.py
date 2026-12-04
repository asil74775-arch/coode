# projects.py — Projebot'un "Projeler" listesi
#
# Kullanıcı "bunu projelere ekle" dediğinde Projebot cevabının sonuna bir blok yazar:
#   ```proje
#   {"ad": "...", "yarisma": "...", "ozet": "...", "detay": "..."}
#   ```
# Uygulama bu bloğu okur, projeyi kaydeder ve blok yerine kısa bir onay gösterir.
# Araç çağırma (tool use) gerektirmediği için her modelle çalışır.

import json
import re
import time

import memory as mem

BLOCK_RE = re.compile(r"```proje\s*\n(.*?)```", re.S)

PROMPT_RULE = (
    "\n\n## Projeler listesi\n"
    "Kullanıcının 'Projeler' adında kayıtlı proje listesi var. Kullanıcı bir projeyi projelere "
    "eklemeni/kaydetmeni isterse cevabının SONUNA tam olarak şu biçimde bir blok yaz (her proje için ayrı blok):\n"
    "```proje\n"
    "{\"ad\": \"kısa proje adı\", \"yarisma\": \"Deneyap / TEKNOFEST / TÜBİTAK 2204 ...\", "
    "\"ozet\": \"1-2 cümlelik özet\", \"detay\": \"amaç, yöntem, malzemeler, takvim (Markdown)\"}\n"
    "```\n"
    "JSON geçerli olsun. Kullanıcı eklemeni istemedikçe bu bloğu yazma. Bloğun dışında kısaca "
    "'Projelere ekledim' de."
)


def extract(text: str) -> tuple[str, list[dict]]:
    """Cevaptaki proje bloklarını ayıklar. (bloksuz metin, projeler) döner."""
    found = []

    def _take(m):
        try:
            d = json.loads(m.group(1).strip())
        except json.JSONDecodeError:
            return m.group(0)            # bozuksa olduğu gibi bırak
        if not isinstance(d, dict) or not str(d.get("ad", "")).strip():
            return m.group(0)
        d = {k: str(d.get(k, "")).strip() for k in ("ad", "yarisma", "ozet", "detay")}
        found.append(d)
        return ""

    clean = BLOCK_RE.sub(_take, text or "").rstrip()
    return clean, found


def save_all(items: list[dict], session: str = "") -> list[str]:
    names = []
    for d in items:
        d = dict(d, session=session, ts=time.time())
        mem.save_project(d["ad"], d)
        names.append(d["ad"])
    return names


def as_markdown(d: dict) -> str:
    parts = [f"## {d.get('ad', 'Proje')}"]
    if d.get("yarisma"):
        parts.append(f"**Yarışma:** {d['yarisma']}")
    if d.get("ozet"):
        parts.append(d["ozet"])
    if d.get("detay"):
        parts.append(d["detay"])
    return "\n\n".join(parts)
