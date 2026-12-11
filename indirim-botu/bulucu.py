"""'Ürün Bul' sohbeti: isteği anlar, Akakçe'de arar, en uygun ürünleri seçer.

Yapay zeka olarak GitHub Models kullanılır (GitHub Actions içinde ücretsiz,
GITHUB_TOKEN yeterli; iş akışında `permissions: models: read` gerekir).
"""
from __future__ import annotations

import json
import os
import re

import requests

import akakce

MODEL = os.environ.get("BULUCU_MODEL", "openai/gpt-4.1-mini")
API = "https://models.github.ai/inference/chat/completions"


def _sor(sistem: str, kullanici: str) -> dict:
    r = requests.post(
        API,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json"},
        json={"model": MODEL, "temperature": 0.2,
              "response_format": {"type": "json_object"},
              "messages": [{"role": "system", "content": sistem},
                           {"role": "user", "content": kullanici}]},
        timeout=120,
    )
    r.raise_for_status()
    metin = r.json()["choices"][0]["message"]["content"]
    m = re.search(r"\{.*\}", metin, re.S)
    return json.loads(m.group(0) if m else metin)


def _konusma(mesajlar: list[dict]) -> str:
    satir = []
    for m in mesajlar[-12:]:
        kim = "Kullanıcı" if m["rol"] == "kullanici" else "Asistan"
        ek = ""
        if m.get("urunler"):
            ek = " [Önerilenler: " + "; ".join(f"{u['ad']} {u.get('fiyat')} TL" for u in m["urunler"]) + "]"
        satir.append(f"{kim}: {m.get('metin', '')}{ek}")
    return "\n".join(satir)


ARAMA_SISTEM = """Sen Türkiye'de alışveriş yapan birine ürün bulan bir asistansın.
Konuşmayı oku ve kullanıcının SON isteği için Akakçe'de (fiyat karşılaştırma sitesi) aranacak
1-4 kısa arama sorgusu üret. Sorgular somut model adları olsun (örn. "Samsung Galaxy S24 256 GB",
"Xiaomi Redmi Note 14 Pro"). İstenen özellikleri ve çıkış yılını karşılayabilecek farklı modelleri dene.
Sadece şu JSON'u döndür: {"aramalar": ["...", "..."], "not": "isteğin kısa özeti"}"""

SECIM_SISTEM = """Sen Türkiye'de alışveriş yapan birine ürün bulan bir asistansın.
Sana konuşma ve Akakçe'den toplanmış aday ürünler (güncel en ucuz fiyat, satıcı, özellikler,
çıkış yılı) verilecek. Kullanıcının istediği özelliklere ve çıkış yılına EN UYGUN 1-4 ürünü seç,
uygun olanların içinde en ucuzu öne koy. Yalnızca adaylardaki bilgilere dayan, fiyat uydurma.
Hiçbiri uymuyorsa bunu açıkça söyle ve isteği nasıl değiştirebileceğini öner.
Türkçe, kısa ve samimi yaz. Sadece şu JSON'u döndür:
{"metin": "kullanıcıya cevap (2-5 cümle)", "secilenler": [aday numaraları, en uygun önce]}"""


def cevapla(mesajlar: list[dict]) -> dict:
    konusma = _konusma(mesajlar)
    plan = _sor(ARAMA_SISTEM, konusma)
    aramalar = [a for a in plan.get("aramalar", []) if isinstance(a, str)][:4]
    print("Aramalar:", aramalar)

    linkler: list[str] = []
    for a in aramalar:
        for s in akakce.ara(a, 4):
            if s["akakce"] not in linkler:
                linkler.append(s["akakce"])
    adaylar = []
    for url in linkler[:12]:
        try:
            u = akakce.urun(url)
        except Exception as e:
            print("atlandı:", url, e)
            continue
        if u["fiyat"] is not None:
            adaylar.append(u)
    if not adaylar:
        return {"metin": "Bu isteğe uyan ürün bulamadım. Marka, model ya da özellikleri biraz farklı yazar mısın?",
                "urunler": []}

    ozet = []
    for i, u in enumerate(adaylar):
        oz = ", ".join(f"{k}: {v}" for k, v in list(u["ozellikler"].items())[:25])
        ozet.append(f"[{i}] {u['ad']} | {u['fiyat']} TL ({u['satici']}) | {oz}")
    secim = _sor(SECIM_SISTEM, f"Konuşma:\n{konusma}\n\nAdaylar:\n" + "\n".join(ozet))

    urunler = []
    for i in secim.get("secilenler", [])[:4]:
        if isinstance(i, int) and 0 <= i < len(adaylar):
            u = adaylar[i]
            urunler.append({
                "ad": u["ad"], "fiyat": u["fiyat"], "satici": u["satici"],
                "link": u["link"] or u["akakce"], "akakce": u["akakce"], "resim": u["resim"],
                "min60": akakce.en_dusuk(u["gecmis"], 60),
                "cikis_yili": u["ozellikler"].get("Çıkış Yılı"),
                "teklif_sayisi": u["teklif_sayisi"],
            })
    return {"metin": secim.get("metin") or "İşte bulduklarım:", "urunler": urunler}
