# İndirim Botu

Ücretsiz çalışan, GitHub Actions üzerinde kurulu fiyat takip botu.

- **Takip:** Siteye ürün adı ya da Akakçe linki yazarsın. Bot her sabah 08:17'de Akakçe'de
  tüm mağazaların fiyatlarını karşılaştırır. Fiyat düşerse ya da hedef fiyatın altına inerse mail atar.
- **Fırsatlar:** Akakçe'nin "fiyatı düşen ürünler" listesinden şu an **son 2 ayın en düşük
  fiyatında** olanları gösterir.
- **Ürün bul:** İstediğin özellikleri, bütçeni ve çıkış yılını yazarsın. Bot (GitHub Models
  yapay zekası + Akakçe) uygun ürünleri, en ucuz fiyatlarını ve satıcı linklerini bulur.
  Sohbetler kaydedilir.

Site: https://asil74775-arch.github.io/coode/indirim/

## Kurulum (bir kez)

1. **Mail:** Google hesabında 2 adımlı doğrulama açık olmalı. https://myaccount.google.com/apppasswords
   adresinden bir *uygulama şifresi* oluştur. Sonra depoda **Settings → Secrets and variables → Actions →
   New repository secret** ile ekle:
   - `GMAIL_ADRES`: Gmail adresin
   - `GMAIL_UYGULAMA_SIFRESI`: 16 haneli uygulama şifresi
   - `MAIL_ALICI` (isteğe bağlı): mailin gideceği başka bir adres
2. **Site anahtarı:** Sitede sağ üstteki ⚙ simgesine bas, oradaki adımlarla bir *fine-grained token*
   oluştur (yalnızca `coode` deposu; Contents ve Actions = Read and write) ve yapıştır.
   Anahtar sadece kendi tarayıcında saklanır.
3. Depo herkese açık olduğu için takip listen ve sohbetlerin de herkese açık görünür.
   Mail adresin ve şifren gizli anahtar olarak saklandığından görünmez.

## Dosyalar

- `akakce.py`: Akakçe'den fiyat, satıcı linki, 6 aylık fiyat geçmişi ve özellik okuma
- `bot.py`: günlük kontrol, fırsat listesi, mail
- `bulucu.py`: "Ürün bul" sohbeti
- `../docs/indirim/`: site (Kloro tasarımı) ve `data/` altında botun verileri
- `../.github/workflows/indirim.yml`, `urun-bul.yml`: zamanlanmış ve elle tetiklenen işler

Not: Cimri bot korumasıyla (Cloudflare) otomatik istekleri engellediği için kullanılmıyor.
Akakçe aynı mağazaların fiyatlarını zaten karşılaştırıyor.
