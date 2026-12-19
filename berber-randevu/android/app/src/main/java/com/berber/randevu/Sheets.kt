package com.berber.randevu

import android.Manifest
import android.app.Activity
import android.app.DatePickerDialog
import android.app.TimePickerDialog
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.provider.CallLog
import android.provider.ContactsContract
import android.text.format.DateUtils
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.CallMade
import androidx.compose.material.icons.automirrored.outlined.CallMissed
import androidx.compose.material.icons.automirrored.outlined.CallReceived
import androidx.compose.material.icons.automirrored.outlined.Chat
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.sp
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import java.time.LocalDateTime

data class RecentCall(val number: String, val name: String, val date: Long, val type: Int)

/** Arama geçmişinden son arayanlar (her numara bir kez). */
fun recentCalls(ctx: Context, limit: Int = 25): List<RecentCall> {
    if (ContextCompat.checkSelfPermission(ctx, Manifest.permission.READ_CALL_LOG) != PackageManager.PERMISSION_GRANTED)
        return emptyList()
    val out = mutableListOf<RecentCall>()
    val seen = HashSet<String>()
    try {
        ctx.contentResolver.query(
            CallLog.Calls.CONTENT_URI,
            arrayOf(CallLog.Calls.NUMBER, CallLog.Calls.CACHED_NAME, CallLog.Calls.DATE, CallLog.Calls.TYPE),
            null, null, "${CallLog.Calls.DATE} DESC",
        )?.use { c ->
            while (c.moveToNext() && out.size < limit) {
                val num = c.getString(0) ?: continue
                val k = Phone.key(num)
                if (k.length < 7 || !seen.add(k)) continue
                out += RecentCall(num, c.getString(1) ?: "", c.getLong(2), c.getInt(3))
            }
        }
    } catch (_: SecurityException) {
    }
    return out
}

