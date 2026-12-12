# İndirim Botu - Windows uygulaması

İndirim Botu sitesini kendi penceresinde açan Windows uygulaması. Kurulum sihirbazıyla (`IndirimBotu-Kurulum.exe`) gelir.

## İndirme

- Uygulama içinden: **Ayarlar → Bilgisayar uygulaması → Windows için kurulumu indir**
- Ya da doğrudan: https://github.com/asil74775-arch/coode/releases/download/indirim-masaustu/IndirimBotu-Kurulum.exe

Kurulum dosyasını çalıştırıp sihirbazı tamamlayın. Uygulama Başlat menüsüne eklenir, isterseniz masaüstüne kısayol da oluşturulur. Yönetici izni gerekmez; tüm kullanıcılar için kurmak isterseniz sihirbaz bunu da sorar. Kaldırmak için **Ayarlar → Uygulamalar → İndirim Botu → Kaldır**. Dosya imzalı olmadığı için Windows SmartScreen uyarı verebilir. Bu durumda **Ek bilgi → Yine de çalıştır** seçin.

## Notlar

- Windows 10/11'de hazır gelen Microsoft Edge WebView2 kullanılır. Yoksa kurulum sonunda indirme sayfası önerilir.
- Ayarlar ve GitHub anahtarı `%APPDATA%\IndirimBotu` klasöründe saklanır. Uygulama kaldırılsa bile silinmez.
- Ürün linkleri varsayılan tarayıcınızda açılır.
- İnternet yoksa "Tekrar dene" ekranı gösterilir.

## Derleme

`indirim-masaustu/` klasöründe bir değişiklik main dalına girdiğinde `.github/workflows/masaustu.yml` uygulamayı Windows'ta PyInstaller ile derler, Inno Setup (`kurulum.iss`) ile kurulum dosyası yapar ve `indirim-masaustu` sürümüne yükler. Actions sekmesinden elle de çalıştırılabilir.
