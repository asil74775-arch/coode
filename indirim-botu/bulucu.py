"""'Ürün Bul' sohbeti: isteği anlar, Akakçe'de arar, en uygun ürünleri seçer.

Yapay zeka olarak Google Gemini kullanılır (Interactions API). Ücretsiz bir
anahtar Google AI Studio'dan alınır ve depoya GEMINI_API_KEY gizli anahtarı
olarak eklenir. Model GEMINI_MODEL ile değiştirilebilir.
"""
from __future__ import annotations

import json
import os
import re
import time

import requests

import akakce

API = "https://generativelanguage.googleapis.com/v1beta/interactions"
API_SURUMU = "2026-05-20"
MODEL = os.environ.get("GEMINI_MODEL") or "gemini-4-hydrogen"  # ücretsiz katmanda var


class YapayZekaHatasi(RuntimeError):
    pass


def _json_bul(metin: str) -> dict:
    """Cevaptaki JSON nesnesini çıkarır (```json bloğu ya da ek yazı olsa da)."""
    m = re.search(r"\{.*\}", metin or "", re.S)
    if not m:
        raise ValueError("cevapta JSON yok")
    return json.loads(m.group(0))


def _metin(cevap: dict) -> str:
    """Interactions cevabındaki son model çıktısının yazısını birleştirir."""
    if isinstance(cevap.get("output_text"), str):
        return cevap["output_text"]
    ciktilar = [s for s in cevap.get("steps") or [] if s.get("type") == "model_output"]
    if not ciktilar:
        raise ValueError(f"model çıktısı yok (durum: {cevap.get('status')})")
    return "".join(p.get("text", "") for p in ciktilar[-1].get("content") or []
                   if p.get("type") == "text")


def _sor(sistem: str, kullanici: str) -> dict:
    anahtar = os.environ.get("GEMINI_API_KEY", "").strip()
    if not anahtar:
        raise YapayZekaHatasi(
            "Yapay zeka anahtarı eklenmemiş. Google AI Studio'dan ücretsiz bir Gemini API "
            "anahtarı alıp depoya GEMINI_API_KEY adıyla gizli anahtar olarak ekle.")
    basliklar = {"x-goog-api-key": anahtar, "Content-Type": "application/json",
                 "Api-Revision": API_SURUMU}
    govde = {"model": MODEL, "system_instruction": sistem, "input": kullanici,
             "response_format": {"type": "text", "mime_type": "application/json"}}
    sorun = ""
    for deneme in range(4):
        try:
            r = requests.post(API, headers=basliklar, json=govde, timeout=180)
        except requests.RequestException as e:
            sorun = f"bağlantı hatası: {e}"
            print("Yapay zeka:", sorun)
            time.sleep(5 * (deneme + 1))
            continue
        print(f"Yapay zeka cevabı: {MODEL} → HTTP {r.status_code}, gövde: {r.text[:300]!r}")
        if r.status_code in (400, 401, 403, 404):
            try:
                ayrinti = r.json().get("error", {}).get("message") or r.text[:200]
            except ValueError:
                ayrinti = r.text[:200]
            if r.status_code in (401, 403) or "API key" in ayrinti:
                raise YapayZekaHatasi("Gemini anahtarı geçersiz ya da yetkisiz. GEMINI_API_KEY "
                                      f"gizli anahtarını kontrol et. ({ayrinti})")
            raise YapayZekaHatasi(f"Gemini isteği reddetti (HTTP {r.status_code}): {ayrinti}")
        if r.status_code == 429 or r.status_code >= 500:
            sorun = f"HTTP {r.status_code} (kota dolmuş ya da servis meşgul)"
            time.sleep(min(60, int(r.headers.get("retry-after") or 0) or 15 * (deneme + 1)))
            continue
        try:
            return _json_bul(_metin(r.json()))
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            sorun = f"cevap okunamadı: {e}"
            time.sleep(3)
    raise YapayZekaHatasi(f"Yapay zekadan cevap alınamadı, biraz sonra tekrar dene. ({sorun})")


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
