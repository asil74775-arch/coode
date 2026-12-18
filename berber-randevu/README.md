# 💈 Berber Randevu (iPhone)

Berberler için sade bir randevu uygulaması (SwiftUI, iOS 16+).

## Özellikler
- **Randevular sekmesi:** Üstte kaydırılabilir gün şeridi (takvimden de gün seçilir). Altta o günün saat kutucukları.
- **Boş kutucuğa dokununca:** müşterinin isteği (hizmetler, tahmini ücret) seçilir, ardından müşteri:
  - **Rehberden seç** (iPhone'un kendi rehber seçicisi)
  - **Yapıştır** — son arayanın numarası (aşağıya bakın)
  - **Son müşteriler** listesinden tek dokunuş
  - Elle ad/telefon girişi
- **Randevu detayı:** Ara, WhatsApp veya SMS ile hatırlatma, saati taşıma, hizmet/fiyat ve not düzenleme, silme.
- **Müşteriler sekmesi:** müşteriler ve kaç randevu aldıkları.
- **Hatırlatma bildirimi:** her randevudan önce (5 dk – 2 saat, Ayarlar'dan seçilir) saat, müşteri, istek ve ücretle bildirim gelir.
- **Ayarlar:** ilk randevu saati, son randevunun bitiş saati, kaç dakikada bir müşteri alındığı, hizmet ve fiyat listesi.
- Veriler telefonda saklanır; internet gerekmez.

### "Son arayanlar" hakkında
Apple, hiçbir uygulamanın iPhone'daki arama geçmişini okumasına izin vermez (App Store dışından yüklense bile).
Bu yüzden uygulama şu kısayolu kullanır:
1. Telefon › **Son Aramalar** › numaranın yanındaki **ⓘ** › numaraya basılı tutun › **Kopyala**
2. Uygulamada **Yapıştır**'a dokunun. Numara kayıtlı müşteriyse veya rehberdeyse ad kendiliğinden gelir.

## Yayınlamadan iPhone'a yükleme

### Yol A — Mac'iniz yoksa (Windows + Sideloadly, ücretsiz)
1. GitHub'da **Actions › "Berber Randevu - iPhone (.ipa)"** iş akışını çalıştırın (bu klasör değişince kendisi de çalışır).
   İş bitince sayfanın altındaki **BerberRandevu-ipa** dosyasını indirip zip'ten çıkarın.
2. Windows'a **iTunes** (Apple'ın sitesinden, Microsoft Store sürümü değil) ve **Sideloadly** kurun.
3. iPhone'u kabloyla bağlayın, Sideloadly'ye `.ipa` dosyasını sürükleyin, Apple Kimliğinizi girip **Start**'a basın.
4. iPhone'da: **Ayarlar › Genel › VPN ve Aygıt Yönetimi** › Apple Kimliğiniz › **Güven**.
5. iOS 16 ve sonrası: **Ayarlar › Gizlilik ve Güvenlik › Geliştirici Modu**'nu açın (telefon yeniden başlar).

> Ücretsiz Apple Kimliği ile yüklenen uygulama **7 günde bir** yenilenmelidir (Sideloadly ile tekrar yükleyin;
> veriler silinmez). Yıllık 99 $'lık Apple Developer hesabıyla bu süre 1 yıla çıkar.

### Yol B — Mac varsa (Xcode)
```bash
brew install xcodegen
cd berber-randevu
xcodegen generate
open BerberRandevu.xcodeproj
```
Xcode › proje › **Signing & Capabilities** › Team: Apple Kimliğiniz (gerekirse Bundle ID'yi benzersiz yapın, örn. `com.adiniz.randevu`).
iPhone'u bağlayıp ▶︎ Çalıştır. Aynı 7 gün / 1 yıl kuralı geçerlidir.

### Yol C — Ücretli geliştirici hesabıyla TestFlight
99 $/yıl hesapla uygulamayı App Store'da herkese açmadan **TestFlight** üzerinden kendinize ve çalışanlarınıza
dağıtabilirsiniz (90 günlük sürümler, kablo gerekmez).