/** Kloro alt sayfası: kalın cam, büyük yuvarlak üst köşeler. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun KSheet(title: String, onDismiss: () -> Unit, content: androidx.compose.foundation.lazy.LazyListScope.() -> Unit) {
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    ModalBottomSheet(
        onDismissRequest = onDismiss, sheetState = sheet,
        shape = RoundedCornerShape(topStart = K.rXl, topEnd = K.rXl),
        containerColor = Color(0xFFF5FBF7), scrimColor = Color(0xFF06110B).copy(alpha = .32f),
        dragHandle = { Box(Modifier.padding(top = 10.dp).size(40.dp, 5.dp).clip(CircleShape).background(K.muted.copy(alpha = .3f))) },
    ) {
        LazyColumn(Modifier.fillMaxWidth().imePadding(), contentPadding = PaddingValues(start = 18.dp, end = 18.dp, top = 8.dp, bottom = 28.dp)) {
            item {
                Text(title, style = MaterialTheme.typography.titleLarge, fontSize = 21.sp, color = K.text,
                    modifier = Modifier.padding(bottom = 4.dp))
            }
            content()
        }
    }
}

@Composable
private fun Divider() = Box(Modifier.padding(top = 14.dp).fillMaxWidth().height(1.dp).background(K.line))

@Composable
fun BookingSheet(time: LocalDateTime, onDismiss: () -> Unit) {
    val ctx = LocalContext.current
    var chosen by remember { mutableStateOf(setOf<String>()) }
    var name by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var hint by remember { mutableStateOf<String?>(null) }
    var search by remember { mutableStateOf("") }

    var hasCallLog by remember {
        mutableStateOf(ContextCompat.checkSelfPermission(ctx, Manifest.permission.READ_CALL_LOG) == PackageManager.PERMISSION_GRANTED)
    }
    var calls by remember { mutableStateOf(recentCalls(ctx)) }
    val askCallLog = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { ok ->
        hasCallLog = ok
        if (ok) calls = recentCalls(ctx)
    }

    fun services() = Repo.settings.services.filter { it.id in chosen }
    fun book(n: String, p: String) {
        Repo.book(time, n, p, services())
        onDismiss()
    }
    val pickContact = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { res ->
        val uri = res.data?.data
        if (res.resultCode == Activity.RESULT_OK && uri != null) {
            ctx.contentResolver.query(uri, arrayOf(
                ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                ContactsContract.CommonDataKinds.Phone.NUMBER), null, null, null)?.use { c ->
                if (c.moveToFirst()) book(c.getString(0) ?: "", c.getString(1) ?: "")
            }
        }
    }

    KSheet("${time.format(Fmt.time)} · ${time.format(Fmt.dayTitle).replaceFirstChar { it.titlecase(TR) }}", onDismiss) {
        if (Repo.settings.services.isNotEmpty()) item {
            SecTitle("İstek") { Badge(Fmt.money(services().sumOf { it.price })) }
            ServiceChips(Repo.settings.services, chosen) { chosen = it }
            Divider()
        }

        item {
            SecTitle("Son arayanlar")
            if (!hasCallLog) {
                GlassButton("Arama geçmişini göster", { askCallLog.launch(Manifest.permission.READ_CALL_LOG) },
                    icon = Icons.Outlined.Call, modifier = Modifier.fillMaxWidth())
            } else if (calls.isEmpty()) Text("Arama geçmişi boş.", color = K.muted)
        }
        items(calls.take(12), key = { "c" + it.number + it.date }) { call ->
            val known = Repo.clientForPhone(call.number)
            val display = known?.name ?: call.name
            GlassCard({
                if (display.isNotBlank()) book(display, call.number)
                else { phone = Phone.pretty(call.number); name = ""; hint = "Yeni numara — adını yazıp kaydedin." }
            }, Modifier.fillMaxWidth().padding(bottom = 8.dp), level = Glass.Thin) {
                val (icon, tint) = when (call.type) {
                    CallLog.Calls.MISSED_TYPE, CallLog.Calls.REJECTED_TYPE -> Icons.AutoMirrored.Outlined.CallMissed to K.danger
                    CallLog.Calls.OUTGOING_TYPE -> Icons.AutoMirrored.Outlined.CallMade to K.muted
                    else -> Icons.AutoMirrored.Outlined.CallReceived to K.accent
                }
                Box(Modifier.padding(12.dp).size(40.dp).clip(CircleShape).background(tint.copy(alpha = .12f)),
                    contentAlignment = Alignment.Center) { Icon(icon, null, tint = tint, modifier = Modifier.size(20.dp)) }
                Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
                    Text(display.ifBlank { Phone.pretty(call.number) }, fontWeight = FontWeight.SemiBold, color = K.text)
                    Text((if (display.isNotBlank()) Phone.pretty(call.number) + " · " else "") +
                        DateUtils.getRelativeTimeSpanString(call.date), fontSize = 13.sp, color = K.muted)
                }
                if (known != null) Box(Modifier.padding(end = 12.dp)) { Badge("Müşteri") }
            }
        }

        item {
            Divider()
            SecTitle("Yeni müşteri")
            KField(name, { name = it }, "Ad Soyad", Modifier.fillMaxWidth(), icon = Icons.Outlined.Person)
            Spacer(Modifier.height(8.dp))
            KField(phone, { phone = it }, "Telefon", Modifier.fillMaxWidth(), icon = Icons.Outlined.Phone,
                keyboard = KeyboardOptions(keyboardType = KeyboardType.Phone))
            hint?.let { Text(it, fontSize = 13.sp, color = K.ink, modifier = Modifier.padding(start = 6.dp, top = 6.dp)) }
            Spacer(Modifier.height(10.dp))
            GlassButton("Rehberden seç", {
                pickContact.launch(Intent(Intent.ACTION_PICK, ContactsContract.CommonDataKinds.Phone.CONTENT_URI))
            }, icon = Icons.Outlined.Contacts, modifier = Modifier.fillMaxWidth())
            Spacer(Modifier.height(12.dp))
            DropButton("Randevuyu kaydet", { book(name, phone) }, Modifier.fillMaxWidth(), icon = Icons.Outlined.Check,
                enabled = name.isNotBlank() || Phone.digits(phone).isNotEmpty())
        }

        val recent = Repo.recentClients.filter {
            search.isBlank() || it.name.contains(search, true) ||
                (Phone.digits(search).isNotEmpty() && Phone.digits(it.phone).contains(Phone.digits(search)))
        }.take(30)
        if (Repo.clients.isNotEmpty()) item {
            Divider()
            SecTitle("Son müşteriler")
            KField(search, { search = it }, "Müşteri ara", Modifier.fillMaxWidth().padding(bottom = 10.dp), icon = Icons.Outlined.Search)
        }
        items(recent, key = { "m" + it.id }) { c ->
            GlassCard({ book(c.name, c.phone) }, Modifier.fillMaxWidth().padding(bottom = 8.dp), level = Glass.Thin) {
                Box(Modifier.padding(12.dp)) { Avatar(c.name) }
                Column(Modifier.weight(1f)) {
                    Text(c.name, fontWeight = FontWeight.SemiBold, color = K.text)
                    if (c.phone.isNotBlank()) Text(Phone.pretty(c.phone), fontSize = 13.sp, color = K.muted)
                }
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ServiceChips(services: List<Service>, selected: Set<String>, onChange: (Set<String>) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        services.forEach { s ->
            val on = s.id in selected
            KChip(s.name, on, { onChange(if (on) selected - s.id else selected + s.id) }, trailing = Fmt.money(s.price))
        }
    }
}

@Composable
fun DetailSheet(original: Appointment, onDismiss: () -> Unit) {
    val ctx = LocalContext.current
    var a by remember { mutableStateOf(original) }
    var priceText by remember { mutableStateOf(if (original.price > 0) original.price.toString() else "") }
    var confirmDelete by remember { mutableStateOf(false) }
    val services = Repo.settings.services

    fun open(intent: Intent) = try { ctx.startActivity(intent) } catch (_: Exception) {}
    val reminder = "Merhaba ${a.clientName}, ${a.start.format(Fmt.dayTitle)} saat ${a.start.format(Fmt.time)} randevunuzu hatırlatırız. 💈"

    KSheet(a.clientName.ifBlank { "Randevu" }, onDismiss) {
        item {
            Text("${a.start.format(Fmt.time)} · ${a.start.format(Fmt.dayTitle)}" + if (a.price > 0) " · ${Fmt.money(a.price)}" else "",
                color = K.muted)
            if (a.phone.isNotBlank()) Row(Modifier.padding(top = 14.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                GlassButton("Ara", { open(Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Phone.digits(a.phone)))) },
                    Modifier.weight(1f), icon = Icons.Outlined.Call)
                GlassButton("WhatsApp", {
                    open(Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/${Phone.international(a.phone)}?text=" + Uri.encode(reminder))))
                }, Modifier.weight(1.3f), icon = Icons.AutoMirrored.Outlined.Chat)
                GlassButton("SMS", {
                    open(Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + Phone.digits(a.phone))).putExtra("sms_body", reminder))
                }, Modifier.weight(1f), icon = Icons.Outlined.Sms)
            }
            Divider()
        }
        item {
            SecTitle("Müşteri")
            KField(a.clientName, { a = a.copy(clientName = it) }, "Ad Soyad", Modifier.fillMaxWidth(), icon = Icons.Outlined.Person)
            Spacer(Modifier.height(8.dp))
            KField(a.phone, { a = a.copy(phone = it) }, "Telefon", Modifier.fillMaxWidth(), icon = Icons.Outlined.Phone,
                keyboard = KeyboardOptions(keyboardType = KeyboardType.Phone))
            Divider()
        }
        item {
            SecTitle("Zaman")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                GlassButton(a.start.format(Fmt.dayTitle), {
                    DatePickerDialog(ctx, { _, y, m, d ->
                        a = a.copy(start = a.start.withYear(y).withMonth(m + 1).withDayOfMonth(d))
                    }, a.start.year, a.start.monthValue - 1, a.start.dayOfMonth).show()
                }, Modifier.weight(1f), icon = Icons.Outlined.CalendarMonth)
                GlassButton(a.start.format(Fmt.time), {
                    TimePickerDialog(ctx, { _, h, m -> a = a.copy(start = a.start.withHour(h).withMinute(m)) },
                        a.start.hour, a.start.minute, true).show()
                }, icon = Icons.Outlined.Schedule)
            }
            Divider()
        }
        if (services.isNotEmpty()) item {
            SecTitle("İstek ve fiyat")
            val sel = services.filter { it.name in a.services }.map { it.id }.toSet()
            ServiceChips(services, sel) { ids ->
                val ch = services.filter { it.id in ids }
                val total = ch.sumOf { it.price }
                a = a.copy(services = ch.map { it.name }, price = total)
                priceText = if (total > 0) total.toString() else ""
            }
            Spacer(Modifier.height(10.dp))
            KField(priceText, {
                priceText = it.filter(Char::isDigit).take(6)
                a = a.copy(price = priceText.toIntOrNull() ?: 0)
            }, "Ücret", Modifier.fillMaxWidth(), keyboard = KeyboardOptions(keyboardType = KeyboardType.Number),
                suffix = "₺", align = TextAlign.End, icon = Icons.Outlined.Payments)
            Text("Hizmet seçince otomatik hesaplanır, elle değiştirebilirsiniz.", fontSize = 12.5.sp, color = K.muted,
                modifier = Modifier.padding(start = 6.dp, top = 6.dp))
            Divider()
        }
        item {
            SecTitle("Not")
            KField(a.note, { a = a.copy(note = it) }, "Örn. kısa kesim, 3 numara", Modifier.fillMaxWidth(),
                singleLine = false, minLines = 2)
            Row(Modifier.padding(top = 18.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                DropButton("Kaydet", { Repo.update(a); onDismiss() }, Modifier.weight(1f), icon = Icons.Outlined.Check)
                GlassButton("Sil", { confirmDelete = true }, icon = Icons.Outlined.Delete, tint = K.danger)
            }
        }
    }

    if (confirmDelete) AlertDialog(
        onDismissRequest = { confirmDelete = false },
        containerColor = Color(0xFFF5FBF7), shape = RoundedCornerShape(K.rLg),
        title = { Text("Randevu silinsin mi?") },
        confirmButton = { TextButton({ Repo.delete(original); confirmDelete = false; onDismiss() }) { Text("Sil", color = K.danger) } },
        dismissButton = { TextButton({ confirmDelete = false }) { Text("Vazgeç") } },
    )
}
