package com.berber.randevu

import android.Manifest
import android.app.TimePickerDialog
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.provider.Settings as AndroidSettings
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun ClientsScreen(modifier: Modifier = Modifier) {
    val ctx = LocalContext.current
    var search by remember { mutableStateOf("") }
    var toDelete by remember { mutableStateOf<Client?>(null) }
    val list = Repo.clients.sortedBy { it.name.lowercase(TR) }.filter {
        search.isBlank() || it.name.contains(search, true) ||
            (Phone.digits(search).isNotEmpty() && Phone.digits(it.phone).contains(Phone.digits(search)))
    }

    Column(modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Müşteriler") }, windowInsets = WindowInsets(0))
        OutlinedTextField(search, { search = it }, placeholder = { Text("İsim veya numara") }, singleLine = true,
            leadingIcon = { Icon(Icons.Outlined.Search, null) },
            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp))
        if (Repo.clients.isEmpty()) {
            Column(Modifier.fillMaxSize().padding(32.dp), horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center) {
                Icon(Icons.Outlined.Group, null, Modifier.size(48.dp), tint = MaterialTheme.colorScheme.outline)
                Text("Henüz müşteri yok", style = MaterialTheme.typography.titleMedium)
                Text("Randevu ekledikçe müşteriler burada listelenir.", textAlign = TextAlign.Center,
                    color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        }
        LazyColumn(contentPadding = PaddingValues(16.dp)) {
            items(list, key = { it.id }) { c ->
                Row(Modifier.fillMaxWidth().padding(vertical = 6.dp), verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                    Avatar(c.name)
                    Column(Modifier.weight(1f)) {
                        Text(c.name, fontWeight = FontWeight.Medium)
                        Text(listOf(Phone.pretty(c.phone), "${Repo.visitCount(c)} randevu").filter { it.isNotBlank() }
                            .joinToString(" · "), style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.onSurfaceVariant)
                    }
                    if (c.phone.isNotBlank()) IconButton({
                        ctx.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Phone.digits(c.phone))))
                    }) { Icon(Icons.Outlined.Call, "Ara", tint = MaterialTheme.colorScheme.primary) }
                    IconButton({ toDelete = c }) { Icon(Icons.Outlined.Delete, "Sil", tint = MaterialTheme.colorScheme.outline) }
                }
            }
        }
    }
    toDelete?.let { c ->
        AlertDialog(
            onDismissRequest = { toDelete = null },
            title = { Text("${c.name} silinsin mi?") },
            text = { Text("Randevuları silinmez, sadece müşteri listesinden çıkar.") },
            confirmButton = { TextButton({ Repo.deleteClient(c); toDelete = null }) { Text("Sil") } },
            dismissButton = { TextButton({ toDelete = null }) { Text("Vazgeç") } },
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(modifier: Modifier = Modifier) {
    val ctx = LocalContext.current
    val s = Repo.settings
    var newName by remember { mutableStateOf("") }
    var newPrice by remember { mutableStateOf("") }
    val notifOff = Build.VERSION.SDK_INT >= 33 &&
        ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED

    fun pickTime(current: Int, set: (Int) -> Unit) =
        TimePickerDialog(ctx, { _, h, m -> set(h * 60 + m) }, current / 60, current % 60, true).show()

    Column(modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Ayarlar") }, windowInsets = WindowInsets(0))
        LazyColumn(contentPadding = PaddingValues(horizontal = 16.dp, vertical = 4.dp)) {
            item {
                SectionTitle("Çalışma saatleri")
                SettingRow("İlk randevu", Fmt.minutes(s.openMinutes)) {
                    pickTime(s.openMinutes) { v -> Repo.updateSettings { it.copy(openMinutes = v) } }
                }
                SettingRow("Son randevu biter", Fmt.minutes(s.closeMinutes)) {
                    pickTime(s.closeMinutes) { v -> Repo.updateSettings { it.copy(closeMinutes = v) } }
                }
                Choice("Kaç dakikada bir müşteri", s.slotLength, listOf(10, 15, 20, 30, 40, 45, 60, 90), { "$it dk" }) { v ->
                    Repo.updateSettings { it.copy(slotLength = v) }
                }
                val count = if (s.closeMinutes > s.openMinutes) (s.closeMinutes - s.openMinutes) / s.slotLength.coerceAtLeast(5) else 0
                Text("Günde $count randevu kutucuğu oluşur. Mevcut randevular saat değişse de silinmez.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            item {
                SectionTitle("Hatırlatma bildirimi")
                Choice("Randevudan", s.reminderMinutes, listOf(0, 5, 10, 15, 30, 45, 60, 120), Fmt::reminderLabel) { v ->
                    Repo.updateSettings { it.copy(reminderMinutes = v) }
                }
                if (notifOff && s.reminderMinutes > 0) TextButton({
                    ctx.startActivity(Intent(AndroidSettings.ACTION_APP_NOTIFICATION_SETTINGS)
                        .putExtra(AndroidSettings.EXTRA_APP_PACKAGE, ctx.packageName))
                }) { Icon(Icons.Outlined.NotificationsOff, null); Spacer(Modifier.width(6.dp)); Text("Bildirimler kapalı — açmak için dokunun") }
                Text("Her randevudan önce bildirim gelir: saat, müşteri, istek ve ücret.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
            item { SectionTitle("Hizmetler ve fiyatlar") }
            items(s.services, key = { it.id }) { sv ->
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
                    modifier = Modifier.padding(vertical = 4.dp)) {
                    OutlinedTextField(sv.name, { n -> Repo.updateSettings { st ->
                        st.copy(services = st.services.map { if (it.id == sv.id) it.copy(name = n) else it }) } },
                        singleLine = true, modifier = Modifier.weight(1f))
                    OutlinedTextField(if (sv.price == 0) "" else sv.price.toString(), { p -> Repo.updateSettings { st ->
                        st.copy(services = st.services.map {
                            if (it.id == sv.id) it.copy(price = p.filter(Char::isDigit).take(6).toIntOrNull() ?: 0) else it })
                    } }, singleLine = true, suffix = { Text("₺") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
                        modifier = Modifier.width(110.dp))
                    IconButton({ Repo.updateSettings { st -> st.copy(services = st.services.filterNot { it.id == sv.id }) } }) {
                        Icon(Icons.Outlined.Delete, "Sil", tint = MaterialTheme.colorScheme.outline)
                    }
                }
            }
            item {
                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp),
                    modifier = Modifier.padding(vertical = 4.dp)) {
                    OutlinedTextField(newName, { newName = it }, placeholder = { Text("Yeni hizmet") },
                        singleLine = true, modifier = Modifier.weight(1f))
                    OutlinedTextField(newPrice, { newPrice = it.filter(Char::isDigit).take(6) }, placeholder = { Text("Fiyat") },
                        singleLine = true, suffix = { Text("₺") },
                        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number), modifier = Modifier.width(110.dp))
                    IconButton({
                        val n = newName.trim()
                        Repo.updateSettings { it.copy(services = it.services + Service(name = n, price = newPrice.toIntOrNull() ?: 0)) }
                        newName = ""; newPrice = ""
                    }, enabled = newName.isNotBlank()) { Icon(Icons.Outlined.AddCircle, "Ekle", tint = MaterialTheme.colorScheme.primary) }
                }
                Text("Randevu eklerken müşterinin isteğini seçersiniz; tahmini ücret bu fiyatlardan hesaplanır.",
                    style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                Spacer(Modifier.height(24.dp))
            }
        }
    }
}

@Composable
private fun SettingRow(title: String, value: String, onClick: () -> Unit) {
    ClickRow(onClick) {
        Text(title, Modifier.weight(1f))
        Text(value, color = MaterialTheme.colorScheme.primary, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
private fun Choice(title: String, value: Int, options: List<Int>, label: (Int) -> String, onPick: (Int) -> Unit) {
    var open by remember { mutableStateOf(false) }
    Box {
        SettingRow(title, label(value)) { open = true }
        DropdownMenu(open, { open = false }, Modifier.align(Alignment.TopEnd)) {
            options.forEach { o ->
                DropdownMenuItem(text = { Text(label(o)) }, onClick = { onPick(o); open = false },
                    trailingIcon = if (o == value) {{ Icon(Icons.Outlined.Check, null) }} else null)
            }
        }
    }
}
