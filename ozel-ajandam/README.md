# Özel Ajandam — Özel Ders Planlayıcı

Özel ders veren öğretmenler için: dersleri planla, **öğrenci ücretlerini ve ödemeleri takip et**, öğrencilerle ilgili
**sesli not** al ya da **konuşarak yazıya dök**; zamanı gelince bildirim al. Randevu, toplantı, gezi gibi diğer
planlar için de kullanılır.

- **Android uygulaması:** [OzelAjandam.apk](https://github.com/asil74775-arch/coode/releases/download/ozel-ajandam/OzelAjandam.apk) — telefonda indir, aç, Yükle.
- **Web sürümü:** https://asil74775-arch.github.io/coode/ozel-ajandam/ (tarayıcıda hatırlatmalar yalnızca sayfa açıkken gelir)

`ajandam/` klasöründeki Ajandam’dan **ayrı** bir uygulamadır: telefonda yan yana kurulur, verileri karışmaz.
Eski planları taşımak için: Ajandam → Ayarlar → yedekle, Özel Ajandam → Ayarlar → yedekten geri yükle.

## Özel ders özellikleri
- **Öğrenciler sekmesi:** ad, ders/branş, sınıf, ders ücreti, öğrenci ve veli telefonu; arama, pasife alma
- Plan formunda **Ders** seçilince öğrenci ve ücret seçilir; bitiş saati ders süresine göre dolar (Ayarlar)
- Hızlı eklemede öğrenci adı yeterli: `yarın 16:00 Ayşe`, `her salı 17:00 Ali Can`
- Dersi **“yapıldı”** işaretleyince ücret (o günkü tutarla) öğrencinin bakiyesine eklenir, geri alınca düşer.
  Plan dışı dersler için **Ders işle**
- **Ödeme al** (nakit, havale, kart), **ek ücret/borç** (kitap vb.); bakiye: borç / peşin / ödendi
- **Ücret takibi:** aylık yapılan ders, hak edilen, tahsil edilen, toplam alacak; son 6 ay grafiği;
  ödemesi bekleyenler ve ayın hareketleri
- Her ayın seçilen gününde **ödeme hatırlatması** bildirimi (borcu olan öğrenciler ve tutarları)
- Öğrenci panelinde ara / **WhatsApp** (borç hatırlatma mesajı hazır gelir)
- **Sesli notlar:** öğrenciye ya da plana ses kaydı ekle, dinle, sil (kayıtlar cihazda, yedeğe dahil)
- **🎤 Sesle yaz:** öğrenci notu, işlenen konu/ödev ve plan notu konuşarak yazılır (Türkçe).
  Android'de telefonun ses tanıma ekranı, tarayıcıda Chrome'un ses tanıması kullanılır (internet gerekir)

## Genel özellikler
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
| `docs/ozel-ajandam/` | Arayüz (HTML/CSS/JS). GitHub Pages'te yayınlanır **ve** APK'nın içine konur — tek kaynak. |
| `docs/ozel-ajandam/core.js` | Tarih/tekrar hesapları, hatırlatma listesi, Türkçe hızlı ekleme ayrıştırıcısı, bakiye/ücret hesapları |
| `docs/ozel-ajandam/ogrenci.js` | Öğrenciler, ders kayıtları, ödemeler, ücret takibi ekranları |
| `docs/ozel-ajandam/ses.js` | Sesli not kaydı (MediaRecorder + IndexedDB) ve sesle yazma |
| `ozel-ajandam/android/` | Android kabuğu: WebView + AlarmManager bildirimleri (Java) |
| `ozel-ajandam/test/` | Çekirdek testleri: `node --test ozel-ajandam/test/core.test.js` |
| `.github/workflows/ozel-ajandam.yml` | Test + APK derleme; `main`'de sürüm sayfasına yükleme |

## Nasıl güncellenir?
`docs/ozel-ajandam/` içindeki bir dosyayı değiştirip `main`'e gönder → GitHub Actions testleri çalıştırır,
APK'yı derler ve `ozel-ajandam` sürümündeki **OzelAjandam.apk**'yı yeniler. Yeni APK eskisinin üzerine kurulur
(aynı imza: `ozel-ajandam/android/app/ozel-ajandam.keystore`), planlar silinmez.

## Bildirimler gelmiyorsa
Uygulamada **Ayarlar → Bildirimler**: bildirim izni ve "Tam zamanında hatırlatma" açık olmalı.
Xiaomi, Huawei, Oppo, Samsung gibi telefonlarda **Pil kısıtlaması → Kaldır**'a dokun; gerekirse
telefon ayarlarından uygulamaya "Otomatik başlatma" izni ver. **Deneme bildirimi gönder** ile kontrol et.
