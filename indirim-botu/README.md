# İndirim Botu

Ücretsiz çalışan, GitHub Actions üzerinde kurulu fiyat takip botu.

- **Takip:** Siteye ürün adı ya da Akakçe linki yazarsın. Bot günde 4 kez (06:23, 12:23, 18:23,
  00:23) Akakçe'de tüm mağazaların fiyatlarını karşılaştırır. Link `https://www.` olmadan da yapıştırılabilir. Fiyat düşerse ya da hedef fiyatın altına inerse mail atar.
- **Fırsatlar:** Akakçe'nin "fiyatı düşen ürünler" listesinden şu an **son 2 ayın en düşük
  fiyatında** olanları gösterir.
- **Ürün bul:** İstediğin özellikleri, bütçeni ve çıkış yılını yazarsın. Bot (Google Gemini
  yapay zekası + Akakçe) uygun ürünleri, en ucuz fiyatlarını ve satıcı linklerini bulur.
  Sohbetler kaydedilir; listedeki çöp kutusuyla tek tek ya da "Tümünü sil" ile silinebilir.

Site: https://asil74775-arch.github.io/coode/indirim/

## Kurulum (bir kez)

1. **Mail:** Google hesabında 2 adımlı doğrulama açık olmalı. https://myaccount.google.com/apppasswords
   adresinden bir *uygulama şifresi* oluştur. Sonra depoda **Settings → Secrets and variables → Actions →
   New repository secret** ile ekle:
   - `GMAIL_ADRES`: Gmail adresin
   - `GMAIL_UYGULAMA_SIFRESI`: 16 haneli uygulama şifresi
   - `MAIL_ALICI` (isteğe bağlı): mailin gideceği başka bir adres
2. **Yapay zeka anahtarı (Ürün bul için):** https://aistudio.google.com/apikey adresinden ücretsiz bir
   Gemini API anahtarı oluştur ve aynı yere `GEMINI_API_KEY` adıyla gizli anahtar olarak ekle.
   Varsayılan model `gemini-4-hydrogen`; yoğunsa bot sırayla diğer ücretsiz Gemini modellerine
   geçer (3.8 Flash, 3.6 Flash, 3.5 Flash-Lite, 3.1 Flash-Lite). İlk modeli değiştirmek istersen
   **Variables** sekmesine `GEMINI_MODEL` ekleyebilirsin.
3. **Site anahtarı:** Sitede sağ üstteki ⚙ simgesine bas, oradaki adımlarla bir *fine-grained token*
   oluştur (yalnızca `coode` deposu; Contents ve Actions = Read and write) ve yapıştır.
   Anahtar sadece kendi tarayıcında saklanır.
4. Depo herkese açık olduğu için takip listen ve sohbetlerin de herkese açık görünür.
   Mail adresin ve şifren gizli anahtar olarak saklandığından görünmez.

## Mail ayarını denemek

Depoda **Actions → İndirim botu - fiyat kontrolü → Run workflow** menüsünde `mail-testi` seçip çalıştır.
Ayar doğruysa takip listesinin özetiyle bir deneme maili gelir; yanlışsa iş kırmızı olur ve kayıtta nedeni yazar.
GitHub zamanlanmış işleri yoğun saatlerde birkaç dakika (nadiren daha fazla) geciktirebilir.

## Dosyalar

- `akakce.py`: Akakçe'den fiyat, satıcı linki, 6 aylık fiyat geçmişi ve özellik okuma
- `bot.py`: günlük kontrol, fırsat listesi, mail
- `bulucu.py`: "Ürün bul" sohbeti
- `../docs/indirim/`: site (Kloro tasarımı) ve `data/` altında botun verileri
- `../.github/workflows/indirim.yml`, `urun-bul.yml`: zamanlanmış ve elle tetiklenen işler

Not: Cimri bot korumasıyla (Cloudflare) otomatik istekleri engellediği için kullanılmıyor.
Akakçe aynı mağazaların fiyatlarını zaten karşılaştırıyor.
