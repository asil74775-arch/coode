package com.berber.randevu

import android.Manifest
import android.app.AlarmManager
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.app.NotificationManagerCompat
import androidx.core.content.ContextCompat
import java.time.LocalDateTime
import java.time.ZoneId

/** Randevudan önce bildirim için alarm kurar. */
object Reminders {
    private const val CHANNEL = "randevu"
    private const val PREFS = "reminders"

    fun resync(context: Context) {
        val ctx = context.applicationContext
        val am = ctx.getSystemService(AlarmManager::class.java)
        val prefs = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

        prefs.getStringSet("ids", emptySet())!!.forEach { id ->
            am.cancel(pending(ctx, id, null, null))
        }

        val before = Repo.settings.reminderMinutes
        val scheduled = mutableSetOf<String>()
        if (before > 0) {
            val now = LocalDateTime.now()
            Repo.appointments
                .map { it to it.start.minusMinutes(before.toLong()) }
                .filter { it.second.isAfter(now) }
                .sortedBy { it.second }
                .take(200)
                .forEach { (a, fire) ->
                    val title = "💈 ${a.start.format(Fmt.time)} · ${a.clientName}"
                    val parts = mutableListOf(
                        if (before % 60 == 0) "${before / 60} saat sonra randevu" else "$before dk sonra randevu")
                    if (a.services.isNotEmpty()) parts += a.services.joinToString(", ")
                    if (a.price > 0) parts += Fmt.money(a.price)
                    if (a.note.isNotBlank()) parts += a.note
                    val pi = pending(ctx, a.id, title, parts.joinToString(" · "))
                    val at = fire.atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
                    val exact = Build.VERSION.SDK_INT < 31 || am.canScheduleExactAlarms()
                    if (exact) am.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi)
                    else am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi)
                    scheduled += a.id
                }
        }
        prefs.edit().putStringSet("ids", scheduled).apply()
    }

    private fun pending(ctx: Context, id: String, title: String?, body: String?): PendingIntent {
        val intent = Intent(ctx, ReminderReceiver::class.java).apply {
            action = "com.berber.randevu.REMINDER.$id"
            putExtra("id", id)
            if (title != null) putExtra("title", title)
            if (body != null) putExtra("body", body)
        }
        return PendingIntent.getBroadcast(ctx, id.hashCode(), intent,
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
    }

    fun ensureChannel(ctx: Context) {
        val nm = ctx.getSystemService(NotificationManager::class.java)
        if (nm.getNotificationChannel(CHANNEL) == null) {
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL, "Randevu hatırlatmaları", NotificationManager.IMPORTANCE_HIGH))
        }
    }

    fun show(ctx: Context, id: String, title: String, body: String) {
        if (Build.VERSION.SDK_INT >= 33 &&
            ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) return
        ensureChannel(ctx)
        val open = PendingIntent.getActivity(ctx, 0,
            Intent(ctx, MainActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_IMMUTABLE)
        val n = NotificationCompat.Builder(ctx, CHANNEL)
            .setSmallIcon(android.R.drawable.ic_popup_reminder)
            .setContentTitle(title)
            .setContentText(body)
            .setStyle(NotificationCompat.BigTextStyle().bigText(body))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setCategory(NotificationCompat.CATEGORY_REMINDER)
            .setContentIntent(open)
            .setAutoCancel(true)
            .build()
        NotificationManagerCompat.from(ctx).notify(id.hashCode(), n)
    }
}

class ReminderReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        Reminders.show(
            context,
            intent.getStringExtra("id") ?: return,
            intent.getStringExtra("title") ?: "Randevu",
            intent.getStringExtra("body") ?: "",
        )
    }
}

/** Telefon yeniden başlayınca alarmlar silinir; burada yeniden kurulur. */
class BootReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        Repo.init(context)
        Reminders.resync(context)
    }
}
