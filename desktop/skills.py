# skills.py — Göktürk becerileri (skill): Claude'daki gibi SKILL.md dosyaları
# Her beceri data/skills/<ad>/SKILL.md dosyasıdır:
#   ---
#   name: kisa-ad
#   description: Ne zaman kullanılacağı (model buna bakarak seçer)
#   ---
#   Talimatlar (markdown)
import os
import re
import urllib.request

try:
    from config import DATA_DIR
except Exception:                       # Colab gibi config olmayan ortamlar
    DATA_DIR = os.path.join(os.path.expanduser("~"), ".coode")

SKILLS_DIR = os.path.join(DATA_DIR, "skills")
os.makedirs(SKILLS_DIR, exist_ok=True)

BLOCK_RE = re.compile(r"```skill\s*\n(.*?)```", re.S)

CREATE_PROMPT = (
    "Kullanıcı yeni bir Göktürk becerisi (skill) oluşturmak istiyor. Tarif:\n\n{tarif}\n\n"
    "Bu tarife göre bir beceri yaz. Beceri, ileride bu işle ilgili bir istek gelince modelin uyacağı "
    "talimatlardır: adımlar, kurallar, çıktı biçimi, gerekirse örnekler. Türkçe yaz, emoji kullanma.\n"
    "Cevabında önce bir cümleyle ne yaptığını söyle, sonra beceriyi TAM OLARAK şu biçimde ver:\n"
    "```skill\n---\nname: kisa-ad-tireli\ndescription: Ne işe yarar ve ne zaman kullanılır, tek cümle\n---\n"
    "# Başlık\n\nTalimatlar...\n```"
)


def slug(name: str) -> str:
    tr = str.maketrans("çğıöşüÇĞİÖŞÜ ", "cgiosuCGIOSU-")
    s = re.sub(r"[^a-z0-9-]", "", (name or "").translate(tr).lower())
    return re.sub(r"-+", "-", s).strip("-")[:40] or "beceri"


def parse(text: str) -> dict | None:
    """SKILL.md metninden {name, description, body}."""
    text = (text or "").strip().lstrip("﻿")
    m = re.match(r"---\s*\n(.*?)\n---\s*\n?(.*)", text, re.S)
    if not m:
        return None
    meta, body = m.group(1), m.group(2).strip()
    def field(k):
        f = re.search(rf"^{k}\s*:\s*(.+)$", meta, re.M)
        return f.group(1).strip().strip('"\'') if f else ""
    name, desc = slug(field("name")), field("description")
    if not name or not body:
        return None
    return {"name": name, "description": desc, "body": body}


def save(name: str, description: str, body: str) -> str:
    name = slug(name)
    d = os.path.join(SKILLS_DIR, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(f"---\nname: {name}\ndescription: {description.strip()}\n---\n\n{body.strip()}\n")
    return name


def list_skills() -> list[dict]:
    out = []
    for n in sorted(os.listdir(SKILLS_DIR)):
        p = os.path.join(SKILLS_DIR, n, "SKILL.md")
        if os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                d = parse(f.read())
            if d:
                d["name"] = n
                out.append(d)
    return out


def get(name: str) -> dict | None:
    name = slug(name)
    for s in list_skills():
        if s["name"] == name:
            return s
    return None


def delete(name: str) -> bool:
    import shutil
    d = os.path.join(SKILLS_DIR, slug(name))
    if os.path.isdir(d):
        shutil.rmtree(d)
        return True
    return False


def _raw_url(url: str) -> list[str]:
    """GitHub sayfa adreslerini ham dosya adresine çevir; klasörse SKILL.md'yi dene."""
    url = url.strip()
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/(blob|tree)/([^/]+)/?(.*)", url)
    if m:
        user, repo, kind, branch, path = m.groups()
        base = f"https://raw.githubusercontent.com/{user}/{repo}/{branch}/{path}".rstrip("/")
        return [base] if path.lower().endswith(".md") else [base + "/SKILL.md"]
    m = re.match(r"https?://github\.com/([^/]+)/([^/#?]+)/?$", url)
    if m:
        user, repo = m.groups()
        return [f"https://raw.githubusercontent.com/{user}/{repo}/{b}/SKILL.md" for b in ("main", "master")]
    if url.lower().endswith(".md") or "raw" in url:
        return [url]
    return [url.rstrip("/") + "/SKILL.md", url]


def install(url: str) -> str:
    """İnternetten beceri yükle (SKILL.md adresi, GitHub dosya/klasör/repo adresi)."""
    last = ""
    for u in _raw_url(url):
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "GokturkApp"})
            with urllib.request.urlopen(req, timeout=15) as r:
                text = r.read(400_000).decode("utf-8", errors="replace")
            d = parse(text)
            if d:
                return save(d["name"], d["description"], d["body"])
            last = "Dosya SKILL.md biçiminde değil (--- name/description --- başlığı yok)."
        except Exception as e:
            last = str(e)
    raise RuntimeError(last or "Beceri indirilemedi.")


def from_reply(text: str) -> tuple[str, list[str]]:
    """Model cevabındaki ```skill bloklarını kaydet; (temiz metin, kaydedilen adlar)."""
    names = []
    for raw in BLOCK_RE.findall(text or ""):
        d = parse(raw)
        if d:
            names.append(save(d["name"], d["description"], d["body"]))
    return BLOCK_RE.sub("", text or "").strip(), names


def prompt_list() -> str:
    """Sistem istemine eklenecek beceri listesi (yalnızca ad + açıklama; gövde gerekince yüklenir)."""
    ss = list_skills()
    if not ss:
        return ""
    rows = "\n".join(f"- {s['name']}: {s['description']}" for s in ss)
    return ("\n\nKullanılabilir beceriler (istek bunlardan birine uyuyorsa önce use_skill ile talimatını yükle "
            "ve ona uy):\n" + rows)


def as_instructions(s: dict) -> str:
    return f"[Beceri: {s['name']}]\n{s['body']}"
