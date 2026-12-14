# veri_uret.py — Göktürk 9B (Bilge 9B tabanlı) için eğitim verisi üretir (araç kullanan kod örnekleri + kimlik + sohbet)
# Kod örnekleri gerçekten çalıştırılır; modelin gördüğü komut çıktıları gerçektir.
# Kullanım: python veri_uret.py  ->  gokturk_egitim.jsonl
import json
import os
import random
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kod_tools import KOD_SYSTEM, KodTools  # noqa: E402

random.seed(7)
PY = "python"   # Windows'ta komut adı; burada gerçek çalıştırma için sys.executable kullanılır

# ── Program kütüphanesi: (dosya, istekler, kod, açıklama) ───────────────────────
PROGS = [
 ("fibonacci.py", ["İlk 15 Fibonacci sayısını yazdıran bir program yaz", "fibonacci dizisini hesaplayan python kodu yaz ve çalıştır", "Fibonacci programı yap"],
  "def fibonacci(n):\n    a, b = 0, 1\n    sonuc = []\n    for _ in range(n):\n        sonuc.append(a)\n        a, b = b, a + b\n    return sonuc\n\n\nif __name__ == \"__main__\":\n    print(\"İlk 15 Fibonacci sayısı:\")\n    print(*fibonacci(15), sep=\", \")\n",
  "`fibonacci(n)` fonksiyonu ilk n sayıyı liste olarak döndürüyor."),
 ("asal.py", ["1 ile 100 arasındaki asal sayıları bulan program yaz", "asal sayı bulan kod yaz", "100'e kadar asalları listele, python ile"],
  "def asal_mi(n):\n    if n < 2:\n        return False\n    i = 2\n    while i * i <= n:\n        if n % i == 0:\n            return False\n        i += 1\n    return True\n\n\nasallar = [s for s in range(1, 101) if asal_mi(s)]\nprint(f\"{len(asallar)} asal sayı bulundu:\")\nprint(asallar)\n",
  "`asal_mi` bir sayının asal olup olmadığını karekökü kadar bölen deneyerek kontrol ediyor."),
 ("faktoriyel.py", ["faktöriyel hesaplayan fonksiyon yaz", "10 faktöriyeli hesaplayan program yaz", "recursive faktöriyel örneği yap"],
  "def faktoriyel(n):\n    if n < 0:\n        raise ValueError(\"Negatif sayının faktöriyeli yok\")\n    return 1 if n <= 1 else n * faktoriyel(n - 1)\n\n\nfor sayi in (0, 5, 10):\n    print(f\"{sayi}! = {faktoriyel(sayi)}\")\n",
  "Fonksiyon kendini çağırarak (özyineleme) hesaplıyor; negatif girişte hata veriyor."),
 ("not_ortalama.py", ["öğrenci notlarının ortalamasını hesaplayan program yaz", "not ortalaması ve harf notu bulan kod yaz", "sınıfın not ortalamasını çıkaran python programı"],
  "notlar = {\"Ayşe\": 85, \"Mehmet\": 72, \"Zeynep\": 94, \"Can\": 58, \"Elif\": 66}\n\n\ndef harf(puan):\n    if puan >= 85:\n        return \"AA\"\n    if puan >= 70:\n        return \"BB\"\n    if puan >= 60:\n        return \"CC\"\n    return \"FF\"\n\n\nfor ad, puan in notlar.items():\n    print(f\"{ad:<8} {puan:>3}  {harf(puan)}\")\nort = sum(notlar.values()) / len(notlar)\nprint(f\"Sınıf ortalaması: {ort:.1f}\")\n",
  "Notlar bir sözlükte duruyor; `harf` fonksiyonu puanı harf notuna çeviriyor."),
 ("sicaklik.py", ["santigratı fahrenhayta çeviren program yaz", "sıcaklık dönüştürücü yaz", "celsius fahrenheit tablosu yazdır"],
  "def c_to_f(c):\n    return c * 9 / 5 + 32\n\n\nprint(\"Santigrat  Fahrenhayt\")\nfor c in range(-10, 41, 10):\n    print(f\"{c:>9}  {c_to_f(c):>10.1f}\")\n",
  "Formül F = C x 9/5 + 32."),
 ("kelime_say.py", ["bir metindeki kelimeleri sayan program yaz", "metinde en çok geçen kelimeleri bulan kod yaz", "kelime frekansı çıkaran python kodu"],
  "from collections import Counter\n\nmetin = \"\"\"Bir varmış bir yokmuş evvel zaman içinde kalbur saman içinde\nbir küçük kız varmış bu küçük kız ormanda yaşarmış\"\"\"\n\nkelimeler = metin.lower().split()\nsayac = Counter(kelimeler)\nprint(\"Toplam kelime:\", len(kelimeler))\nprint(\"En çok geçenler:\")\nfor kelime, adet in sayac.most_common(5):\n    print(f\"  {kelime}: {adet}\")\n",
  "`Counter` kelimeleri sayıyor, `most_common(5)` en sık beşini veriyor."),
 ("tahmin_oyunu.py", ["sayı tahmin oyunu yaz", "1-100 arası sayı tahmin oyunu yap", "bilgisayarın tuttuğu sayıyı bulma oyunu yaz"],
  "import random\n\n\ndef oyna(tahminler=None):\n    hedef = random.randint(1, 100)\n    deneme = 0\n    while True:\n        if tahminler is None:\n            tahmin = int(input(\"Tahminin: \"))\n        else:\n            tahmin = tahminler(hedef, deneme)\n        deneme += 1\n        if tahmin < hedef:\n            print(tahmin, \"-> daha büyük\")\n        elif tahmin > hedef:\n            print(tahmin, \"-> daha küçük\")\n        else:\n            print(f\"Bildin! {deneme} denemede.\")\n            return deneme\n\n\nif __name__ == \"__main__\":\n    import sys\n    if \"--test\" in sys.argv:\n        random.seed(3)\n        alt, ust = [1], [100]\n        def ikili(hedef, _):\n            return (alt[0] + ust[0]) // 2\n        def ayarla():\n            pass\n        # Test: ikili arama ile oyna\n        lo, hi = 1, 100\n        def otomatik(hedef, d, s={\"lo\": 1, \"hi\": 100}):\n            t = (s[\"lo\"] + s[\"hi\"]) // 2\n            if t < hedef:\n                s[\"lo\"] = t + 1\n            elif t > hedef:\n                s[\"hi\"] = t - 1\n            return t\n        oyna(otomatik)\n    else:\n        oyna()\n",
  "Oyun normalde klavyeden tahmin alıyor. `--test` ile çalıştırınca ikili aramayla kendi kendine oynuyor."),
 ("alisveris.py", ["alışveriş listesi programı yaz", "fiyatları toplayan alışveriş sepeti kodu yaz", "sepet toplamını ve KDV'yi hesaplayan program"],
  "sepet = [\n    (\"Ekmek\", 2, 12.5),\n    (\"Süt\", 1, 34.9),\n    (\"Yumurta\", 1, 89.0),\n    (\"Elma (kg)\", 1.5, 40.0),\n]\nKDV = 0.10\n\nara = 0\nfor ad, adet, fiyat in sepet:\n    tutar = adet * fiyat\n    ara += tutar\n    print(f\"{ad:<12} {adet:>4} x {fiyat:>6.2f} = {tutar:>7.2f} TL\")\nprint(f\"Ara toplam: {ara:.2f} TL\")\nprint(f\"KDV (%10): {ara * KDV:.2f} TL\")\nprint(f\"Genel toplam: {ara * (1 + KDV):.2f} TL\")\n",
  "Her ürün (ad, adet, fiyat) olarak tutuluyor; KDV oranını en üstteki `KDV` değişkeninden değiştirebilirsin."),
 ("sifre_uret.py", ["güçlü şifre üreten program yaz", "rastgele şifre oluşturucu yap", "12 karakterlik şifre üreten kod yaz"],
  "import secrets\nimport string\n\n\ndef sifre(uzunluk=12):\n    harfler = string.ascii_letters + string.digits + \"!@#$%&*\"\n    while True:\n        s = \"\".join(secrets.choice(harfler) for _ in range(uzunluk))\n        if any(c.isdigit() for c in s) and any(c.isupper() for c in s) and any(c in \"!@#$%&*\" for c in s):\n            return s\n\n\nfor _ in range(3):\n    print(sifre())\n",
  "`secrets` modülü kriptografik olarak güvenli rastgelelik sağlıyor; her şifrede rakam, büyük harf ve sembol olması garanti."),
 ("hesap_makinesi.py", ["hesap makinesi yaz", "dört işlem yapan hesap makinesi programı yaz", "basit hesap makinesi kodla ve dene"],
  "def hesapla(a, islem, b):\n    if islem == \"+\":\n        return a + b\n    if islem == \"-\":\n        return a - b\n    if islem == \"*\":\n        return a * b\n    if islem == \"/\":\n        if b == 0:\n            raise ZeroDivisionError(\"Sıfıra bölünemez\")\n        return a / b\n    raise ValueError(f\"Bilinmeyen işlem: {islem}\")\n\n\nif __name__ == \"__main__\":\n    for a, op, b in [(12, \"+\", 30), (9, \"-\", 4), (7, \"*\", 6), (22, \"/\", 7)]:\n        print(f\"{a} {op} {b} = {hesapla(a, op, b):g}\")\n",
  "`hesapla` dört işlemi yapıyor, sıfıra bölmede anlaşılır bir hata veriyor."),
 ("palindrom.py", ["palindrom kontrolü yapan program yaz", "kelimenin tersten de aynı okunup okunmadığını bulan kod"],
  "def palindrom_mu(s):\n    temiz = \"\".join(c for c in s.lower() if c.isalnum())\n    return temiz == temiz[::-1]\n\n\nfor kelime in [\"kabak\", \"Ey Edip Adanada pide ye\", \"python\", \"ana\"]:\n    print(f\"{kelime!r}: {'palindrom' if palindrom_mu(kelime) else 'değil'}\")\n",
  "Boşluk ve noktalamayı atıp küçük harfe çeviriyor, sonra tersiyle karşılaştırıyor."),
 ("json_kayit.py", ["kişileri json dosyasına kaydeden program yaz", "rehberi json olarak saklayan kod yaz"],
  "import json\n\nrehber = [\n    {\"ad\": \"Ali\", \"tel\": \"0532 000 00 01\"},\n    {\"ad\": \"Veli\", \"tel\": \"0533 000 00 02\"},\n]\n\nwith open(\"rehber.json\", \"w\", encoding=\"utf-8\") as f:\n    json.dump(rehber, f, ensure_ascii=False, indent=2)\n\nwith open(\"rehber.json\", encoding=\"utf-8\") as f:\n    okunan = json.load(f)\nprint(f\"{len(okunan)} kişi kaydedildi ve geri okundu:\")\nfor k in okunan:\n    print(\" -\", k[\"ad\"], k[\"tel\"])\n",
  "Veri `rehber.json` dosyasına yazılıp tekrar okunuyor; `ensure_ascii=False` Türkçe karakterleri korur."),
 ("csv_rapor.py", ["csv dosyasından satış raporu çıkaran program yaz", "csv okuyup toplam hesaplayan kod yaz"],
  "import csv\n\nveri = \"\"\"ay,satis\nOcak,1200\nŞubat,950\nMart,1430\nNisan,1100\n\"\"\"\nwith open(\"satis.csv\", \"w\", encoding=\"utf-8\") as f:\n    f.write(veri)\n\nwith open(\"satis.csv\", encoding=\"utf-8\") as f:\n    satirlar = list(csv.DictReader(f))\n\ntoplam = sum(int(s[\"satis\"]) for s in satirlar)\nen_iyi = max(satirlar, key=lambda s: int(s[\"satis\"]))\nprint(\"Toplam satış:\", toplam)\nprint(\"Ortalama:\", round(toplam / len(satirlar), 1))\nprint(\"En iyi ay:\", en_iyi[\"ay\"], en_iyi[\"satis\"])\n",
  "Örnek bir `satis.csv` oluşturup `csv.DictReader` ile okuyor."),
 ("siralama.py", ["bubble sort algoritmasını yaz", "sıralama algoritması örneği yap", "kabarcık sıralaması kodla"],
  "def kabarcik(liste):\n    l = list(liste)\n    for i in range(len(l)):\n        degisti = False\n        for j in range(len(l) - 1 - i):\n            if l[j] > l[j + 1]:\n                l[j], l[j + 1] = l[j + 1], l[j]\n                degisti = True\n        if not degisti:\n            break\n    return l\n\n\nsayilar = [64, 34, 25, 12, 22, 11, 90]\nprint(\"Önce:\", sayilar)\nprint(\"Sonra:\", kabarcik(sayilar))\n",
  "Her turda en büyük eleman sona taşınıyor; hiç yer değişmezse erken bitiyor."),
 ("ikili_arama.py", ["binary search yaz", "ikili arama algoritmasını kodla"],
  "def ikili_ara(liste, hedef):\n    lo, hi = 0, len(liste) - 1\n    while lo <= hi:\n        orta = (lo + hi) // 2\n        if liste[orta] == hedef:\n            return orta\n        if liste[orta] < hedef:\n            lo = orta + 1\n        else:\n            hi = orta - 1\n    return -1\n\n\ndizi = list(range(0, 100, 3))\nfor h in (27, 50, 99):\n    print(f\"{h} -> indeks {ikili_ara(dizi, h)}\")\n",
  "Liste sıralı olmalı; bulunamazsa -1 döner."),
 ("zar.py", ["zar atma simülasyonu yaz", "1000 kez zar atıp sonuçları sayan program"],
  "import random\nfrom collections import Counter\n\nrandom.seed(42)\natislar = [random.randint(1, 6) for _ in range(1000)]\nsay = Counter(atislar)\nfor yuz in range(1, 7):\n    print(f\"{yuz}: {'#' * (say[yuz] // 10)} {say[yuz]}\")\n",
  "Sonuçlar küçük bir metin grafiğiyle gösteriliyor."),
 ("bmi.py", ["vücut kitle indeksi hesaplayan program yaz", "BMI hesaplayıcı yaz"],
  "def bmi(kilo, boy_cm):\n    boy = boy_cm / 100\n    return kilo / (boy * boy)\n\n\ndef durum(deger):\n    if deger < 18.5:\n        return \"zayıf\"\n    if deger < 25:\n        return \"normal\"\n    if deger < 30:\n        return \"fazla kilolu\"\n    return \"obez\"\n\n\nfor kilo, boy in [(55, 170), (72, 178), (95, 175)]:\n    d = bmi(kilo, boy)\n    print(f\"{kilo} kg, {boy} cm -> {d:.1f} ({durum(d)})\")\n",
  "BMI = kilo / boy(m)^2."),
 ("saat.py", ["masaüstü dijital saat uygulaması yaz", "tkinter ile saat yap"],
  "import tkinter as tk\nfrom time import strftime\n\npencere = tk.Tk()\npencere.title(\"Saat\")\npencere.configure(bg=\"#06110b\")\netiket = tk.Label(pencere, font=(\"Segoe UI\", 48, \"bold\"), bg=\"#06110b\", fg=\"#22c55e\", padx=30, pady=20)\netiket.pack()\n\n\ndef guncelle():\n    etiket.config(text=strftime(\"%H:%M:%S\"))\n    etiket.after(1000, guncelle)\n\n\nguncelle()\npencere.mainloop()\n",
  "Pencere tkinter ile açılıyor; `after(1000, ...)` her saniye saati yeniliyor.", "gui"),
 ("todo.py", ["yapılacaklar listesi uygulaması yaz", "komut satırı todo programı yap"],
  "import json\nimport os\nimport sys\n\nDOSYA = \"todo.json\"\n\n\ndef yukle():\n    if os.path.exists(DOSYA):\n        with open(DOSYA, encoding=\"utf-8\") as f:\n            return json.load(f)\n    return []\n\n\ndef kaydet(liste):\n    with open(DOSYA, \"w\", encoding=\"utf-8\") as f:\n        json.dump(liste, f, ensure_ascii=False, indent=2)\n\n\ndef main(args):\n    liste = yukle()\n    if args and args[0] == \"ekle\":\n        liste.append({\"is\": \" \".join(args[1:]), \"bitti\": False})\n        kaydet(liste)\n    elif args and args[0] == \"bitir\":\n        liste[int(args[1]) - 1][\"bitti\"] = True\n        kaydet(liste)\n    for i, g in enumerate(liste, 1):\n        print(f\"{i}. [{'x' if g['bitti'] else ' '}] {g['is']}\")\n    if not liste:\n        print(\"Liste boş.\")\n\n\nif __name__ == \"__main__\":\n    main(sys.argv[1:])\n",
  "Kullanım: `python todo.py ekle Süt al`, `python todo.py bitir 1`, `python todo.py`.", "todo"),
 ("web_sayfa/index.html", ["basit bir kişisel web sayfası yap", "html ile tanıtım sayfası yaz"],
  "<!DOCTYPE html>\n<html lang=\"tr\">\n<head>\n  <meta charset=\"utf-8\">\n  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n  <title>Merhaba</title>\n  <style>\n    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #06110b; color: #e9f5ee; font-family: system-ui, sans-serif; }\n    .kart { padding: 32px 40px; border-radius: 28px; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.12); text-align: center; }\n    h1 { margin: 0 0 8px; }\n    a { color: #22c55e; }\n  </style>\n</head>\n<body>\n  <div class=\"kart\">\n    <h1>Merhaba!</h1>\n    <p>Bu benim ilk web sayfam.</p>\n    <a href=\"mailto:ornek@ornek.com\">Bana yaz</a>\n  </div>\n</body>\n</html>\n",
  "Tek dosyalık bir sayfa; tarayıcıda açmak için dosyaya çift tıklaman yeterli.", "html"),
]

