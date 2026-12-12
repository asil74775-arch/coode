# İndirim Botu - Windows uygulaması

İndirim Botu sitesini kendi penceresinde açan tek dosyalık bir Windows uygulaması (`IndirimBotu.exe`).

## İndirme

- Uygulama içinden: **Ayarlar → Bilgisayar uygulaması → Windows için indir**
- Ya da doğrudan: https://github.com/asil74775-arch/coode/releases/download/indirim-masaustu/IndirimBotu.exe

İndirip çift tıklamanız yeterli, kurulum gerekmez. Exe imzalı olmadığı için Windows SmartScreen uyarı verebilir. Bu durumda **Ek bilgi → Yine de çalıştır** seçin.

## Notlar

- Windows 10/11'de hazır gelen Microsoft Edge WebView2 kullanılır.
- Ayarlar ve GitHub anahtarı `%APPDATA%\IndirimBotu` klasöründe saklanır. Uygulama kapanınca silinmez.
- Ürün linkleri varsayılan tarayıcınızda açılır.
- İnternet yoksa "Tekrar dene" ekranı gösterilir.

## Derleme

`indirim-masaustu/` klasöründe bir değişiklik main dalına girdiğinde `.github/workflows/masaustu.yml` exe'yi Windows'ta PyInstaller ile derler ve `indirim-masaustu` sürümüne yükler. Actions sekmesinden elle de çalıştırılabilir.
