"""Akakçe'den fiyat okuma yardımcıları.

Akakçe Türkiye'deki satıcıların (Trendyol, Hepsiburada, Amazon, MediaMarkt,
n11 ...) fiyatlarını tek sayfada karşılaştırır. Bu modül:
  - arama sonuçlarını,
  - ürün sayfasındaki en ucuz satıcıyı ve doğrudan mağaza linkini,
  - son 6 ayın fiyat değişim tablosunu,
  - ürün özelliklerini (çıkış yılı dahil)
okur.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import time
import urllib.parse

import requests

TABAN = "https://www.akakce.com"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36"
)
_oturum = requests.Session()
_oturum.headers.update({"User-Agent": UA, "Accept-Language": "tr-TR,tr;q=0.9"})
_son_istek = 0.0


def _getir(url: str) -> str:
    """Siteyi yormamak için istekler arasında en az 1.5 sn bekler."""
    global _son_istek
    bekle = 1.5 - (time.time() - _son_istek)
    if bekle > 0:
        time.sleep(bekle)
    for deneme in range(3):
        try:
            r = _oturum.get(url, timeout=30)
            r.encoding = "utf-8"
            _son_istek = time.time()
            if r.status_code == 200:
                return r.text
        except requests.RequestException:
            pass
        time.sleep(5 * (deneme + 1))
    raise RuntimeError(f"Sayfa alınamadı: {url}")


def _tl(metin: str) -> float | None:
    """'70.499<i>,00 TL</i>' gibi bir metni 70499.0 sayısına çevirir."""
    t = re.sub(r"<[^>]+>|<!--.*?-->", "", metin)
    m = re.search(r"([\d.]+)\s*,\s*(\d{2})", t) or re.search(r"([\d.]+)", t)
    if not m:
        return None
    tam = m.group(1).replace(".", "")
    kurus = m.group(2) if m.lastindex and m.lastindex >= 2 else "00"
    try:
        return float(f"{tam}.{kurus}")
    except ValueError:
        return None


def _mutlak(href: str) -> str:
    if href.startswith("//"):
        return "https:" + href
    return urllib.parse.urljoin(TABAN, href)


def link_duzelt(metin: str) -> str | None:
    """Yapıştırılan Akakçe linkini tam adrese çevirir; link değilse None.

    'akakce.com/...', 'www.akakce.com/...', 'http://...' ya da sonunda ?ref= gibi
    ekler olan linkleri de kabul eder.
    """
    m = re.search(r"(?:https?://)?(?:www\.|m\.)?akakce\.com(/[^\s?#]*,\d+\.html)", metin.strip())
    return TABAN + m.group(1) if m else None


def _liste_ogeleri(sayfa: str) -> list[dict]:
    """Arama ve 'fiyatı düşenler' listelerindeki ürün kartlarını okur."""
    sonuc = []
    for parca in re.split(r"<li data-pr=", sayfa)[1:]:
        parca = parca.split("</li>", 1)[0]
        href = re.search(r'href="([^"]*,\d+\.html)"', parca)
        ad = re.search(r'<h3 class="pn_v8">(.*?)</h3>', parca, re.S)
        fiyat = re.search(r'class="pt_v[89][^"]*">(.*?TL)', parca, re.S)
        resim = re.search(r'<img[^>]*src="([^"]+)"', parca)
        indirim = re.search(r'class="ps_v9">.*?%(\d+)', parca, re.S)
        if not (href and ad):
            continue
        sonuc.append(
            {
                "ad": html.unescape(re.sub(r"<[^>]+>", "", ad.group(1))).strip(),
                "akakce": _mutlak(href.group(1)),
                "fiyat": _tl(fiyat.group(1)) if fiyat else None,
                "resim": _mutlak(resim.group(1)) if resim else None,
                "indirim_yuzde": int(indirim.group(1)) if indirim else None,
            }
        )
    return sonuc


def ara(sorgu: str, adet: int = 10) -> list[dict]:
    url = f"{TABAN}/arama/?q={urllib.parse.quote_plus(sorgu)}"
    return _liste_ogeleri(_getir(url))[:adet]


def fiyati_dusenler(sayfa_sayisi: int = 5) -> list[dict]:
    hepsi, gorulen = [], set()
    for p in range(1, sayfa_sayisi + 1):
        url = f"{TABAN}/fiyati-dusen-urunler/" + (f"?p={p}" if p > 1 else "")
        try:
            for o in _liste_ogeleri(_getir(url)):
                if o["akakce"] not in gorulen:
                    gorulen.add(o["akakce"])
                    hepsi.append(o)
        except RuntimeError as e:
            print("Uyarı:", e)
    return hepsi


def urun(url: str) -> dict:
    """Ürün sayfasından en ucuz teklif, fiyat geçmişi ve özellikleri okur."""
    sayfa = _getir(url)
    bilgi: dict = {"akakce": url, "ad": None, "fiyat": None, "satici": None,
                   "link": None, "resim": None, "teklif_sayisi": None,
                   "ozellikler": {}, "gecmis": []}

    for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>', sayfa, re.S):
        try:
            d = json.loads(blok)
        except json.JSONDecodeError:
            continue
        if d.get("@type") not in ("Product", "ProductGroup"):
            continue
        bilgi["ad"] = d.get("name")
        resim = d.get("image")
        if isinstance(resim, list):
            resim = resim[0] if resim else None
        if isinstance(resim, dict):
            resim = resim.get("contentUrl") or resim.get("url")
        bilgi["resim"] = resim if isinstance(resim, str) else None
        for p in d.get("additionalProperty") or []:
            if p.get("name") and p.get("value"):
                bilgi["ozellikler"][p["name"]] = p["value"]
        teklifler = (d.get("offers") or {})
        bilgi["teklif_sayisi"] = int(teklifler.get("offerCount") or 0) or None
        liste = [t for t in teklifler.get("offers") or [] if t.get("price")]
        if liste:
            en = min(liste, key=lambda t: float(t["price"]))
            bilgi["fiyat"] = float(en["price"])
            bilgi["satici"] = (en.get("seller") or {}).get("name")
            bilgi["link"] = en.get("url")
        elif teklifler.get("lowPrice"):
            bilgi["fiyat"] = float(teklifler["lowPrice"])
        break

    # Son 6 ayın fiyat değişim tablosu: (tarih, en ucuz fiyat)
    tablo = re.search(r'<table class="graph_table">(.*?)</table>', sayfa, re.S)
    if tablo:
        for tarih, hucre in re.findall(
            r"<tr><td>(\d{2}\.\d{2}\.\d{4})</td><td>(.*?)</td>", tablo.group(1), re.S
        ):
            f = _tl(hucre)
            if f:
                g = dt.datetime.strptime(tarih, "%d.%m.%Y").date().isoformat()
                bilgi["gecmis"].append({"tarih": g, "fiyat": f})
    return bilgi


def en_dusuk(gecmis: list[dict], gun: int, bugun: dt.date | None = None) -> float | None:
    """Son `gun` gündeki en düşük fiyat.

    Tablo yalnızca fiyatın değiştiği günleri içerir. Bu yüzden pencerenin
    başında geçerli olan fiyat, pencereden önceki son kayıttır; o da sayılır.
    """
    bugun = bugun or dt.date.today()
    sinir = (bugun - dt.timedelta(days=gun)).isoformat()
    icinde = [k["fiyat"] for k in gecmis if k["tarih"] >= sinir]
    once = [k for k in gecmis if k["tarih"] < sinir]
    if once:
        icinde.append(max(once, key=lambda k: k["tarih"])["fiyat"])
    return min(icinde) if icinde else None


def _kelimeler(metin: str) -> list[str]:
    metin = metin.replace("I", "ı").replace("İ", "i").lower()
    return [k for k in re.findall(r"\w+", metin) if len(k) >= 2]


def uygun_sonuc(sorgu: str, sonuclar: list[dict]) -> str | None:
    """Arama sonuçlarından sorguya gerçekten uyan ilkinin linkini döndürür.

    Akakçe, eşleşme bulamayınca alakasız popüler ürünler gösterebiliyor
    (ör. yanlış yazılmış bir koltuk adı için telefonlar). Bu yüzden sorgudaki
    kelimelerin en az yarısı ürün adında geçmeli; ilk kelime (genelde marka)
    ise mutlaka geçmeli.
    """
    aranan = _kelimeler(sorgu)
    if not aranan:
        return None
    for s in sonuclar:
        ad = set(_kelimeler(s["ad"]))
        tutan = [k for k in aranan if k in ad or any(a.startswith(k) for a in ad)]
        if aranan[0] in tutan and len(tutan) * 2 >= len(aranan):
            return s["akakce"]
    return None