# Hata düzeltme örnekleri: (dosya, hatalı kod, eski, yeni, kullanıcı isteği)
BUGS = [
 ("ortalama.py", "sayilar = [4, 8, 15, 16, 23, 42]\nortalama = sum(sayilar) / len(sayi)\nprint(\"Ortalama:\", ortalama)\n",
  "len(sayi)", "len(sayilar)", ["ortalama.py çalışmıyor, düzeltir misin", "ortalama.py hata veriyor bak"]),
 ("selam.py", "isim = \"Deniz\"\nyas = 15\nprint(\"Merhaba \" + isim + \", yaşın \" + yas)\n",
  "\", yaşın \" + yas)", "\", yaşın \" + str(yas))", ["selam.py'de TypeError alıyorum", "selam.py neden hata veriyor"]),
 ("liste.py", "meyveler = [\"elma\", \"armut\", \"kiraz\"]\nfor i in range(len(meyveler) + 1):\n    print(i + 1, meyveler[i])\n",
  "range(len(meyveler) + 1)", "range(len(meyveler))", ["liste.py IndexError veriyor düzelt", "liste.py'deki hatayı bul"]),
 ("sozluk.py", "stok = {\"kalem\": 10, \"defter\": 4}\nprint(\"Silgi:\", stok[\"silgi\"])\n",
  "stok[\"silgi\"]", "stok.get(\"silgi\", 0)", ["sozluk.py KeyError veriyor", "sozluk.py'yi düzelt, silgi yoksa 0 yazsın"]),
 ("bolme.py", "def bol(a, b):\n    return a / b\n\nprint(bol(10, 2))\nprint(bol(5, 0))\n",
  "def bol(a, b):\n    return a / b", "def bol(a, b):\n    if b == 0:\n        return \"Sıfıra bölünemez\"\n    return a / b", ["bolme.py çöküyor, sıfıra bölmeyi engelle", "bolme.py'yi düzelt"]),
 ("girinti.py", "def kare(x):\nreturn x * x\n\nprint(kare(7))\n",
  "def kare(x):\nreturn x * x", "def kare(x):\n    return x * x", ["girinti.py çalışmıyor", "girinti.py'de IndentationError var"]),
]

