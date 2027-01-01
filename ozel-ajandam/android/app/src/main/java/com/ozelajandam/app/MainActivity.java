package com.ozelajandam.app;

import android.Manifest;
import android.app.Activity;
import android.app.AlarmManager;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.speech.RecognizerIntent;
import android.view.View;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

import androidx.webkit.WebViewAssetLoader;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;

/** Özel Ajandam: arayüz (docs/ozel-ajandam) WebView içinde çalışır; bildirimler Alarms ile kurulur. */
public class MainActivity extends Activity {

    private static final String HOST = "appassets.androidplatform.net";
    private static final int REQ_FILE = 7;
    private static final int REQ_NOTIF = 8;
    private static final int REQ_MIC = 9;
    private static final int REQ_SPEECH = 10;

    private WebView web;
    private boolean loaded;
    private ValueCallback<Uri[]> fileCb;
    private volatile String pendingOpen;
    private PermissionRequest pendingMic; // mikrofon izni beklenirken WebView'in ses kaydı isteği

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        Alarms.channels(this);
        // Alarmlar: arayüz açılınca tam listeyi sync() ile gönderir (zorla durdurmadan sonra da kurulur)

        web = new WebView(this);
        web.setBackgroundColor(isDark() ? 0xFF160F18 : 0xFFF9F5F9);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true); // planlar localStorage'da
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(false);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                return loader.shouldInterceptRequest(req.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                Uri u = req.getUrl();
                if (HOST.equals(u.getHost())) return false;
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u)); // dış bağlantılar tarayıcıda
                } catch (Exception ignored) { }
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                loaded = true;
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams p) {
                if (fileCb != null) fileCb.onReceiveValue(null);
                fileCb = cb;
                Intent i = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try {
                    startActivityForResult(Intent.createChooser(i, "Yedek dosyasını seç"), REQ_FILE);
                } catch (Exception e) {
                    fileCb = null;
                    return false;
                }
                return true;
            }

            /** Sesli not: WebView mikrofon isteyince uygulamanın RECORD_AUDIO iznine bağla. */
            @Override
            public void onPermissionRequest(PermissionRequest req) {
                boolean ours = HOST.equals(req.getOrigin().getHost());
                if (!ours || !Arrays.asList(req.getResources()).contains(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) {
                    req.deny();
                    return;
                }
                if (hasMic()) {
                    req.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                } else if (canAskMic()) {
                    if (pendingMic != null) pendingMic.deny();
                    pendingMic = req;
                    askMic();
                } else {
                    req.deny();
                }
            }
        });
        web.addJavascriptInterface(new Bridge(), "AjandamAndroid");

        readOpenIntent(getIntent());
        web.loadUrl("https://" + HOST + "/assets/index.html");

        // İlk açılışta bildirim izni (Android 13+)
        if (Build.VERSION.SDK_INT >= 33 && !Alarms.prefs(this).getBoolean("notif_asked", false)
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            Alarms.prefs(this).edit().putBoolean("notif_asked", true).apply();
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
        }
    }

    private boolean isDark() {
        return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
    }

    private boolean hasMic() {
        return checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
    }

    /** İlk kez ya da "bir daha sorma" denmeden reddedildiyse tekrar sorulabilir. */
    private boolean canAskMic() {
        return !Alarms.prefs(this).getBoolean("mic_asked", false)
                || shouldShowRequestPermissionRationale(Manifest.permission.RECORD_AUDIO);
    }

    private void askMic() {
        Alarms.prefs(this).edit().putBoolean("mic_asked", true).apply();
        requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, REQ_MIC);
    }

    private void js(String code) {
        if (loaded) web.evaluateJavascript(code, null);
    }

    /** Bildirime dokunulduysa ilgili planı aç. */
    private void readOpenIntent(Intent i) {
        if (i == null || !i.hasExtra("date")) return;
        try {
            pendingOpen = new JSONObject().put("task", i.getStringExtra("task")).put("date", i.getStringExtra("date")).toString();
        } catch (JSONException ignored) { }
        i.removeExtra("task");
        i.removeExtra("date");
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        readOpenIntent(intent);
        String p = pendingOpen;
        if (loaded && p != null) {
            pendingOpen = null;
            js("(function(o){window.ajandamOpen&&window.ajandamOpen(o.task,o.date)})(" + p + ")");
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        web.onResume();
        js("window.ajandamResume&&window.ajandamResume()");
    }

    @Override
    protected void onPause() {
        web.onPause();
        super.onPause();
    }

    @Override
    public void onWindowFocusChanged(boolean hasFocus) {
        super.onWindowFocusChanged(hasFocus);
        // Bildirim panelinden "Tamamlandı"ya basılıp geri dönüldüyse ekranı tazele
        if (hasFocus) js("window.ajandamResume&&window.ajandamResume()");
    }

    @Override
    public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        js("window.ajandamTheme&&window.ajandamTheme()");
    }

    @Override
    public void onRequestPermissionsResult(int req, String[] perms, int[] res) {
        super.onRequestPermissionsResult(req, perms, res);
        if (req == REQ_MIC && pendingMic != null) {
            if (hasMic()) pendingMic.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});
            else pendingMic.deny();
            pendingMic = null;
        }
        js("window.ajandamResume&&window.ajandamResume()");
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (req == REQ_FILE && fileCb != null) {
            Uri u = (res == RESULT_OK && data != null) ? data.getData() : null;
            fileCb.onReceiveValue(u == null ? null : new Uri[]{u});
            fileCb = null;
        }
        if (req == REQ_SPEECH) {
            ArrayList<String> r = (res == RESULT_OK && data != null)
                    ? data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS) : null;
            String text = (r != null && !r.isEmpty()) ? r.get(0) : null;
            String err = res == RESULT_CANCELED ? "cancel" : text == null ? "nomatch" : "";
            js("window.ajandamSpeech&&window.ajandamSpeech(" + (text == null ? "null" : JSONObject.quote(text))
                    + "," + JSONObject.quote(err) + ")");
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        // Önce açık form/pencere kapansın, sonra Gün sekmesine dönülsün, en son uygulamadan çıkılsın
        if (!loaded) {
            super.onBackPressed();
            return;
        }
        web.evaluateJavascript("window.ajandamBack?window.ajandamBack():false", v -> {
            if (!"true".equals(v)) MainActivity.super.onBackPressed();
        });
    }

    private void openSettings(Intent i) {
        try {
            startActivity(i);
        } catch (Exception e) {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
        }
    }

    /** JavaScript'ten çağrılan yerel özellikler (window.AjandamAndroid). */
    private class Bridge {
        @JavascriptInterface
        public void sync(String json) {
            Alarms.sync(MainActivity.this, json);
        }

        @JavascriptInterface
        public String status() {
            boolean notif = getSystemService(android.app.NotificationManager.class).areNotificationsEnabled();
            if (Build.VERSION.SDK_INT >= 33) {
                notif = notif && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
            }
            boolean battery = getSystemService(PowerManager.class).isIgnoringBatteryOptimizations(getPackageName());
            try {
                return new JSONObject().put("notif", notif).put("exact", Alarms.canExact(MainActivity.this))
                        .put("battery", battery).toString();
            } catch (JSONException e) {
                return "{}";
            }
        }

        @JavascriptInterface
        public void requestNotif() {
            runOnUiThread(() -> {
                boolean granted = Build.VERSION.SDK_INT < 33
                        || checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) == PackageManager.PERMISSION_GRANTED;
                boolean asked = Alarms.prefs(MainActivity.this).getBoolean("notif_asked", false);
                if (!granted && (!asked || shouldShowRequestPermissionRationale(Manifest.permission.POST_NOTIFICATIONS))) {
                    Alarms.prefs(MainActivity.this).edit().putBoolean("notif_asked", true).apply();
                    requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF);
                } else {
                    // Kalıcı olarak reddedilmiş ya da kanal kapatılmış: bildirim ayarlarını aç
                    openSettings(new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS)
                            .putExtra(Settings.EXTRA_APP_PACKAGE, getPackageName()));
                }
            });
        }

        @JavascriptInterface
        public void openExactSettings() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 31) {
                    openSettings(new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM, Uri.parse("package:" + getPackageName())));
                }
            });
        }

        @JavascriptInterface
        @SuppressWarnings("BatteryLife")
        public void openBattery() {
            runOnUiThread(() -> openSettings(new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS,
                    Uri.parse("package:" + getPackageName()))));
        }

        @JavascriptInterface
        public void test() {
            try {
                JSONObject a = new JSONObject().put("id", "deneme").put("at", System.currentTimeMillis() + 5000)
                        .put("title", "🔔 Özel Ajandam").put("body", "Hatırlatmalar çalışıyor! Bildirimler böyle görünecek.")
                        .put("task", "").put("date", "").put("kind", "test");
                Alarms.schedule(MainActivity.this, getSystemService(AlarmManager.class), a);
            } catch (JSONException ignored) { }
        }

        @JavascriptInterface
        public String takeDone() {
            return Alarms.takeDone(MainActivity.this);
        }

        @JavascriptInterface
        public String pendingOpen() {
            String p = pendingOpen;
            pendingOpen = null;
            return p == null ? "" : p;
        }

        /** Yedeği İndirilenler'e kaydet (Android 10+), eskilerde paylaşım menüsünü aç. */
        @JavascriptInterface
        public String saveFile(String name, String text) {
            if (Build.VERSION.SDK_INT >= 29) {
                try {
                    ContentValues cv = new ContentValues();
                    cv.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                    cv.put(MediaStore.MediaColumns.MIME_TYPE, "application/json");
                    cv.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                    Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                    if (uri != null) {
                        try (OutputStream os = getContentResolver().openOutputStream(uri)) {
                            if (os != null) {
                                os.write(text.getBytes(StandardCharsets.UTF_8));
                                return "downloads";
                            }
                        }
                    }
                } catch (Exception ignored) { }
            }
            runOnUiThread(() -> {
                Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain")
                        .putExtra(Intent.EXTRA_SUBJECT, name).putExtra(Intent.EXTRA_TEXT, text);
                try {
                    startActivity(Intent.createChooser(send, "Yedeği kaydet / gönder"));
                } catch (Exception ignored) { }
            });
            return "shared";
        }

        @JavascriptInterface
        public boolean isDark() {
            return MainActivity.this.isDark();
        }

        /** Durum ve gezinme çubuğu rengini temaya uydur. */
        @JavascriptInterface
        public void setBars(String color, boolean dark) {
            runOnUiThread(() -> {
                int c;
                try {
                    c = Color.parseColor(color);
                } catch (Exception e) {
                    return;
                }
                getWindow().setStatusBarColor(c);
                getWindow().setNavigationBarColor(c);
                web.setBackgroundColor(c);
                View d = getWindow().getDecorView();
                int f = d.getSystemUiVisibility();
                int light = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
                d.setSystemUiVisibility(dark ? (f & ~light) : (f | light));
            });
        }

        @JavascriptInterface
        public boolean hasMic() {
            return MainActivity.this.hasMic();
        }

        /** Mikrofon kalıcı olarak reddedildiyse uygulama ayarlarını aç (değilse bir sonraki kayıtta yeniden sorulur). */
        @JavascriptInterface
        public void requestMic() {
            runOnUiThread(() -> {
                if (!MainActivity.this.hasMic() && !canAskMic()) openSettings(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.parse("package:" + getPackageName())));
            });
        }

        /** Konuşmayı yazıya çevir: telefonun ses tanıma ekranı (Türkçe). Sonuç ajandamSpeech(text, err) ile gelir. */
        @JavascriptInterface
        public boolean listen(String prompt) {
            Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE, "tr-TR")
                    .putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "tr-TR")
                    .putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
                    .putExtra(RecognizerIntent.EXTRA_PROMPT, prompt == null ? "" : prompt);
            if (i.resolveActivity(getPackageManager()) == null) return false;
            runOnUiThread(() -> {
                try {
                    startActivityForResult(i, REQ_SPEECH);
                } catch (Exception e) {
                    js("window.ajandamSpeech&&window.ajandamSpeech(null,'error')");
                }
            });
            return true;
        }

        @JavascriptInterface
        public String version() {
            try {
                return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
            } catch (PackageManager.NameNotFoundException e) {
                return "";
            }
        }
    }
}
