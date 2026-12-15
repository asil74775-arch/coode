package com.indirimbotu.app;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceError;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

/**
 * İndirim Botu sitesini (GitHub Pages) uygulama içinde açar. Site güncellendikçe
 * uygulama da güncel kalır. Ayarlar ve bağlantı anahtarı WebView'in kalıcı
 * depolamasında durur; "Satıcıya git" gibi dış linkler telefonun tarayıcısında açılır.
 */
public class MainActivity extends Activity {
    static final String SITE = "https://asil74775-arch.github.io/coode/indirim/";
    static final String SITE_HOST = "asil74775-arch.github.io";
    static final String SITE_YOL = "/coode/indirim";
    static final String CEVRIMDISI = "file:///android_asset/cevrimdisi.html";

    private WebView web;

    @Override
    protected void onCreate(Bundle kayit) {
        super.onCreate(kayit);
        web = new WebView(this);
        web.setBackgroundColor(getResources().getColor(R.color.zemin, getTheme()));
        setContentView(web);

        WebSettings ayar = web.getSettings();
        ayar.setJavaScriptEnabled(true);
        ayar.setDomStorageEnabled(true);
        ayar.setUserAgentString(ayar.getUserAgentString() + " IndirimBotuMobil/" + BuildConfig.VERSION_NAME);
        CookieManager.getInstance().setAcceptCookie(true);

        // confirm()/alert() pencereleri (ör. sohbet silme onayı) görünsün
        web.setWebChromeClient(new WebChromeClient());
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest istek) {
                Uri adres = istek.getUrl();
                if (siteIcinde(adres)) return false;
                disaridaAc(adres);
                return true;
            }

            @Override
            public void onReceivedError(WebView v, WebResourceRequest istek, WebResourceError hata) {
                if (istek.isForMainFrame()) v.loadUrl(CEVRIMDISI);
            }
        });

        if (kayit != null && web.restoreState(kayit) != null) return;
        web.loadUrl(SITE);
    }

    static boolean siteIcinde(Uri adres) {
        String sema = adres.getScheme();
        if ("file".equals(sema)) return true;
        String yol = adres.getPath() == null ? "" : adres.getPath();
        return "https".equals(sema) && SITE_HOST.equals(adres.getHost()) && yol.startsWith(SITE_YOL);
    }

    private void disaridaAc(Uri adres) {
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, adres));
        } catch (ActivityNotFoundException e) {
            // Açabilecek uygulama yoksa sessizce geç
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle kayit) {
        super.onSaveInstanceState(kayit);
        web.saveState(kayit);
    }

    @Override
    protected void onPause() {
        super.onPause();
        CookieManager.getInstance().flush();
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }
}