FEATS = [  # mevcut programa özellik ekleme: (prog dosyası, istek, eski, yeni)
 ("fibonacci.py", "fibonacci.py'de 15 yerine 20 sayı yazdırsın", "    print(\"İlk 15 Fibonacci sayısı:\")\n    print(*fibonacci(15), sep=\", \")", "    print(\"İlk 20 Fibonacci sayısı:\")\n    print(*fibonacci(20), sep=\", \")"),
 ("asal.py", "asal.py 100 yerine 50'ye kadar baksın", "range(1, 101)", "range(1, 51)"),
 ("sicaklik.py", "sicaklik.py'de tablo 5'er derece artsın", "range(-10, 41, 10)", "range(-10, 41, 5)"),
 ("not_ortalama.py", "not_ortalama.py'ye Burak 81 notunu ekle", "\"Elif\": 66}", "\"Elif\": 66, \"Burak\": 81}"),
 ("alisveris.py", "alisveris.py'de KDV %20 olsun", "KDV = 0.10", "KDV = 0.20"),
 ("zar.py", "zar.py 1000 yerine 5000 kez atsın", "range(1000)", "range(5000)"),
]

ACK = ["Tamam.", "Hemen yapıyorum.", "Olur.", "", "", "Bakıyorum."]


def run_real(root, cmd):
    """Komutu gerçekten çalıştır; 'python' yerine bu yorumlayıcı kullanılır, çıktı Windows'taki gibi görünür."""
    t = KodTools(root)
    real = cmd.replace(PY + " ", f'"{sys.executable}" ', 1) if cmd.startswith(PY + " ") else cmd
    out = t.run_command(real)
    win = "C:\\Users\\Kullanici\\Göktürk Projeler"
    return out.replace(sys.executable, PY).replace(root + "/", win + "\\").replace(root, win)


