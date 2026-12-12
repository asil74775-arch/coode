"""İndirim Botu - Windows masaüstü uygulaması.

Sitenin (GitHub Pages) kendisini kendi penceresinde açar; böylece site
güncellendikçe uygulama da güncel kalır. Anahtar ve ayarlar kapatınca
silinmesin diye %APPDATA%\\IndirimBotu altında saklanır.
"""
from __future__ import annotations

import os
import sys
import urllib.request
from pathlib import Path

import webview

SITE = "https://asil74775-arch.github.io/coode/indirim/"
SURUM = "1.1.0"


def veri_klasoru() -> str:
    kok = os.environ.get("APPDATA") or str(Path.home())
    yol = Path(kok) / "IndirimBotu"
    yol.mkdir(parents=True, exist_ok=True)
    return str(yol)


def kaynak(ad: str) -> str | None:
    """PyInstaller paketinin içindeki ya da yanındaki dosya."""
    for kok in (getattr(sys, "_MEIPASS", None), os.path.dirname(os.path.abspath(__file__))):
        if kok and os.path.exists(os.path.join(kok, ad)):
            return os.path.join(kok, ad)
    return None


def internet_var() -> bool:
    try:
        urllib.request.urlopen(SITE, timeout=8)
        return True
    except Exception:
        return False


CEVRIMDISI = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<style>
  body{{margin:0;height:100vh;display:grid;place-items:center;background:#eaf5ee;color:#0f1f16;font:16px/1.5 system-ui,"Segoe UI",sans-serif}}
  @media (prefers-color-scheme:dark){{body{{background:#06110b;color:#e9f5ee}}}}
  .kutu{{text-align:center;max-width:420px;padding:32px}}
  h1{{font-size:24px;margin:0 0 8px}} p{{opacity:.75;margin:0 0 20px}}
  button{{border:0;border-radius:999px;padding:12px 24px;font:500 15px inherit;color:#fff;cursor:pointer;
    background:radial-gradient(120% 140% at 28% 12%,#4ade80,#16a34a 46%,#166534)}}
</style></head><body><div class="kutu">
<h1>İnternet bağlantısı yok</h1>
<p>İndirim Botu fiyatları internetten aldığı için bağlantı gerekiyor. Bağlantını kontrol edip tekrar dene.</p>
<button onclick="location.href='{SITE}'">Tekrar dene</button>
</div></body></html>"""


def main() -> None:
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True  # "Satıcıya git" normal tarayıcıda açılsın
    webview.settings["ALLOW_DOWNLOADS"] = True
    pencere = dict(title="İndirim Botu", width=1220, height=860, min_size=(420, 640),
                   background_color="#eaf5ee", text_select=True)
    if internet_var():
        webview.create_window(url=SITE, **pencere)
    else:
        webview.create_window(html=CEVRIMDISI, **pencere)
    webview.start(
        private_mode=False,
        storage_path=veri_klasoru(),
        user_agent=None if os.environ.get("INDIRIM_UA_KAPALI") else
        f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
        f"Chrome/131.0 Safari/537.36 Edg/131.0 IndirimBotuMasaustu/{SURUM}",
        icon=kaynak("indirim.ico"),
    )


if __name__ == "__main__":
    main()
