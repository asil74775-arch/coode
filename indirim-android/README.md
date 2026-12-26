# İndirim Botu - Android uygulaması

İndirim Botu sitesini uygulama içinde açan Android uygulaması (`IndirimBotu.apk`, Android 7.0 ve üstü).

## Kurulum

1. Telefonda sitede **Ayarlar → Uygulamalar → Android (APK)**'ya dokunun. Ya da şu adresi açın: https://github.com/asil74775-arch/coode/releases/download/indirim-android/IndirimBotu.apk
2. İnen dosyayı açın. Telefon "bilinmeyen uygulamalar" iznini sorarsa tarayıcıya **Bu kaynaktan izin ver** deyin ve geri dönüp **Yükle**'ye dokunun.
3. Play Protect uyarı verirse **Yine de yükle** seçin. Uygulama Play Store'dan gelmediği için bu uyarı normaldir.

## Notlar

- Ayarlar ve GitHub anahtarı telefonda, uygulamanın kendi deposunda saklanır.
- "Satıcıya git" gibi dış linkler telefonun tarayıcısında açılır. Geri tuşu uygulama içinde geri gider.
- İnternet yoksa "Tekrar dene" ekranı gösterilir.
- Açık/koyu tema telefonun ayarını izler. Sitedeki Ayarlar'dan da seçilebilir.

## İmza anahtarı (güncellemeler için)

Yeni sürümün eskisinin üstüne kurulabilmesi için her APK aynı anahtarla imzalanmalıdır. Anahtar depoda **durmaz**; iki GitHub Actions sırrında saklanır:

| Sır | İçerik |
| --- | --- |
| `ANDROID_IMZA` | PKCS12 anahtar dosyasının base64 hâli (takma ad `indirimbotu`) |
| `ANDROID_IMZA_SIFRE` | Anahtar dosyasının şifresi |

Sırlar yoksa APK her derlemede geçici bir anahtarla imzalanır. Bu durumda güncellemeden önce eski uygulamayı kaldırmak gerekir.

## Derleme

`indirim-android/` klasöründe bir değişiklik main dalına girdiğinde `.github/workflows/android.yml` APK'yı derler ve `indirim-android` sürümüne yükler. Yerelde derlemek için Android SDK kurulu olmalı: `./gradlew assembleRelease`.
