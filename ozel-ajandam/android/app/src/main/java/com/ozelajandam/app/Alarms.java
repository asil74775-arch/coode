package com.ozelajandam.app;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.drawable.Icon;
import android.media.AudioAttributes;
import android.media.RingtoneManager;
import android.net.Uri;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.util.HashSet;
import java.util.Set;

/**
 * Hatırlatmaların Android tarafı. Arayüz (core.js buildAlarms) kurulacak alarmların tam listesini
 * gönderir; burada AlarmManager'a kurulur ve telefon yeniden başlarsa diye cihazda saklanır.
 * Her alarm: {id, at (ms), title, body, task, date, kind: "rem" | "summary" | "test"}
 */
final class Alarms {

    static final String CH_REM = "hatirlatma";
    static final String CH_SUM = "ozet";
    static final String ACTION_FIRE = "com.ozelajandam.app.FIRE";
    static final String ACTION_SNOOZE = "com.ozelajandam.app.SNOOZE";
    static final String ACTION_DONE = "com.ozelajandam.app.DONE";
    static final long SNOOZE_MS = 10 * 60 * 1000L;
    private static final String PREFS = "ajandam";
    private static final String K_ALARMS = "alarms";
    private static final String K_DONE = "done";

    private Alarms() { }

    static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static void channels(Context c) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        NotificationChannel rem = new NotificationChannel(CH_REM, "Hatırlatmalar", NotificationManager.IMPORTANCE_HIGH);
        rem.setDescription("Planlarının zamanı geldiğinde");
        rem.enableVibration(true);
        rem.setVibrationPattern(new long[]{0, 250, 150, 250});
        rem.enableLights(true);
        rem.setLightColor(0xFF8E2A8B);
        rem.setSound(RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION),
                new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_NOTIFICATION_EVENT)
                        .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION).build());
        NotificationChannel sum = new NotificationChannel(CH_SUM, "Günlük özet", NotificationManager.IMPORTANCE_DEFAULT);
        sum.setDescription("Her sabah o günün planları");
        nm.createNotificationChannel(rem);
        nm.createNotificationChannel(sum);
    }

    static boolean canExact(Context c) {
        if (Build.VERSION.SDK_INT < 31) return true;
        return c.getSystemService(AlarmManager.class).canScheduleExactAlarms();
    }

    // ── Liste eşitleme ──────────────────────────────────────

    /** Arayüzden gelen tam listeyi kurar; listede artık olmayan eski alarmları iptal eder. */
    static synchronized void sync(Context c, String json) {
        JSONArray next;
        try {
            next = new JSONArray(json);
        } catch (JSONException e) {
            return;
        }
        AlarmManager am = c.getSystemService(AlarmManager.class);
        Set<String> keep = new HashSet<>();
        for (int i = 0; i < next.length(); i++) {
            JSONObject a = next.optJSONObject(i);
            if (a != null) keep.add(a.optString("id"));
        }
        JSONArray old = stored(c);
        for (int i = 0; i < old.length(); i++) {
            JSONObject a = old.optJSONObject(i);
            if (a != null && !keep.contains(a.optString("id"))) cancel(c, am, a.optString("id"));
        }
        long now = System.currentTimeMillis();
        for (int i = 0; i < next.length(); i++) {
            JSONObject a = next.optJSONObject(i);
            if (a != null && a.optLong("at") > now) schedule(c, am, a);
        }
        prefs(c).edit().putString(K_ALARMS, next.toString()).apply();
    }

    /** Yeniden başlatma / güncelleme sonrası: saklanan gelecekteki alarmları yeniden kur. */
    static synchronized void restore(Context c) {
        AlarmManager am = c.getSystemService(AlarmManager.class);
        JSONArray list = stored(c);
        long now = System.currentTimeMillis();
        for (int i = 0; i < list.length(); i++) {
            JSONObject a = list.optJSONObject(i);
            if (a != null && a.optLong("at") > now) schedule(c, am, a);
        }
    }

    private static JSONArray stored(Context c) {
        try {
            return new JSONArray(prefs(c).getString(K_ALARMS, "[]"));
        } catch (JSONException e) {
            return new JSONArray();
        }
    }

    // ── Tek alarm ───────────────────────────────────────────

    static void schedule(Context c, AlarmManager am, JSONObject a) {
        long at = a.optLong("at");
        PendingIntent pi = firePI(c, a, PendingIntent.FLAG_UPDATE_CURRENT);
        try {
            if (canExact(c)) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
            else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        } catch (SecurityException e) {
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
        }
    }

    static void cancel(Context c, AlarmManager am, String id) {
        Intent i = new Intent(c, AlarmReceiver.class).setAction(ACTION_FIRE).setData(uri("alarm", id));
        PendingIntent pi = PendingIntent.getBroadcast(c, id.hashCode(), i,
                PendingIntent.FLAG_NO_CREATE | PendingIntent.FLAG_IMMUTABLE);
        if (pi != null) {
            am.cancel(pi);
            pi.cancel();
        }
    }

    private static PendingIntent firePI(Context c, JSONObject a, int flags) {
        String id = a.optString("id");
        Intent i = new Intent(c, AlarmReceiver.class).setAction(ACTION_FIRE).setData(uri("alarm", id))
                .putExtra("alarm", a.toString());
        return PendingIntent.getBroadcast(c, id.hashCode(), i, flags | PendingIntent.FLAG_IMMUTABLE);
    }

    static Uri uri(String kind, String id) {
        return Uri.parse("ajandam://" + kind + "/" + Uri.encode(id));
    }

    /** Aynı planın aynı günü için tek bildirim: "15 dk sonra" yerini "Şimdi başlıyor"a bırakır. */
    static int notifId(JSONObject a) {
        String task = a.optString("task");
        return (task.isEmpty() ? a.optString("id") : task + "|" + a.optString("date")).hashCode();
    }

    // ── Bildirim ────────────────────────────────────────────

    static void show(Context c, JSONObject a) {
        NotificationManager nm = c.getSystemService(NotificationManager.class);
        if (!nm.areNotificationsEnabled()) return;
        channels(c);
        String kind = a.optString("kind", "rem");
        String body = a.optString("body");
        int nid = notifId(a);

        Intent open = new Intent(c, MainActivity.class)
                .setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP)
                .setData(uri("open", a.optString("id")))
                .putExtra("task", a.optString("task"))
                .putExtra("date", a.optString("date"));
        PendingIntent content = PendingIntent.getActivity(c, nid, open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder b = new Notification.Builder(c, "summary".equals(kind) ? CH_SUM : CH_REM)
                .setSmallIcon(R.drawable.ic_notif)
                .setColor(0xFF8E2A8B)
                .setContentTitle(a.optString("title"))
                .setContentText(body.split("\n", 2)[0])
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setContentIntent(content)
                .setAutoCancel(true)
                .setShowWhen(true)
                .setWhen(System.currentTimeMillis())
                .setCategory("summary".equals(kind) ? Notification.CATEGORY_EVENT : Notification.CATEGORY_REMINDER);

        if ("rem".equals(kind) && !a.optString("task").isEmpty()) {
            Icon ic = Icon.createWithResource(c, R.drawable.ic_notif);
            b.addAction(new Notification.Action.Builder(ic, "10 dk ertele", actionPI(c, ACTION_SNOOZE, a, nid)).build());
            b.addAction(new Notification.Action.Builder(ic, "Tamamlandı", actionPI(c, ACTION_DONE, a, nid)).build());
        }
        nm.notify(nid, b.build());
    }

    private static PendingIntent actionPI(Context c, String action, JSONObject a, int nid) {
        Intent i = new Intent(c, AlarmReceiver.class).setAction(action)
                .setData(uri(action.equals(ACTION_DONE) ? "done" : "snooze", a.optString("id")))
                .putExtra("alarm", a.toString());
        return PendingIntent.getBroadcast(c, nid, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    /** Ertele: aynı bildirimi 10 dakika sonra yeniden kur (listeye yazılmaz). */
    static void snooze(Context c, JSONObject a) {
        try {
            String id = a.optString("id");
            JSONObject s = new JSONObject(a.toString());
            s.put("id", id.startsWith("ertele|") ? id : "ertele|" + id);
            s.put("at", System.currentTimeMillis() + SNOOZE_MS);
            String body = a.optString("body");
            if (!body.startsWith("⏰")) s.put("body", "⏰ Ertelendi · " + body);
            c.getSystemService(NotificationManager.class).cancel(notifId(a));
            schedule(c, c.getSystemService(AlarmManager.class), s);
        } catch (JSONException ignored) { }
    }

    /** Tamamlandı: bildirimi kapat, aynı günün kalan hatırlatmalarını iptal et, arayüze haber bırak. */
    static synchronized void done(Context c, JSONObject a) {
        String task = a.optString("task");
        String date = a.optString("date");
        c.getSystemService(NotificationManager.class).cancel(notifId(a));
        AlarmManager am = c.getSystemService(AlarmManager.class);
        JSONArray list = stored(c);
        JSONArray rest = new JSONArray();
        for (int i = 0; i < list.length(); i++) {
            JSONObject x = list.optJSONObject(i);
            if (x == null) continue;
            if (task.equals(x.optString("task")) && date.equals(x.optString("date"))) {
                cancel(c, am, x.optString("id"));
                cancel(c, am, "ertele|" + x.optString("id"));
            } else {
                rest.put(x);
            }
        }
        cancel(c, am, a.optString("id").startsWith("ertele|") ? a.optString("id") : "ertele|" + a.optString("id"));
        JSONArray q;
        try {
            q = new JSONArray(prefs(c).getString(K_DONE, "[]"));
            q.put(new JSONObject().put("task", task).put("date", date));
        } catch (JSONException e) {
            q = new JSONArray();
        }
        prefs(c).edit().putString(K_ALARMS, rest.toString()).putString(K_DONE, q.toString()).apply();
    }

    /** Arayüz açılınca bildirimden tamamlananları alır. */
    static synchronized String takeDone(Context c) {
        String q = prefs(c).getString(K_DONE, "[]");
        prefs(c).edit().remove(K_DONE).apply();
        return q;
    }
}
