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
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.CallMade
import androidx.compose.material.icons.automirrored.outlined.CallMissed
import androidx.compose.material.icons.automirrored.outlined.CallReceived
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun BookingSheet(time: LocalDateTime, onDismiss: () -> Unit) {
    val ctx = LocalContext.current
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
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

    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet) {
        LazyColumn(Modifier.fillMaxWidth().imePadding(), contentPadding = PaddingValues(horizontal = 20.dp, vertical = 4.dp)) {
            item {
                Text("${time.format(Fmt.time)} · ${time.format(Fmt.dayTitle)}",
                    style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
            }
            if (Repo.settings.services.isNotEmpty()) item {
                SectionTitle("İstek")
                ServiceChips(Repo.settings.services, chosen) { chosen = it }
                Text("Tahmini ücret: ${Fmt.money(services().sumOf { it.price })}",
                    style = MaterialTheme.typography.labelLarge, modifier = Modifier.padding(top = 4.dp))
            }

            item {
                SectionTitle("Yeni müşteri")
                OutlinedTextField(name, { name = it }, label = { Text("Ad Soyad") }, singleLine = true,
                    modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(phone, { phone = it }, label = { Text("Telefon") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone),
                    modifier = Modifier.fillMaxWidth())
                hint?.let { Text(it, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.secondary) }
                Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button({ book(name, phone) }, enabled = name.isNotBlank() || Phone.digits(phone).isNotEmpty()) {
                        Icon(Icons.Outlined.Check, null); Spacer(Modifier.width(6.dp)); Text("Kaydet")
                    }
                    OutlinedButton({
                        pickContact.launch(Intent(Intent.ACTION_PICK, ContactsContract.CommonDataKinds.Phone.CONTENT_URI))
                    }) {
                        Icon(Icons.Outlined.Contacts, null); Spacer(Modifier.width(6.dp)); Text("Rehberden seç")
                    }
                }
            }

            item { SectionTitle("Son arayanlar") }
            if (!hasCallLog) item {
                OutlinedButton({ askCallLog.launch(Manifest.permission.READ_CALL_LOG) }) {
                    Icon(Icons.Outlined.Call, null); Spacer(Modifier.width(6.dp)); Text("Arama geçmişini göster")
                }
            } else if (calls.isEmpty()) item {
                Text("Arama geçmişi boş.", color = MaterialTheme.colorScheme.outline)
            }
            items(calls, key = { "c" + it.number + it.date }) { call ->
                val known = Repo.clientForPhone(call.number)
                val display = known?.name ?: call.name
                ClickRow({
                    if (display.isNotBlank()) book(display, call.number)
                    else {
                        phone = Phone.pretty(call.number); name = ""
                        hint = "Yeni numara — adını yazıp Kaydet'e dokunun."
                    }
                }) {
                    val (icon, tint) = when (call.type) {
                        CallLog.Calls.MISSED_TYPE, CallLog.Calls.REJECTED_TYPE -> Icons.AutoMirrored.Outlined.CallMissed to Color(0xFFD32F2F)
                        CallLog.Calls.OUTGOING_TYPE -> Icons.AutoMirrored.Outlined.CallMade to MaterialTheme.colorScheme.outline
                        else -> Icons.AutoMirrored.Outlined.CallReceived to Color(0xFF2E7D32)
                    }
                    Icon(icon, null, tint = tint)
                    Column(Modifier.weight(1f)) {
                        Text(display.ifBlank { Phone.pretty(call.number) }, fontWeight = FontWeight.Medium)
                        Text(
                            (if (display.isNotBlank()) Phone.pretty(call.number) + " · " else "") +
                                DateUtils.getRelativeTimeSpanString(call.date),
                            style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (known != null) AssistChip({}, { Text("Müşteri") })
                }
            }

            val recent = Repo.recentClients.filter {
                search.isBlank() || it.name.contains(search, true) ||
                    (Phone.digits(search).isNotEmpty() && Phone.digits(it.phone).contains(Phone.digits(search)))
            }.take(30)
            if (Repo.clients.isNotEmpty()) item {
                SectionTitle("Son müşteriler")
                OutlinedTextField(search, { search = it }, placeholder = { Text("Müşteri ara") }, singleLine = true,
                    leadingIcon = { Icon(Icons.Outlined.Search, null) }, modifier = Modifier.fillMaxWidth())
            }
            items(recent, key = { "m" + it.id }) { c ->
                ClickRow({ book(c.name, c.phone) }) {
                    Avatar(c.name)
                    Column(Modifier.weight(1f)) {
                        Text(c.name, fontWeight = FontWeight.Medium)
                        if (c.phone.isNotBlank()) Text(Phone.pretty(c.phone), style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
            }
            item { Spacer(Modifier.height(32.dp)) }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun ServiceChips(services: List<Service>, selected: Set<String>, onChange: (Set<String>) -> Unit) {
    FlowRow(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        services.forEach { s ->
            val on = s.id in selected
            FilterChip(
                selected = on,
                onClick = { onChange(if (on) selected - s.id else selected + s.id) },
                label = { Text("${s.name} · ${Fmt.money(s.price)}") },
                leadingIcon = if (on) {{ Icon(Icons.Outlined.Check, null, Modifier.size(18.dp)) }} else null,
            )
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DetailSheet(original: Appointment, onDismiss: () -> Unit) {
    val ctx = LocalContext.current
    val sheet = rememberModalBottomSheetState(skipPartiallyExpanded = true)
    var a by remember { mutableStateOf(original) }
    var priceText by remember { mutableStateOf(if (original.price > 0) original.price.toString() else "") }
    var confirmDelete by remember { mutableStateOf(false) }
    val services = Repo.settings.services

    fun open(intent: Intent) = try { ctx.startActivity(intent) } catch (_: Exception) {}
    val reminder = "Merhaba ${a.clientName}, ${a.start.format(Fmt.dayTitle)} saat ${a.start.format(Fmt.time)} randevunuzu hatırlatırız. 💈"

    ModalBottomSheet(onDismissRequest = onDismiss, sheetState = sheet) {
        LazyColumn(Modifier.fillMaxWidth().imePadding(), contentPadding = PaddingValues(horizontal = 20.dp, vertical = 4.dp)) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Avatar(a.clientName)
                    Column {
                        Text(a.clientName, style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                        Text("${a.start.format(Fmt.time)} · ${a.start.format(Fmt.dayTitle)}",
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                }
                if (a.phone.isNotBlank()) Row(Modifier.padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    FilledTonalButton({ open(Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Phone.digits(a.phone)))) },
                        Modifier.weight(1f)) { Icon(Icons.Outlined.Call, null); Spacer(Modifier.width(4.dp)); Text("Ara") }
                    FilledTonalButton({
                        open(Intent(Intent.ACTION_VIEW, Uri.parse(
                            "https://wa.me/${Phone.international(a.phone)}?text=" + Uri.encode(reminder))))
                    }, Modifier.weight(1f)) { Text("WhatsApp") }
                    FilledTonalButton({
                        open(Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + Phone.digits(a.phone)))
                            .putExtra("sms_body", reminder))
                    }, Modifier.weight(1f)) { Icon(Icons.Outlined.Sms, null); Spacer(Modifier.width(4.dp)); Text("SMS") }
                }
            }
            item {
                SectionTitle("Müşteri")
                OutlinedTextField(a.clientName, { a = a.copy(clientName = it) }, label = { Text("Ad Soyad") },
                    singleLine = true, modifier = Modifier.fillMaxWidth())
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(a.phone, { a = a.copy(phone = it) }, label = { Text("Telefon") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone), modifier = Modifier.fillMaxWidth())
            }
            item {
                SectionTitle("Zaman")
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedButton({
                        DatePickerDialog(ctx, { _, y, m, d ->
                            a = a.copy(start = a.start.withYear(y).withMonth(m + 1).withDayOfMonth(d))
                        }, a.start.year, a.start.monthValue - 1, a.start.dayOfMonth).show()
                    }) { Icon(Icons.Outlined.CalendarMonth, null); Spacer(Modifier.width(6.dp)); Text(a.start.format(Fmt.dayTitle)) }
                    OutlinedButton({
                        TimePickerDialog(ctx, { _, h, m -> a = a.copy(start = a.start.withHour(h).withMinute(m)) },
                            a.start.hour, a.start.minute, true).show()
                    }) { Icon(Icons.Outlined.Schedule, null); Spacer(Modifier.width(6.dp)); Text(a.start.format(Fmt.time)) }
                }
            }
            if (services.isNotEmpty()) item {
                SectionTitle("İstek ve fiyat")
                val sel = services.filter { it.name in a.services }.map { it.id }.toSet()
                ServiceChips(services, sel) { ids ->
                    val ch = services.filter { it.id in ids }
                    val total = ch.sumOf { it.price }
                    a = a.copy(services = ch.map { it.name }, price = total)
                    priceText = if (total > 0) total.toString() else ""
                }
                OutlinedTextField(priceText, {
                    priceText = it.filter(Char::isDigit)
                    a = a.copy(price = priceText.toIntOrNull() ?: 0)
                }, label = { Text("Ücret (₺)") }, singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                    supportingText = { Text("Hizmet seçince otomatik hesaplanır, elle değiştirebilirsiniz.") },
                    modifier = Modifier.fillMaxWidth().padding(top = 8.dp))
            }
            item {
                SectionTitle("Not")
                OutlinedTextField(a.note, { a = a.copy(note = it) }, placeholder = { Text("Örn. kısa kesim, 3 numara") },
                    modifier = Modifier.fillMaxWidth(), minLines = 2)
            }
            item {
                Row(Modifier.padding(vertical = 16.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    Button({ Repo.update(a); onDismiss() }, Modifier.weight(1f)) { Text("Kaydet") }
                    OutlinedButton({ confirmDelete = true }, colors = ButtonDefaults.outlinedButtonColors(
                        contentColor = MaterialTheme.colorScheme.error)) {
                        Icon(Icons.Outlined.Delete, null); Spacer(Modifier.width(4.dp)); Text("Sil")
                    }
                }
                Spacer(Modifier.height(24.dp))
            }
        }
    }

    if (confirmDelete) AlertDialog(
        onDismissRequest = { confirmDelete = false },
        title = { Text("Randevu silinsin mi?") },
        confirmButton = { TextButton({ Repo.delete(original); confirmDelete = false; onDismiss() }) { Text("Sil") } },
        dismissButton = { TextButton({ confirmDelete = false }) { Text("Vazgeç") } },
    )
}
