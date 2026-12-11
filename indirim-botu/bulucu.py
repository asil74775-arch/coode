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
# Sırayla denenir: biri yoğunsa (503), kotası dolduysa (429) ya da yoksa (404)
# sıradakine geçilir. Hepsi fiyat sayfasında ücretsiz katmanda.
MODELLER = [m for m in dict.fromkeys([
    os.environ.get("GEMINI_MODEL") or "gemini-4-hydrogen",
    "gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite",
]) if m]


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


def _hata_mesaji(r: requests.Response) -> str:
    try:
        return r.json().get("error", {}).get("message") or r.text[:200]
    except ValueError:
        return r.text[:200]


def _sor(sistem: str, kullanici: str) -> dict:
    anahtar = os.environ.get("GEMINI_API_KEY", "").strip()
    if not anahtar:
        raise YapayZekaHatasi(
            "Yapay zeka anahtarı eklenmemiş. Google AI Studio'dan ücretsiz bir Gemini API "
            "anahtarı alıp depoya GEMINI_API_KEY adıyla gizli anahtar olarak ekle.")
    basliklar = {"x-goog-api-key": anahtar, "Content-Type": "application/json",
                 "Api-Revision": API_SURUMU}
    sorunlar: dict[str, str] = {}
    for tur in range(2):  # tüm modeller meşgulse bir süre bekleyip bir tur daha dene
        if tur:
            time.sleep(30)
        for model in MODELLER:
            govde = {"model": model, "system_instruction": sistem, "input": kullanici,
                     "response_format": {"type": "text", "mime_type": "application/json"}}
            try:
                r = requests.post(API, headers=basliklar, json=govde, timeout=180)
            except requests.RequestException as e:
                sorunlar[model] = f"bağlantı hatası: {e}"
                print("Yapay zeka:", model, sorunlar[model])
                continue
            print(f"Yapay zeka cevabı: {model} → HTTP {r.status_code}, gövde: {r.text[:300]!r}")
            if r.status_code in (401, 403) or (r.status_code == 400 and "API key" in r.text):
                raise YapayZekaHatasi("Gemini anahtarı geçersiz ya da yetkisiz. GEMINI_API_KEY "
                                      f"gizli anahtarını kontrol et. ({_hata_mesaji(r)})")
            if r.status_code == 429:
                sorunlar[model] = "kota dolmuş"
                continue
            if r.status_code >= 500:
                sorunlar[model] = "çok yoğun"
                continue
            if r.status_code >= 400:  # model yok ya da bu isteği kabul etmiyor
                sorunlar[model] = f"HTTP {r.status_code}: {_hata_mesaji(r)[:120]}"
                continue
            try:
                sonuc = _json_bul(_metin(r.json()))
                print("Kullanılan model:", model)
                return sonuc
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                sorunlar[model] = f"cevap okunamadı: {e}"
    ozet = ", ".join(f"{m}: {d}" for m, d in sorunlar.items())
    raise YapayZekaHatasi("Google'ın ücretsiz yapay zeka modellerinin hepsi şu an meşgul ya da kotası "
                          f"dolu, birkaç dakika sonra tekrar dene. ({ozet})")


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
