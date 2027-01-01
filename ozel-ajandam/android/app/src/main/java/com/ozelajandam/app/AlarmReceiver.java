package com.ozelajandam.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

import org.json.JSONException;
import org.json.JSONObject;

/** Zamanı gelen alarm ve bildirimdeki "10 dk ertele" / "Tamamlandı" düğmeleri. */
public class AlarmReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        String raw = intent.getStringExtra("alarm");
        if (raw == null || intent.getAction() == null) return;
        JSONObject a;
        try {
            a = new JSONObject(raw);
        } catch (JSONException e) {
            return;
        }
        switch (intent.getAction()) {
            case Alarms.ACTION_FIRE:
                Alarms.show(c, a);
                break;
            case Alarms.ACTION_SNOOZE:
                Alarms.snooze(c, a);
                break;
            case Alarms.ACTION_DONE:
                Alarms.done(c, a);
                break;
            default:
                break;
        }
    }
}