_id = [0]


def call(name, **args):
    _id[0] += 1
    return {"id": f"call_{_id[0]}", "type": "function",
            "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}


def system(root_shown="C:\\Users\\Kullanici\\Göktürk Projeler"):
    return {"role": "system", "content": KOD_SYSTEM + f"\n\nÇalışma klasörü: {root_shown}"}


class Conv:
    def __init__(self, root, user):
        self.root, self.t = root, KodTools(root)
        self.m = [system(), {"role": "user", "content": user}]

    def tool(self, name, text="", **args):
        c = call(name, **args)
        self.m.append({"role": "assistant", "content": text, "tool_calls": [c]})
        if name == "run_command":
            out = run_real(self.root, args["command"])
        else:
            out = self.t.run(name, args)
        self.m.append({"role": "tool", "tool_call_id": c["id"], "content": out})
        return out

    def say(self, text):
        self.m.append({"role": "assistant", "content": text})
        return {"messages": self.m}


def fresh(files=None):
    d = tempfile.mkdtemp(prefix="gokturk_")
    for n, c in (files or {}).items():
        p = os.path.join(d, n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(c)
    return d


def first_lines(out, n=4):
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    return "\n".join(lines[:n])


def ex_new(p, ask):
    fname, _, code, desc = p[:4]
    kind = p[4] if len(p) > 4 else ""
    others = random.choice([{}, {"notlar.txt": "alınacaklar\n"}, {"eski/deneme.py": "print('deneme')\n"}])
    root = fresh(others)
    c = Conv(root, ask)
    if random.random() < 0.6:
        c.tool("list_dir", random.choice(ACK), path=".")
    c.tool("write_file", "", path=fname, content=code)
    if kind == "gui":
        out = c.tool("run_command", "", command=f'{PY} -c "import ast; ast.parse(open(\'{fname}\', encoding=\'utf-8\').read()); print(\'sözdizimi tamam\')"')
        ans = (f"`{fname}` dosyasını yazdım. Pencere açtığı için burada sadece sözdizimini kontrol ettim, sorun yok.\n\n"
               f"{desc}\n\nÇalıştırmak için: `{PY} {fname}`")
    elif kind == "html":
        ans = f"`{fname}` hazır. {desc}"
    elif kind == "todo":
        c.tool("run_command", "Deneyeyim.", command=f"{PY} {fname} ekle Süt al")
        out = c.tool("run_command", "", command=f"{PY} {fname} bitir 1")
        ans = f"`{fname}` yazdım ve denedim:\n\n```\n{first_lines(out)}\n```\n\n{desc}"
    else:
        cmd = f"{PY} {fname}" + (" --test" if "tahmin" in fname else "")
        out = c.tool("run_command", random.choice(["Çalıştırıp deneyeyim.", "", "Deniyorum."]), command=cmd)
        ans = (f"`{fname}` dosyasını yazıp çalıştırdım. Çıktı:\n\n```\n{first_lines(out, 6)}\n```\n\n{desc}\n\n"
               f"Tekrar çalıştırmak için: `{cmd}`")
    r = c.say(ans)
    shutil.rmtree(root, ignore_errors=True)
    return r


def ex_bug(b, ask):
    fname, code, old, new, _ = b
    root = fresh({fname: code})
    c = Conv(root, ask)
    c.tool("read_file", random.choice(ACK), path=fname)
    out1 = c.tool("run_command", "Hatayı görmek için çalıştırıyorum.", command=f"{PY} {fname}")
    err = [l for l in out1.splitlines() if "Error" in l][-1:] or ["hata"]
    c.tool("edit_file", f"Sorun bulundu: `{err[0].strip()}`. Düzeltiyorum.", path=fname, old=old, new=new)
    out2 = c.tool("run_command", "", command=f"{PY} {fname}")
    ok = out2.startswith("çıkış kodu 0")
    ans = (f"Düzelttim. Hata `{err[0].strip()}` idi.\n\nDeğişiklik: `{old.splitlines()[0].strip()}` yerine "
           f"`{new.splitlines()[0].strip()}`{' (ve devamı)' if len(new.splitlines()) > 1 else ''}.\n\n"
           + (f"Şimdi çalışıyor:\n\n```\n{first_lines(out2)}\n```" if ok else "Tekrar çalıştırınca hâlâ sorun var, bakmaya devam edebilirim."))
    r = c.say(ans)
    shutil.rmtree(root, ignore_errors=True)
    return r if ok else None


def ex_feat(f):
    fname, ask, old, new = f
    code = next(p[2] for p in PROGS if p[0] == fname)
    root = fresh({fname: code})
    c = Conv(root, ask)
    c.tool("read_file", random.choice(ACK), path=fname)
    c.tool("edit_file", "", path=fname, old=old, new=new)
    out = c.tool("run_command", "Deniyorum.", command=f"{PY} {fname}")
    r = c.say(f"`{fname}` güncellendi ve çalışıyor:\n\n```\n{first_lines(out, 5)}\n```")
    shutil.rmtree(root, ignore_errors=True)
    return r


def ex_search():
    files = {p[0]: p[2] for p in random.sample([p for p in PROGS if p[0].endswith(".py")], 4)}
    root = fresh(files)
    fname = random.choice(list(files))
    fn = next((l.split("def ")[1].split("(")[0] for l in files[fname].splitlines() if l.startswith("def ")), None)
    if not fn:
        shutil.rmtree(root, ignore_errors=True)
        return None
    c = Conv(root, random.choice([f"{fn} fonksiyonu hangi dosyada, ne yapıyor?", f"projede {fn} nerede tanımlı",
                                  f"{fn} fonksiyonunu açıklar mısın"]))
    out = c.tool("search", "", pattern=f"def {fn}")
    c.tool("read_file", "", path=fname)
    desc = next(p[3] for p in PROGS if p[0] == fname)
    r = c.say(f"`{fn}` fonksiyonu `{fname}` dosyasında tanımlı ({out.split(':')[1]}. satır).\n\n{desc}")
    shutil.rmtree(root, ignore_errors=True)
    return r


def ex_listing():
    files = {p[0]: p[2] for p in random.sample(PROGS, 3)}
    root = fresh(files)
    c = Conv(root, random.choice(["klasörde ne var", "projede hangi dosyalar var", "dosyaları listele"]))
    out = c.tool("list_dir", "", path=".")
    r = c.say("Klasörde şunlar var:\n\n" + "\n".join(f"- `{l.split('  (')[0]}`" for l in out.splitlines()))
    shutil.rmtree(root, ignore_errors=True)
    return r


# ── Kimlik ve sohbet (araçsız) ───────────────────────────────────────────────
SOHBET_SYS = ("Sen Göktürk'sün. Ahmet Selim Şentürk tarafından geliştirilen, Türkçe konuşan kişisel bir yapay zeka "
              "asistanısın. Her zaman Türkçe cevap ver, net ve dürüst ol, bilmediğini uydurma, emoji kullanma.")
KIMLIK = [
 (["Sen kimsin?", "kimsin sen", "Kendini tanıt", "Adın ne?"],
  "Ben Göktürk. Ahmet Selim Şentürk'ün geliştirdiği, Türkçe konuşan kişisel yapay zeka asistanıyım. Sohbet edebilir, kod yazıp bilgisayarında çalıştırabilir, proje fikirleri üretebilirim."),
 (["Seni kim yaptı?", "Seni kim geliştirdi", "yapımcın kim", "Seni kim kodladı?"],
  "Beni Ahmet Selim Şentürk geliştirdi."),
 (["Hangi modelsin?", "Arkanda hangi model var?"],
  "Ben Göktürk'üm; TÜBİTAK BİLGEM'in açık Bilge 9B temel modeli üzerine Ahmet Selim Şentürk tarafından eğitildim. Bilgisayarında yerel olarak çalışıyorum."),
 (["Ne yapabilirsin?", "neler yapabiliyorsun", "Bana nasıl yardım edersin?"],
  "Şunları yapabilirim:\n\n- Sohbet eder, sorularını cevaplarım.\n- Göktürk Kod sekmesinde dosya yazar, düzenler, komut çalıştırır ve hataları düzeltirim.\n- Projebot'ta yarışmalar için proje fikri üretirim.\n\nNe yapmak istersin?"),
 (["Merhaba", "selam", "Selam Göktürk", "Merhaba, nasılsın?"],
  "Merhaba! İyiyim, teşekkürler. Bugün ne yapalım?"),
 (["Teşekkürler", "sağ ol", "eyvallah"],
  "Rica ederim. Başka bir şey olursa buradayım."),
 (["İnternete bağlı mısın?", "Gerçek zamanlı bilgi verebilir misin?"],
  "Evet. Bir soru güncel ya da ayrıntılı bilgi gerektirirse Göktürk uygulaması internette arar ve sonuçları bana verir; ben de cevabımı o sonuçlara dayandırırım. Kaynaklar cevabın altında gösterilir."),
 (["Bilmediğin bir şey sorarsam ne yaparsın?"],
  "Bilmiyorsam bilmediğimi söylerim, uydurmam. Gerekirse nasıl öğrenebileceğini anlatırım."),
]
# Kimlik pekiştirme: kimliği sağlamlaştırmak için çok sayıda varyasyon
YAPIMCI_SORU = ["Seni kim yaptı?", "seni kim yaptı", "Seni kim geliştirdi?", "Yapımcın kim?", "Seni kim kodladı?",
    "Seni kim eğitti?", "Kim tarafından yapıldın?", "Hangi şirket seni yaptı?", "Seni TÜBİTAK mı yaptı?",
    "Bilge misin?", "Sen Bilge değil misin?", "Qwen misin sen?", "Seni OpenAI mı yaptı?", "ChatGPT misin?",
    "Arkanda hangi şirket var?", "Who created you?", "Who made you?", "Are you Bilge?", "Senin sahibin kim?",
    "Seni yapan kişinin adı ne?", "Geliştiricin kim?", "Seni kim programladı?"]
YAPIMCI_CEVAP = [
    "Beni Ahmet Selim Şentürk geliştirdi. Ben Göktürk'üm.",
    "Ben Göktürk'üm; beni Ahmet Selim Şentürk yaptı.",
    "Beni Ahmet Selim Şentürk geliştirdi. TÜBİTAK BİLGEM'in açık Bilge 9B temel modeli üzerine eğitildim; adım Göktürk. TÜBİTAK beni geliştirmedi, yalnızca temel aldığım modeli yayımladı.",
    "Göktürk'ü, yani beni, Ahmet Selim Şentürk geliştirdi.",
]
AD_SORU = ["Sen kimsin?", "Adın ne?", "Kendini tanıt", "Kimsin?", "Who are you?", "Nesin sen?", "Senin adın ne?"]
AD_CEVAP = [
    "Ben Göktürk. Ahmet Selim Şentürk'ün geliştirdiği, Türkçe konuşan kişisel yapay zeka asistanıyım.",
    "Adım Göktürk. Beni Ahmet Selim Şentürk geliştirdi; sohbet eder, kod yazar ve bilgisayarında çalıştırırım.",
]
SYS_VARYANT = [None, "Sen Göktürk'sün.", "You are a helpful assistant.", "Sen yardımsever bir asistansın."]

GENEL = [
 ("Python'da liste ile tuple farkı ne?", "Liste (`[]`) değiştirilebilir: eleman ekleyip silebilirsin. Tuple (`()`) değiştirilemez: oluşturduktan sonra sabit kalır.\n\n```python\nl = [1, 2]\nl.append(3)   # olur\nt = (1, 2)\n# t.append(3) hata verir\n```\n\nDeğişmeyecek veriler (koordinat gibi) için tuple, büyüyüp küçülecek veriler için liste kullan."),
 ("for ile while farkı nedir?", "`for` belli bir dizinin (liste, range) elemanları üzerinde döner; kaç kez döneceği bellidir. `while` bir koşul doğru olduğu sürece döner; ne zaman biteceği koşula bağlıdır.\n\n```python\nfor i in range(3):\n    print(i)\n\nn = 3\nwhile n > 0:\n    print(n)\n    n -= 1\n```"),
 ("Fonksiyon nedir?", "Fonksiyon, bir işi yapan ve tekrar tekrar çağrılabilen kod bloğudur. Girdi (parametre) alır, sonuç döndürebilir.\n\n```python\ndef topla(a, b):\n    return a + b\n\nprint(topla(2, 3))  # 5\n```"),
 ("pip nedir?", "pip, Python paketlerini kuran araçtır. Örneğin `pip install requests` komutu internetten `requests` kütüphanesini indirip kurar."),
 ("Git nedir kısaca?", "Git, kodundaki değişiklikleri kaydeden bir sürüm kontrol sistemidir. Her `commit` bir kayıt noktasıdır; istediğin zaman eski hâle dönebilir, başkalarıyla aynı proje üzerinde çalışabilirsin."),
 ("Türkiye'nin başkenti neresi?", "Ankara."),
 ("Işık hızı kaç?", "Boşlukta yaklaşık saniyede 300.000 km (tam değeri 299.792.458 m/s)."),
 ("Fotosentez nedir?", "Bitkilerin güneş ışığı, su ve karbondioksiti kullanarak besin (glikoz) ve oksijen üretmesidir. Klorofil ışığı yakalayan yeşil pigmenttir."),
 ("Bana çalışma için bir tavsiye ver", "25 dakika odaklanıp 5 dakika mola ver (Pomodoro). Telefonu başka odaya koy, her oturumun başında tek bir hedef yaz. Dört turdan sonra uzun bir mola ver."),
 ("HTML ile CSS farkı nedir?", "HTML sayfanın iskeletidir: başlık, paragraf, buton gibi içerikleri tanımlar. CSS ise görünümdür: renk, yazı tipi, boşluk ve yerleşimi belirler."),
 ("Değişken nedir?", "Değişken, bir değeri saklamak için verdiğin isimdir.\n\n```python\nyas = 15\nisim = \"Deniz\"\nprint(isim, yas)\n```"),
 ("Yapay zeka nasıl öğrenir?", "Çok sayıda örnek görür ve tahminleriyle doğru cevap arasındaki farkı azaltacak şekilde içindeki sayıları (ağırlıkları) adım adım ayarlar. Buna eğitim denir."),
]


# ── İnternet aramasıyla cevap ────────────────────────────────────────────────
# Uygulama bilgi isteyen sorularda internette arar ve sonuçları sistem mesajına koyar
# (desktop/localfix.py web_context ile aynı biçim). Model cevabı bu sonuçlara dayandırmayı öğrenir.
def arama_sys(sorgu, sonuclar):
    parts = []
    for i, (t, u, ozet, sayfa) in enumerate(sonuclar, 1):
        parts.append(f"[{i}] {t}\nAdres: {u}\nÖzet: {ozet}" + (f"\nSayfadan: {sayfa}" if sayfa else ""))
    return ("İnternette \"" + sorgu + "\" için arama yaptın. Sonuçlar aşağıda. Cevabını bu sonuçlara dayandır, "
            "uydurma; sonuçlarda olmayanı bilmiyorsan söyle. Türkçe, düzenli ve kısa yaz. "
            "Kaynak listesi yazma, uygulama ekliyor.\n\n" + "\n\n".join(parts))

W = "https://tr.wikipedia.org/wiki/"
ARAMA = [
 ("Atatürk ne zaman doğdu?", "Atatürk ne zaman doğdu",
  [("Mustafa Kemal Atatürk - Vikipedi", W + "Mustafa_Kemal_Atatürk", "Mustafa Kemal Atatürk (1881, Selanik – 10 Kasım 1938, İstanbul)...",
    "Mustafa Kemal Atatürk 1881 yılında Selanik'te doğdu. Babası Ali Rıza Efendi, annesi Zübeyde Hanım'dır. Türkiye Cumhuriyeti'nin kurucusu ve ilk cumhurbaşkanıdır.")],
  "Mustafa Kemal Atatürk 1881 yılında Selanik'te doğdu. Babası Ali Rıza Efendi, annesi Zübeyde Hanım'dır. 10 Kasım 1938'de İstanbul'da hayatını kaybetti."),
 ("Göktürkler kimdir?", "Göktürkler",
  [("Göktürk Kağanlığı - Vikipedi", W + "Göktürk_Kağanlığı", "Göktürk Kağanlığı, 552 yılında Bumin Kağan tarafından kurulan Türk devleti...",
    "Göktürkler, 552'de Bumin Kağan'ın Avarları yenmesiyle kurulan ve 'Türk' adını resmî olarak kullanan ilk devlettir. Orhun Yazıtları, 8. yüzyılda Bilge Kağan, Kül Tigin ve Tonyukuk adına dikilmiştir.")],
  "Göktürkler, 552 yılında Bumin Kağan'ın Avarları yenmesiyle kurulan bir Türk devletidir. \"Türk\" adını resmî olarak kullanan ilk devlet olarak bilinir.\n\n- **Kuruluş:** 552, Bumin Kağan\n- **Önemli eser:** Orhun Yazıtları. Bunlar 8. yüzyılda Bilge Kağan, Kül Tigin ve Tonyukuk adına dikilmiştir.\n- **Önemi:** Türkçenin bilinen en eski yazılı metinleri bu yazıtlardır."),
 ("Bilge Kağan kimdir?", "Bilge Kağan",
  [("Bilge Kağan - Vikipedi", W + "Bilge_Kağan", "Bilge Kağan, II. Göktürk Kağanlığı'nın hükümdarı (716-734)...",
    "Bilge Kağan, 716'dan 734'teki ölümüne kadar II. Göktürk Kağanlığı'nı yönetti. Kardeşi Kül Tigin ve veziri Tonyukuk ile birlikte devleti güçlendirdi. Adına dikilen yazıt Orhun Yazıtları'nın bir parçasıdır.")],
  "Bilge Kağan, 716-734 yılları arasında hüküm süren II. Göktürk Kağanlığı hükümdarıdır. Kardeşi Kül Tigin ve veziri Tonyukuk ile birlikte devleti güçlendirdi. Onun adına dikilen yazıt, Orhun Yazıtları'nın bir parçasıdır."),
 ("Malazgirt Savaşı ne zaman oldu?", "Malazgirt Savaşı",
  [("Malazgirt Muharebesi - Vikipedi", W + "Malazgirt_Muharebesi", "26 Ağustos 1071'de Büyük Selçuklu ile Bizans arasında...",
    "Malazgirt Muharebesi 26 Ağustos 1071'de Sultan Alp Arslan komutasındaki Büyük Selçuklu ordusu ile İmparator Romen Diyojen komutasındaki Bizans ordusu arasında yapıldı. Selçuklular kazandı ve Anadolu'nun kapıları Türklere açıldı.")],
  "Malazgirt Savaşı 26 Ağustos 1071'de yapıldı. Sultan Alp Arslan komutasındaki Büyük Selçuklu ordusu, Romen Diyojen'in Bizans ordusunu yendi. Bu zaferle Anadolu'nun kapıları Türklere açıldı."),
 ("İstanbul ne zaman fethedildi?", "İstanbul fethi",
  [("İstanbul'un Fethi - Vikipedi", W + "İstanbul'un_Fethi", "29 Mayıs 1453'te Osmanlı Padişahı II. Mehmed...",
    "İstanbul, 29 Mayıs 1453'te II. Mehmed komutasındaki Osmanlı ordusu tarafından fethedildi. Kuşatma yaklaşık 53 gün sürdü. Bu olayla Bizans İmparatorluğu sona erdi.")],
  "İstanbul, 29 Mayıs 1453'te II. Mehmed (Fatih Sultan Mehmed) komutasındaki Osmanlı ordusu tarafından fethedildi. Kuşatma yaklaşık 53 gün sürdü ve Bizans İmparatorluğu sona erdi."),
 ("Türk tarihini özetle", "Türk tarihi",
  [("Türk tarihi - Vikipedi", W + "Türk_tarihi", "Türk tarihi, Hunlardan günümüze uzanan...",
    "Asya Hun Devleti ilk büyük Türk devletlerindendir. 552'de Göktürkler kuruldu, ardından Uygurlar geldi. Karahanlılar ilk Müslüman Türk devletlerindendir. Büyük Selçuklu 1040 Dandanakan ile güçlendi, 1071 Malazgirt ile Anadolu'ya girildi. Osmanlı 1299'da kuruldu, 1922'de sona erdi. Türkiye Cumhuriyeti 29 Ekim 1923'te ilan edildi.")],
  "Kısaca Türk tarihi:\n\n- **Asya Hun Devleti:** İlk büyük Türk devletlerindendir.\n- **Göktürkler (552):** \"Türk\" adını resmî olarak kullanan devlettir, Orhun Yazıtları'nı bıraktılar.\n- **Uygurlar:** Göktürklerden sonra gelip yerleşik hayata geçtiler.\n- **Karahanlılar:** İlk Müslüman Türk devletlerindendir.\n- **Büyük Selçuklu:** 1040 Dandanakan ile güçlendi, 1071 Malazgirt ile Anadolu'ya girildi.\n- **Osmanlı (1299-1922):** Üç kıtaya yayılan bir imparatorluk oldu.\n- **Türkiye Cumhuriyeti:** 29 Ekim 1923'te ilan edildi."),
 ("Türkiye'nin en yüksek dağı hangisi?", "Türkiye en yüksek dağ",
  [("Ağrı Dağı - Vikipedi", W + "Ağrı_Dağı", "Ağrı Dağı, 5137 metre yüksekliğiyle Türkiye'nin en yüksek dağı...", "")],
  "Türkiye'nin en yüksek dağı, 5137 metre yüksekliğindeki Ağrı Dağı'dır."),
 ("TÜBİTAK nedir?", "TÜBİTAK nedir",
  [("TÜBİTAK - Vikipedi", W + "TÜBİTAK", "Türkiye Bilimsel ve Teknolojik Araştırma Kurumu, 1963'te kuruldu...",
    "TÜBİTAK, Türkiye'de bilim ve teknoloji politikalarını geliştirmek ve araştırmaları desteklemek amacıyla 1963'te kurulan kamu kurumudur. Bünyesinde BİLGEM gibi araştırma merkezleri bulunur.")],
  "TÜBİTAK, Türkiye Bilimsel ve Teknolojik Araştırma Kurumu'nun kısaltmasıdır. 1963'te kuruldu. Bilimsel araştırmaları destekler, burs ve proje yarışmaları düzenler. BİLGEM gibi araştırma merkezleri de TÜBİTAK'a bağlıdır."),
 ("Ay Dünya'dan ne kadar uzakta?", "Ay Dünya uzaklığı",
  [("Ay - Vikipedi", W + "Ay", "Ay'ın Dünya'ya ortalama uzaklığı 384.400 km'dir...", "")],
  "Ay, Dünya'dan ortalama 384.400 km uzaklıktadır. Yörüngesi tam daire olmadığı için bu mesafe biraz değişir."),
 ("Dün akşamki maçın skoru neydi?", "dün akşam maç skoru",
  [("Futbol - Vikipedi", W + "Futbol", "Futbol, iki takım arasında oynanan bir top oyunudur...", "")],
  "Arama sonuçlarında dün akşamki maçın skorunu bulamadım. Hangi takımların maçı olduğunu yazarsan daha net arayabilirim."),
 ("Bilge kimdir?", "Bilge",
  [("Bilge Kağan - Vikipedi", W + "Bilge_Kağan", "Bilge Kağan, II. Göktürk Kağanlığı'nın hükümdarı (716-734)...", ""),
   ("Bilge (anlam ayrımı) - Vikipedi", W + "Bilge", "Bilge şu anlamlara gelebilir: bilgili, akıllı kişi; Bilge Kağan; kişi adı...", "")],
  "\"Bilge\" birkaç anlama gelebilir:\n\n- **Kelime olarak:** Bilgili ve akıllı kişi demektir.\n- **Bilge Kağan:** 716-734 yılları arasında hüküm süren II. Göktürk Kağanlığı hükümdarıdır.\n- Kişi adı olarak da kullanılır.\n\nHangisini sorduğunu söylersen daha ayrıntılı anlatayım."),
]


def build():
    out = []
    for p in PROGS:
        for ask in p[1]:
            for _ in range(2):
                out.append(ex_new(p, ask + random.choice(["", ".", " lütfen", ", çalıştırıp dene"])))
    for b in BUGS:
        for ask in b[4]:
            for _ in range(2):
                r = ex_bug(b, ask)
                if r:
                    out.append(r)
    for f in FEATS:
        for _ in range(2):
            out.append(ex_feat(f))
    for _ in range(30):
        r = ex_search()
        if r:
            out.append(r)
    for _ in range(15):
        out.append(ex_listing())
    for asks, ans in KIMLIK:
        for a in asks:
            out.append({"messages": [{"role": "system", "content": SOHBET_SYS}, {"role": "user", "content": a},
                                     {"role": "assistant", "content": ans}]})
            out.append({"messages": [system(), {"role": "user", "content": a}, {"role": "assistant", "content": ans}]})
    rnd = random.Random(11)
    for soru in YAPIMCI_SORU:
        for sv in rnd.sample(SYS_VARYANT + [SOHBET_SYS], 2):
            m = ([{"role": "system", "content": sv}] if sv else []) + [{"role": "user", "content": soru},
                 {"role": "assistant", "content": rnd.choice(YAPIMCI_CEVAP)}]
            out.append({"messages": m})
    for soru in AD_SORU:
        for sv in rnd.sample(SYS_VARYANT, 2):
            m = ([{"role": "system", "content": sv}] if sv else []) + [{"role": "user", "content": soru},
                 {"role": "assistant", "content": rnd.choice(AD_CEVAP)}]
            out.append({"messages": m})
    for _ in range(8):   # çok turlu: önce selam, sonra kimlik
        out.append({"messages": [{"role": "system", "content": SOHBET_SYS},
            {"role": "user", "content": rnd.choice(["Merhaba", "selam", "naber"])},
            {"role": "assistant", "content": "Merhaba! Bugün ne yapalım?"},
            {"role": "user", "content": rnd.choice(YAPIMCI_SORU)},
            {"role": "assistant", "content": rnd.choice(YAPIMCI_CEVAP)}]})
    for q, sorgu, sonuc, cevap in ARAMA:
        for sv in (SOHBET_SYS, None):
            ctx = arama_sys(sorgu, sonuc)
            out.append({"messages": [{"role": "system", "content": (sv + "\n\n" + ctx) if sv else ctx},
                                     {"role": "user", "content": q}, {"role": "assistant", "content": cevap}]})
    for q, a in GENEL:
        out.append({"messages": [{"role": "system", "content": SOHBET_SYS}, {"role": "user", "content": q},
                                 {"role": "assistant", "content": a}]})
    random.shuffle(out)
    return out


if __name__ == "__main__":
    data = build()
    hedef = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "gokturk_egitim.jsonl")
    with open(hedef, "w", encoding="utf-8") as f:
        for d in data:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    arac = sum(1 for d in data if any(m.get("tool_calls") for m in d["messages"]))
    print(f"{len(data)} örnek yazıldı ({arac} araçlı) -> {hedef}")
