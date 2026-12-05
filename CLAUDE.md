# Coode — çalışma notları

## Yayın kuralı (kullanıcı isteği, 2026-12-05)
Kullanıcı her güncelleme istediğinde değişiklik GitHub'da yayınlanır:
1. Sürümü artır: `VERSION`, `desktop/config.py` (APP_VERSION), `desktop/installer.iss` (AppVersion),
   `android/app/build.gradle` (versionCode/versionName), `MainActivity.java` (BuildConfigHolder.VERSION),
   `android/app/src/main/assets/index.html` (VERSION ve görünen sürüm yazıları).
2. `Coode_Kaynak.zip`'i yeniden üret (desktop/ + android/ + VERSION + GUNCELLEME.md, `desktop/egitim/` hariç) ve push et.
   "Coode Derle" iş akışı EXE ve APK'yı derleyip `v<sürüm>` Release'i yayınlar.
3. Bu oturum türü Release açıklamasını düzenleyemiyor ve build.yml değişikliği izin istiyor; yenilik notlarını kullanıcıya ayrıca ver.

- APK imzası değişmez: `android/app/coode.keystore`, alias `coode`.
- Arayüzde emoji yok; alt yazı: "Coode bir yapay zekadır. Hatalı olabilir."
