package com.berber.randevu

import android.Manifest
import android.app.TimePickerDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings as AndroidSettings
import androidx.compose.animation.animateColorAsState
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat

@Composable
private fun ScreenTitle(title: String, sub: String? = null) {
    Column(Modifier.padding(start = 4.dp, top = 14.dp, bottom = 12.dp)) {
        Text(title, style = MaterialTheme.typography.headlineMedium, color = K.text)
        if (sub != null) Text(sub, color = K.muted, fontSize = 14.sp)
    }
}

@Composable
fun ClientsScreen() {
    val ctx = LocalContext.current
    var search by remember { mutableStateOf("") }
    var toDelete by remember { mutableStateOf<Client?>(null) }
    val list = Repo.clients.sortedBy { it.name.lowercase(TR) }.filter {
        search.isBlank() || it.name.contains(search, true) ||
            (Phone.digits(search).isNotEmpty() && Phone.digits(it.phone).contains(Phone.digits(search)))
    }

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 10.dp, bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item { TopPill("Randevu") }
        item { ScreenTitle("Müşteriler", "${Repo.clients.size} kişi") }
        item { KField(search, { search = it }, "İsim veya numara", Modifier.fillMaxWidth().padding(bottom = 6.dp), icon = Icons.Outlined.Search) }
        if (Repo.clients.isEmpty()) item {
            Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(K.rLg)).padding(32.dp),
                horizontalAlignment = Alignment.CenterHorizontally) {
                Text("Henüz müşteri yok", style = MaterialTheme.typography.titleLarge, color = K.text)
                Text("Randevu ekledikçe müşteriler burada listelenir.", textAlign = TextAlign.Center, color = K.muted,
                    modifier = Modifier.padding(top = 6.dp))
            }
        }
        items(list, key = { it.id }) { c ->
            Row(Modifier.fillMaxWidth().glass().padding(10.dp), verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                Avatar(c.name)
                Column(Modifier.weight(1f)) {
                    Text(c.name, fontWeight = FontWeight.SemiBold, color = K.text)
                    Text(listOf(Phone.pretty(c.phone), "${Repo.visitCount(c)} randevu").filter { it.isNotBlank() }
                        .joinToString(" · "), fontSize = 13.sp, color = K.muted)
                }
                if (c.phone.isNotBlank()) GlassButton(null, {
                    ctx.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Phone.digits(c.phone))))
                }, icon = Icons.Outlined.Call, tint = K.accent)
                GlassButton(null, { toDelete = c }, icon = Icons.Outlined.Delete, tint = K.danger)
            }
        }
    }
    toDelete?.let { c ->
        AlertDialog(
            onDismissRequest = { toDelete = null },
            containerColor = Color(0xFFF5FBF7), shape = RoundedCornerShape(K.rLg),
            title = { Text("${c.name} silinsin mi?") },
            text = { Text("Randevuları silinmez, sadece müşteri listesinden çıkar.") },
            confirmButton = { TextButton({ Repo.deleteClient(c); toDelete = null }) { Text("Sil", color = K.danger) } },
            dismissButton = { TextButton({ toDelete = null }) { Text("Vazgeç") } },
        )
    }
}

