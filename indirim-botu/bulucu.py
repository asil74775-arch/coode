"""'Ürün Bul' sohbeti: isteği anlar, Akakçe'de arar, en uygun ürünleri seçer.

Yapay zeka olarak GitHub Models kullanılır (GitHub Actions içinde ücretsiz,
GITHUB_TOKEN yeterli; iş akışında `permissions: models: read` gerekir).
"""
from __future__ import annotations

import json
import os
import re
import time

import requests

import akakce

# (adres, model) çiftleri sırayla denenir: önce güncel GitHub Models adresi,
# o olmazsa eski adres. İkisi de GITHUB_TOKEN ile çalışır.
UCLAR = [
    ("https://models.github.ai/inference/chat/completions",
     os.environ.get("BULUCU_MODEL", "openai/gpt-4.1-mini")),
    ("https://models.inference.ai.azure.com/chat/completions", "gpt-4o-mini"),
]


class YapayZekaHatasi(RuntimeError):
    pass


def _json_bul(metin: str) -> dict:
    """Cevaptaki JSON nesnesini çıkarır (```json bloğu ya da ek yazı olsa da)."""
    m = re.search(r"\{.*\}", metin or "", re.S)
    if not m:
        raise ValueError("cevapta JSON yok")
    return json.loads(m.group(0))


def _sor(sistem: str, kullanici: str) -> dict:
    basliklar = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Content-Type": "application/json", "Accept": "application/json",
                 "X-GitHub-Api-Version": "2022-11-28"}
    mesajlar = [{"role": "system", "content": sistem}, {"role": "user", "content": kullanici}]
    sorunlar = []
    for adres, model in UCLAR:
        for deneme in range(3):
            govde = {"model": model, "temperature": 0.2, "messages": mesajlar}
            if deneme == 0:
                govde["response_format"] = {"type": "json_object"}
            try:
                r = requests.post(adres, headers=basliklar, json=govde, timeout=120,
                                  allow_redirects=False)
            except requests.RequestException as e:
                sorunlar.append(f"{model}: bağlantı hatası {e}")
                time.sleep(3 * (deneme + 1))
                continue
            ozet = f"{model} → HTTP {r.status_code}, {r.headers.get('content-type')}, gövde: {r.text[:300]!r}"
            print("Yapay zeka cevabı:", ozet)
            if r.status_code == 429:
                time.sleep(int(r.headers.get("retry-after", "20") or 20))
                sorunlar.append(ozet)
                continue
            if r.status_code >= 300:
                sorunlar.append(ozet)
                break  # bu adres işe yaramıyor, sıradakine geç
            try:
                metin = r.json()["choices"][0]["message"]["content"]
                return _json_bul(metin)
            except (ValueError, KeyError, IndexError, TypeError) as e:
                sorunlar.append(f"{ozet} ({e})")
                time.sleep(2)
    raise YapayZekaHatasi("Yapay zeka servisine ulaşılamadı. Ayrıntı: " + " | ".join(sorunlar)[-600:])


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
