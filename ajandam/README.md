# Ajandam — Günlük Planlayıcı

Randevu, toplantı, ders, gezi, görev ve doğum günlerini planlayıp **zamanı gelince bildirim** alan mobil uygulama.

- **Android uygulaması:** [Ajandam.apk](https://github.com/asil74775-arch/coode/releases/download/ajandam/Ajandam.apk) — telefonda indir, aç, Yükle.
- **Web sürümü:** https://asil74775-arch.github.io/coode/ajandam/ (tarayıcıda hatırlatmalar yalnızca sayfa açıkken gelir)

## Özellikler
- **Gün / Takvim / Liste** görünümleri; hafta şeridi, sağa-sola kaydırarak gün değiştirme
- **Hızlı ekle:** `yarın 14:30 dişçi randevusu`, `her salı saat 10 matematik dersi`,
  `25 aralık kapadokya gezisi`, `cuma 14:00-15:30 proje toplantısı`, `hafta içi her gün 7:30 spor`
  — tarih, saat, tekrar ve kategori yazıdan anlaşılır
- 7 kategori: Randevu, Toplantı, Ders, Gezi, Görev, Doğum günü, Diğer
- Tekrar: her gün, hafta içi, her hafta, her ay, her yıl (bitiş tarihiyle); tekrarın tek gününü silme
- Çok günlü planlar (gezi, tatil)
- Plan başına birden çok hatırlatma (zamanında, 5/15/30 dk, 1–2 saat, 1–2 gün, 1 hafta önce)
- **Android:** uygulama kapalıyken ve telefon yeniden başladıktan sonra da bildirim;
  bildirimde **10 dk ertele** ve **Tamamlandı** düğmeleri; her sabah **günlük özet**
- Geciken planlar, arama ve kategori süzgeci, açık/koyu tema
- Yedekle / geri yükle (JSON). Veriler yalnızca cihazda durur, internete gönderilmez.

## Klasörler
| Yer | İçerik |
|---|---|
| `docs/ajandam/` | Arayüz (HTML/CSS/JS). GitHub Pages'te yayınlanır **ve** APK'nın içine konur — tek kaynak. |
| `docs/ajandam/core.js` | Tarih/tekrar hesapları, hatırlatma listesi, Türkçe hızlı ekleme ayrıştırıcısı |
| `ajandam/android/` | Android kabuğu: WebView + AlarmManager bildirimleri (Java) |
| `ajandam/test/` | Çekirdek testleri: `node --test ajandam/test/core.test.js` |
| `.github/workflows/ajandam.yml` | Test + APK derleme; `main`'de sürüm sayfasına yükleme |

## Nasıl güncellenir?
`docs/ajandam/` içindeki bir dosyayı değiştirip `main`'e gönder → GitHub Actions testleri çalıştırır,
APK'yı derler ve `ajandam` sürümündeki **Ajandam.apk**'yı yeniler. Yeni APK eskisinin üzerine kurulur
(aynı imza: `ajandam/android/app/ajandam.keystore`), planlar silinmez.

## Bildirimler gelmiyorsa
Uygulamada **Ayarlar → Bildirimler**: bildirim izni ve "Tam zamanında hatırlatma" açık olmalı.
Xiaomi, Huawei, Oppo, Samsung gibi telefonlarda **Pil kısıtlaması → Kaldır**'a dokun; gerekirse
telefon ayarlarından uygulamaya "Otomatik başlatma" izni ver. **Deneme bildirimi gönder** ile kontrol et.