@Composable
fun SettingsScreen() {
    val ctx = LocalContext.current
    val s = Repo.settings
    var newName by remember { mutableStateOf("") }
    var newPrice by remember { mutableStateOf("") }
    val notifOff = Build.VERSION.SDK_INT >= 33 &&
        ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED

    fun pickTime(current: Int, set: (Int) -> Unit) =
        TimePickerDialog(ctx, { _, h, m -> set(h * 60 + m) }, current / 60, current % 60, true).show()

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 10.dp, bottom = 120.dp)) {
        item { TopPill("Randevu") }
        item { ScreenTitle("Ayarlar") }
        item {
            Column(Modifier.fillMaxWidth().glass(RoundedCornerShape(K.rLg)).padding(horizontal = 18.dp).padding(bottom = 18.dp)) {
                SecTitle("Çalışma saatleri")
                SettingRow("İlk randevu", Fmt.minutes(s.openMinutes)) {
                    pickTime(s.openMinutes) { v -> Repo.updateSettings { it.copy(openMinutes = v) } }
                }
                SettingRow("Son randevu biter", Fmt.minutes(s.closeMinutes)) {
                    pickTime(s.closeMinutes) { v -> Repo.updateSettings { it.copy(closeMinutes = v) } }
                }
                val count = if (s.closeMinutes > s.openMinutes) (s.closeMinutes - s.openMinutes) / s.slotLength.coerceAtLeast(5) else 0
                Text("Kaç dakikada bir müşteri", color = K.text, modifier = Modifier.padding(top = 10.dp))
                Text("Günde $count randevu kutucuğu oluşur.", fontSize = 12.5.sp, color = K.muted, modifier = Modifier.padding(bottom = 8.dp))
                Seg((listOf(15, 20, 30, 45, 60) + s.slotLength).distinct().sorted(), s.slotLength, { "$it dk" }) { v ->
                    Repo.updateSettings { it.copy(slotLength = v) }
                }

                Line()
                SecTitle("Hatırlatma")
                Text("Randevudan önce bildirim", color = K.text, modifier = Modifier.padding(bottom = 8.dp))
                Seg((listOf(0, 10, 15, 30, 60) + s.reminderMinutes).distinct().sorted(), s.reminderMinutes,
                    { if (it == 0) "Kapalı" else if (it % 60 == 0) "${it / 60} sa" else "$it dk" }) { v ->
                    Repo.updateSettings { it.copy(reminderMinutes = v) }
                }
                if (notifOff && s.reminderMinutes > 0) GlassButton("Bildirimler kapalı — aç", {
                    ctx.startActivity(Intent(AndroidSettings.ACTION_APP_NOTIFICATION_SETTINGS)
                        .putExtra(AndroidSettings.EXTRA_APP_PACKAGE, ctx.packageName))
                }, Modifier.padding(top = 10.dp), icon = Icons.Outlined.NotificationsOff, tint = K.danger)
                Text("Her randevudan önce bildirim gelir: saat, müşteri, istek ve ücret.", fontSize = 12.5.sp,
                    color = K.muted, modifier = Modifier.padding(top = 8.dp))

                Line()
                SecTitle("Hizmetler ve fiyatlar")
                s.services.forEach { sv ->
                    Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
                        modifier = Modifier.padding(bottom = 8.dp)) {
                        KField(sv.name, { n -> Repo.updateSettings { st ->
                            st.copy(services = st.services.map { if (it.id == sv.id) it.copy(name = n) else it }) } },
                            "Hizmet", Modifier.weight(1f))
                        KField(if (sv.price == 0) "" else sv.price.toString(), { p -> Repo.updateSettings { st ->
                            st.copy(services = st.services.map {
                                if (it.id == sv.id) it.copy(price = p.filter(Char::isDigit).take(6).toIntOrNull() ?: 0) else it })
                        } }, "0", Modifier.width(104.dp), keyboard = KeyboardOptions(keyboardType = KeyboardType.Number),
                            suffix = "₺", align = TextAlign.End)
                        GlassButton(null, { Repo.updateSettings { st -> st.copy(services = st.services.filterNot { it.id == sv.id }) } },
                            icon = Icons.Outlined.Delete, tint = K.danger)
                    }
                }
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    KField(newName, { newName = it }, "Yeni hizmet", Modifier.weight(1f))
                    KField(newPrice, { newPrice = it.filter(Char::isDigit).take(6) }, "Fiyat", Modifier.width(104.dp),
                        keyboard = KeyboardOptions(keyboardType = KeyboardType.Number), suffix = "₺", align = TextAlign.End)
                    GlassButton(null, {
                        val n = newName.trim()
                        Repo.updateSettings { it.copy(services = it.services + Service(name = n, price = newPrice.toIntOrNull() ?: 0)) }
                        newName = ""; newPrice = ""
                    }, icon = Icons.Outlined.Add, tint = K.accent, enabled = newName.isNotBlank())
                }
                Text("Randevu eklerken müşterinin isteğini seçersiniz; tahmini ücret bu fiyatlardan hesaplanır.",
                    fontSize = 12.5.sp, color = K.muted, modifier = Modifier.padding(top = 8.dp))
            }
        }
    }
}

@Composable
private fun Line() = Box(Modifier.padding(top = 16.dp).fillMaxWidth().height(1.dp).background(K.line))

@Composable
private fun SettingRow(title: String, value: String, onClick: () -> Unit) {
    Row(Modifier.fillMaxWidth().heightIn(min = 52.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(title, color = K.text, modifier = Modifier.weight(1f))
        GlassButton(value, onClick, icon = Icons.Outlined.Schedule, tint = K.ink)
    }
}

/** Akan seçim: cam hap içinde seçenekler, seçili olan yumuşak yeşil. */
@Composable
private fun Seg(options: List<Int>, value: Int, label: (Int) -> String, onPick: (Int) -> Unit) {
    Row(Modifier.fillMaxWidth().glass(CircleShape, Glass.Thin).padding(4.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        options.forEach { o ->
            val sel = o == value
            val src = remember { MutableInteractionSource() }
            val bg by animateColorAsState(if (sel) Color(0xFFCDEBD7) else Color.Transparent, label = "seg")
            Box(Modifier.weight(1f).jelly(src).clip(CircleShape).background(bg)
                .clickable(src, ripple(color = K.accent)) { onPick(o) }.heightIn(min = 38.dp),
                contentAlignment = Alignment.Center) {
                Text(label(o), color = if (sel) K.ink else K.text2, fontSize = 13.sp,
                    fontWeight = if (sel) FontWeight.SemiBold else FontWeight.Medium, maxLines = 1)
            }
        }
    }
}
