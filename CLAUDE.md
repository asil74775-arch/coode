# Göktürk (eski adı Coode) — çalışma notları

## Yayın kuralı (kullanıcı isteği, 2026-12-05)
Kullanıcı her güncelleme istediğinde değişiklik GitHub'da yayınlanır:
1. Sürümü artır: `VERSION`, `desktop/config.py` (APP_VERSION), `desktop/installer.iss` (AppVersion),
   `android/app/build.gradle` (versionCode/versionName), `MainActivity.java` (BuildConfigHolder.VERSION),
   `android/app/src/main/assets/index.html` (VERSION ve görünen sürüm yazıları).
2. `Coode_Kaynak.zip`'i yeniden üret (desktop/ + android/ + VERSION + GUNCELLEME.md, `desktop/egitim/` hariç) ve push et.
   "Coode Derle" iş akışı EXE ve APK'yı derleyip `v<sürüm>` Release'i yayınlar.
3. Yenilikleri pakete `NOTLAR.md` olarak koy; iş akışı Release açıklamasını buradan alır, eski sürümler açılışta bu metni görür.

- Sürüm numarası güncellemenin büyüklüğüne göre atlar (kullanıcı isteği, 2026-12-13):
  - Küçük düzeltme / hata giderme: son hane (4.0.7 -> 4.0.8)
  - Yeni özellik ya da belirgin arayüz değişikliği: orta hane, son hane sıfırlanır (4.0.8 -> 4.1.0)
  - Çok büyük değişiklik (yeniden tasarım, ad değişikliği, yeni platform): ilk hane (4.x -> 5.0.0)
  - Android versionCode = ana*10000 + orta*100 + son (4.1.0 -> 40100); 407'den büyük olduğu için güncelleme bozulmaz.
- APK imzası değişmez: `android/app/coode.keystore`, alias `coode`.
- Arayüzde emoji yok; alt yazı: "Göktürk bir yapay zekadır. Hatalı olabilir."
- Uygulamanın adı 4.0.0'dan beri Göktürk. Değişmeyenler: paket com.coode.app, CoodeAndroid köprüsü, kurulum klasörü
  Programs\Coode, installer AppId, Coode_Kaynak.zip.
  Release dosyaları 4.0.8'den beri Gokturk_Setup.exe / Gokturk.apk; eski linkler için Coode_Setup.exe / Coode.apk kopyaları da yüklenir.
- Yerel model Göktürk 9B (Bilge-9B-base tabanlı): "Bilge ile geliştirilmiştir" + bilge.gov.tr/license gösterilir,
  TÜBİTAK onayı ima edilmez. Eğitim defteri: desktop/egitim/defter_olustur.py -> gokturk_bilge_9b_colab.ipynb.
