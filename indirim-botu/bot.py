"""İndirim botu.

Kullanım:
  python bot.py gunluk        # takip listesini kontrol et, fırsatları topla, mail at
  python bot.py bul <sohbet>  # "Ürün Bul" sohbetindeki son soruyu cevapla
"""
from __future__ import annotations

import datetime as dt
import json
import os
import smtplib
import sys
import traceback
from email.message import EmailMessage
from pathlib import Path

import akakce

KOK = Path(__file__).resolve().parent.parent
VERI = KOK / "docs" / "indirim" / "data"
SITE = "https://asil74775-arch.github.io/coode/indirim/"
TR = dt.timezone(dt.timedelta(hours=3))


def simdi() -> str:
    return dt.datetime.now(TR).isoformat(timespec="seconds")


def oku(ad: str, varsayilan):
    yol = VERI / ad
    if yol.exists():
        try:
            return json.loads(yol.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            print("Uyarı: bozuk dosya, sıfırdan başlıyor:", ad)
    return varsayilan


def yaz(ad: str, veri) -> None:
    yol = VERI / ad
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def tl(f: float | None) -> str:
    if f is None:
        return "-"
    s = f"{f:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s.removesuffix(",00") + " TL"


def mail_ayarlari() -> dict:
    """Sitedeki Ayarlar > Mail bildirimleri bölümünün kaydettiği tercihler."""
    m = {"acik": True, "kosul": "her", "min_yuzde": 5, "min60": True}
    kayitli = oku("ayarlar.json", {}).get("mail") or {}
    m.update({k: v for k, v in kayitli.items() if k in m})
    if m["kosul"] not in ("her", "yuzde", "hedef"):
        m["kosul"] = "her"
    try:
        m["min_yuzde"] = max(0.0, float(m["min_yuzde"]))
    except (TypeError, ValueError):
        m["min_yuzde"] = 5.0
    return m


# ── Takip listesi ────────────────────────────────────────────────────────
def takip_kontrol() -> list[dict]:
    """Takip listesindeki her ürünün güncel en ucuz fiyatını bulur.
    Mail atılacak değişiklikleri döndürür."""
    takip = oku("takip.json", {"urunler": []})
    eski = oku("fiyatlar.json", {"urunler": {}})["urunler"]
    yeni, bildirimler = {}, []
    bugun = dt.date.today().isoformat()
    mail_ayar = mail_ayarlari()

    for t in takip.get("urunler", []):
        tid, sorgu = t["id"], t["sorgu"].strip()
        onceki = eski.get(tid, {})
        kayit = {"sorgu": sorgu, "hedef": t.get("hedef"), "kayitlar": onceki.get("kayitlar", []),
                 "hedef_bildirildi": onceki.get("hedef_bildirildi")}
        try:
            url = akakce.link_duzelt(sorgu)
            if not url:
                url = akakce.uygun_sonuc(sorgu, akakce.ara(sorgu, 8))
                if not url:
                    raise RuntimeError("Akakçe'de bu adla ürün bulunamadı. Yazımı kontrol et "
                                       "ya da ürünün Akakçe linkini yapıştır")
            u = akakce.urun(url)
            if u["fiyat"] is None:
                raise RuntimeError("Fiyat okunamadı")
        except Exception as e:  # bir ürün hata verirse diğerleri devam etsin
            print(f"[{sorgu}] hata: {e}")
            kayit.update({k: onceki.get(k) for k in ("ad", "akakce", "fiyat", "satici", "link", "resim", "min60")})
            kayit["hata"] = str(e)
            yeni[tid] = kayit
            continue

        min60 = akakce.en_dusuk(u["gecmis"], 60)
        kayit.update({k: u[k] for k in ("ad", "akakce", "fiyat", "satici", "link", "resim", "teklif_sayisi")})
        kayit["min60"] = min60
        kayit["gecmis"] = u["gecmis"][:40]
        kayit["kontrol"] = simdi()
        kayitlar = [k for k in kayit["kayitlar"] if k["tarih"] != bugun] + [{"tarih": bugun, "fiyat": u["fiyat"]}]
        kayit["kayitlar"] = kayitlar[-120:]

        eski_fiyat = onceki.get("fiyat")
        nedenler = []
        en_dusuk_mu = bool(min60 and u["fiyat"] <= min60)
        if eski_fiyat and u["fiyat"] < eski_fiyat - 0.5:
            oran = (eski_fiyat - u["fiyat"]) / eski_fiyat * 100
            yeterli = (mail_ayar["kosul"] == "her"
                       or (mail_ayar["kosul"] == "yuzde" and oran >= mail_ayar["min_yuzde"]))
            if yeterli or (mail_ayar["min60"] and en_dusuk_mu):
                nedenler.append(f"fiyat %{oran:.1f} düştü ({tl(eski_fiyat)} → {tl(u['fiyat'])})".replace(".", ",", 1))
        hedef = t.get("hedef")
        if hedef and u["fiyat"] <= float(hedef):
            if kayit["hedef_bildirildi"] is None or u["fiyat"] < kayit["hedef_bildirildi"]:
                nedenler.append(f"hedef fiyatın ({tl(float(hedef))}) altına indi")
                kayit["hedef_bildirildi"] = u["fiyat"]
        elif hedef:
            kayit["hedef_bildirildi"] = None
        if nedenler and en_dusuk_mu:
            nedenler.append("son 2 ayın en düşük fiyatı")
        if nedenler:
            bildirimler.append({**kayit, "nedenler": nedenler})
        yeni[tid] = kayit
        print(f"[{sorgu}] {u['ad']}: {tl(u['fiyat'])} ({u['satici']})")

    yaz("fiyatlar.json", {"guncellendi": simdi(), "urunler": yeni})
    return bildirimler


# ── Fırsatlar: son 2 ayın en düşük fiyatına inenler ───────────────────────
def firsatlari_topla(sayfa: int = 5) -> None:
    adaylar = akakce.fiyati_dusenler(sayfa)
    print(f"{len(adaylar)} indirimli ürün inceleniyor")
    firsatlar = []
    for a in adaylar:
        try:
            u = akakce.urun(a["akakce"])
        except Exception as e:
            print("atlandı:", a["ad"], e)
            continue
        g = u["gecmis"]
        if u["fiyat"] is None or len(g) < 2:
            continue
        min60 = akakce.en_dusuk(g[1:], 60)  # bugünkü fiyat hariç son 2 ay
        if min60 is None or u["fiyat"] > min60:
            continue
        onceki = g[1]["fiyat"]
        firsatlar.append({
            "ad": u["ad"] or a["ad"], "fiyat": u["fiyat"], "onceki": onceki,
            "dusus_yuzde": round((onceki - u["fiyat"]) / onceki * 100, 1) if onceki else None,
            "min60_onceki": min60, "satici": u["satici"], "link": u["link"],
            "akakce": u["akakce"], "resim": u["resim"] or a["resim"],
            "kategori": a["akakce"].split("/")[3] if a["akakce"].count("/") > 3 else "",
        })
    firsatlar.sort(key=lambda f: -(f["dusus_yuzde"] or 0))
    yaz("firsatlar.json", {"guncellendi": simdi(), "urunler": firsatlar})
    print(f"{len(firsatlar)} ürün son 2 ayın en düşük fiyatında")


# ── Mail ────────────────────────────────────────────────────────────────
def _mail_ayari() -> tuple[str, str, str] | None:
    adres = (os.environ.get("GMAIL_ADRES") or "").strip()
    sifre = (os.environ.get("GMAIL_UYGULAMA_SIFRESI") or "").replace(" ", "").strip()
    if not (adres and sifre):
        return None
    return adres, sifre, (os.environ.get("MAIL_ALICI") or "").strip() or adres


def _gonder(konu: str, metin: str, govde_html: str) -> None:
    ayar = _mail_ayari()
    if not ayar:
        raise RuntimeError("GMAIL_ADRES ya da GMAIL_UYGULAMA_SIFRESI gizli anahtarı eklenmemiş")
    adres, sifre, alici = ayar
    msg = EmailMessage()
    msg["Subject"] = konu
    msg["From"] = adres
    msg["To"] = alici
    msg.set_content(metin + f"\n\nTüm liste: {SITE}")
    msg.add_alternative(
        f"""<div style="background:#eaf5ee;padding:24px;font-family:system-ui;color:#0f1f16">{govde_html}
<p style="color:#587061;font-size:13px">Tüm liste: <a href="{SITE}">{SITE}</a></p></div>""",
        subtype="html",
    )
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
            s.login(adres, sifre)
            s.send_message(msg)
    except smtplib.SMTPAuthenticationError as e:
        raise RuntimeError("Gmail girişi reddedildi. GMAIL_ADRES doğru mu, GMAIL_UYGULAMA_SIFRESI "
                           "normal şifre değil 16 haneli uygulama şifresi mi? "
                           f"({e.smtp_code} {e.smtp_error!r})") from e


def _kutu(b: dict, alt: str) -> str:
    link = b.get("link") or b.get("akakce") or SITE
    return f"""<tr><td style="padding:14px 16px;border-bottom:1px solid #d7e8dc">
<div style="font:600 16px system-ui">{esc(b.get('ad') or b.get('sorgu') or '')}</div>
<div style="font:700 22px ui-monospace,monospace;color:#166534;margin:4px 0">{tl(b.get('fiyat'))}</div>
<div style="color:#3d5446;font-size:14px">{esc(alt)}</div>
<a href="{esc(link)}" style="display:inline-block;margin-top:8px;padding:8px 16px;border-radius:999px;background:#16a34a;color:#fff;text-decoration:none">Satıcıya git</a>
</td></tr>"""


def _tablo(kutular: list[str]) -> str:
    return ('<table style="width:100%;max-width:560px;background:#fff;border-radius:20px;'
            f'border-collapse:separate;overflow:hidden">{"".join(kutular)}</table>')


def mail_at(bildirimler: list[dict]) -> None:
    """Fiyatı düşen ürünleri mail atar. Mail hatası botun verilerini kaydetmesini
    engellemesin diye hata yalnızca kayda (ve GitHub'da uyarı olarak) yazılır."""
    if not bildirimler:
        print("Bildirilecek değişiklik yok")
        return
    if not mail_ayarlari()["acik"]:
        print(f"{len(bildirimler)} üründe fiyat düştü ama mail bildirimleri ayarlardan kapalı")
        return
    if not _mail_ayari():
        print("::warning::Fiyat düştü ama mail ayarlı değil (GMAIL_ADRES / GMAIL_UYGULAMA_SIFRESI).")
        return
    satirlar, kutular = [], []
    for b in bildirimler:
        neden = ", ".join(b["nedenler"])
        satirlar.append(f"• {b['ad']}: {tl(b['fiyat'])} ({b['satici']}) - {neden}\n  {b['link'] or b['akakce']}")
        kutular.append(_kutu(b, f"{b.get('satici') or ''} · {neden}"))
    try:
        _gonder(f"İndirim botu: {len(bildirimler)} üründe fiyat düştü", "\n\n".join(satirlar),
                '<h2 style="margin:0 0 12px">Takip ettiğin ürünlerde indirim var</h2>' + _tablo(kutular))
        print(f"Mail gönderildi: {len(bildirimler)} ürün")
    except Exception as e:
        print(f"::error::Mail gönderilemedi: {e}")


def mail_testi() -> None:
    """Ayarların doğru olduğunu görmek için takip listesinin özetini mail atar."""
    urunler = list(oku("fiyatlar.json", {"urunler": {}})["urunler"].values())
    kutular = [_kutu(u, f"En ucuz: {u.get('satici') or '-'}") for u in urunler if u.get("fiyat")]
    _gonder("İndirim botu: deneme maili",
            "Bu bir deneme mailidir. Fiyat düştüğünde bunun gibi bir mail gelecek.\n\n" +
            "\n".join(f"• {u.get('ad')}: {tl(u.get('fiyat'))}" for u in urunler if u.get("fiyat")),
            '<h2 style="margin:0 0 4px">Mail ayarın çalışıyor 🎉</h2>'
            '<p style="margin:0 0 12px;color:#3d5446">Bu bir deneme. Takip ettiğin bir ürünün fiyatı '
            'düştüğünde bunun gibi bir mail gelecek. Şu anki fiyatlar:</p>' + _tablo(kutular))
    print("Deneme maili gönderildi")


def esc(s: str) -> str:
    import html
    return html.escape(str(s), quote=True)


# ── Ürün bul ────────────────────────────────────────────────────────────
def urun_bul(sohbet_id: str) -> None:
    import bulucu

    dosya = f"sohbetler/{sohbet_id}.json"
    sohbet = oku(dosya, None)
    if not sohbet:
        print(f"Sohbet silinmiş ya da yok: {sohbet_id}")
        return
    try:
        cevap = bulucu.cevapla(sohbet["mesajlar"])
        sohbet["mesajlar"].append({"rol": "bot", "zaman": simdi(), **cevap})
        sohbet["durum"] = "hazir"
    except Exception as e:
        traceback.print_exc()
        sohbet["mesajlar"].append({"rol": "bot", "zaman": simdi(), "hata": True,
                                   "metin": f"Bir sorun çıktı, biraz sonra tekrar dene. ({e})"})
        sohbet["durum"] = "hata"
    sohbet["guncellendi"] = simdi()
    # sohbetler/index.json'u yalnızca site yazar; çakışma olmasın diye bot dokunmaz.
    yaz(dosya, sohbet)


if __name__ == "__main__":
    komut = sys.argv[1] if len(sys.argv) > 1 else "gunluk"
    if komut == "gunluk":
        bildirimler = takip_kontrol()
        try:
            firsatlari_topla(int(os.environ.get("FIRSAT_SAYFA", "10")))
        except Exception:
            traceback.print_exc()
        mail_at(bildirimler)
    elif komut == "takip":
        mail_at(takip_kontrol())
    elif komut == "mail-testi":
        mail_testi()
    elif komut == "bul":
        urun_bul(sys.argv[2])
    else:
        raise SystemExit(__doc__)
