package com.berber.randevu

import android.app.DatePickerDialog
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.KeyboardArrowRight
import androidx.compose.material.icons.outlined.AddCircleOutline
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material.icons.outlined.ContentCut
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.temporal.ChronoUnit

@Composable
fun DayScreen() {
    val today = LocalDate.now()
    var selected by rememberSaveable { mutableStateOf(today) }
    var booking by remember { mutableStateOf<LocalDateTime?>(null) }
    var detail by remember { mutableStateOf<Appointment?>(null) }
    val ctx = LocalContext.current

    val slots = Repo.slots(selected)
    val booked = Repo.countOn(selected)
    val revenue = Repo.revenueOn(selected)

    LazyColumn(Modifier.fillMaxSize(), contentPadding = PaddingValues(start = 14.dp, end = 14.dp, top = 10.dp, bottom = 120.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp)) {
        item {
            TopPill(title = "Randevu") {
                if (selected != today) GlassButton("Bugün", { selected = today })
                GlassButton(null, {
                    DatePickerDialog(ctx, { _, y, m, d -> selected = LocalDate.of(y, m + 1, d) },
                        selected.year, selected.monthValue - 1, selected.dayOfMonth).show()
                }, icon = Icons.Outlined.CalendarMonth)
            }
        }
        item {
            Column(Modifier.padding(start = 4.dp, top = 14.dp, bottom = 4.dp)) {
                Text(selected.format(Fmt.dayTitle).replaceFirstChar { it.titlecase(TR) },
                    style = MaterialTheme.typography.headlineMedium, color = K.text)
                Text(relDay(selected, today), color = K.muted, fontSize = 14.sp)
            }
        }
        item { DateStrip(selected) { selected = it } }
        item {
            Column(Modifier.fillMaxWidth().glass().padding(16.dp)) {
                Row(verticalAlignment = Alignment.Bottom) {
                    Text("$booked randevu", style = MaterialTheme.typography.titleLarge, color = K.text, modifier = Modifier.weight(1f))
                    if (revenue > 0) Text("Tahmini ${Fmt.money(revenue)}", color = K.ink, fontFamily = FontFamily.Monospace, fontSize = 14.sp)
                }
                Spacer(Modifier.height(10.dp))
                Tube(if (slots.isEmpty()) 0f else booked.toFloat() / slots.size)
                Spacer(Modifier.height(8.dp))
                val s = Repo.settings
                Text("${(slots.size - booked).coerceAtLeast(0)} boş saat · ${Fmt.minutes(s.openMinutes)}–${Fmt.minutes(s.closeMinutes)} · ${s.slotLength} dk",
                    color = K.muted, fontSize = 13.sp)
            }
            Spacer(Modifier.height(6.dp))
        }
        items(slots, key = { it.toString() }) { t ->
            val a = Repo.appointmentAt(t)
            if (a == null) EmptySlot(t) { booking = t } else BookedSlot(a) { detail = a }
        }
    }

    booking?.let { t -> BookingSheet(t) { booking = null } }
    detail?.let { a -> DetailSheet(a) { detail = null } }
}

private fun relDay(d: LocalDate, today: LocalDate): String {
    val n = ChronoUnit.DAYS.between(today, d)
    return when { n == 0L -> "Bugün"; n == 1L -> "Yarın"; n == -1L -> "Dün"; n > 0 -> "$n gün sonra"; else -> "${-n} gün önce" }
}

/** Üstte süzülen cam başlık: Kloro ikonu + başlık + eylemler. */
@Composable
fun TopPill(title: String, actions: @Composable RowScope.() -> Unit = {}) {
    Row(Modifier.fillMaxWidth().glass(CircleShape, Glass.Thick).padding(start = 8.dp, end = 8.dp, top = 8.dp, bottom = 8.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        KloroIcon(40.dp)
        Text(title, style = MaterialTheme.typography.titleLarge, color = K.text, modifier = Modifier.weight(1f).padding(start = 4.dp))
        actions()
    }
}

@Composable
fun KloroIcon(size: androidx.compose.ui.unit.Dp) {
    Box(Modifier.size(size).shadow(8.dp, RoundedCornerShape(size * .28f), spotColor = K.accent)
        .clip(RoundedCornerShape(size * .28f)).background(K.drop), contentAlignment = Alignment.Center) {
        Icon(Icons.Outlined.ContentCut, null, tint = Color.White, modifier = Modifier.size(size * .5f))
    }
}

@Composable
private fun DateStrip(selected: LocalDate, onSelect: (LocalDate) -> Unit) {
    val today = LocalDate.now()
    val center = if (kotlin.math.abs(ChronoUnit.DAYS.between(today, selected)) > 60) selected else today
    val days = remember(center) { (-30L..90L).map { center.plusDays(it) } }
    val state = rememberLazyListState(initialFirstVisibleItemIndex = (days.indexOf(selected) - 2).coerceAtLeast(0))
    LaunchedEffect(selected) {
        val i = days.indexOf(selected)
        if (i >= 0) state.animateScrollToItem((i - 2).coerceAtLeast(0))
    }
    LazyRow(state = state, modifier = Modifier.fillMaxWidth(),
        contentPadding = PaddingValues(horizontal = 2.dp, vertical = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        items(days, key = { it.toEpochDay() }) { d ->
            val sel = d == selected
            val isToday = d == today
            val count = Repo.countOn(d)
            val src = remember { MutableInteractionSource() }
            val shape = RoundedCornerShape(22.dp)
            Column(
                Modifier.jelly(src).size(width = 56.dp, height = 76.dp)
                    .then(if (sel) Modifier.shadow(10.dp, shape, spotColor = K.accent).clip(shape).background(K.drop)
                          else Modifier.glass(shape, Glass.Thin))
                    .then(if (isToday && !sel) Modifier.border(1.5.dp, K.accent, shape) else Modifier)
                    .clickable(src, ripple(color = K.accent)) { onSelect(d) },
                horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center,
            ) {
                val c = if (sel) Color.White else if (isToday) K.ink else K.text2
                Text(d.format(Fmt.weekdayShort).uppercase(TR).trimEnd('.'), color = c, fontSize = 11.sp,
                    fontWeight = FontWeight.SemiBold, letterSpacing = .6.sp)
                Text("${d.dayOfMonth}", color = c, fontFamily = K.display, fontWeight = FontWeight.Bold, fontSize = 21.sp)
                Box(Modifier.size(6.dp).clip(CircleShape).background(
                    if (count == 0) Color.Transparent else if (sel) Color.White else K.accent))
            }
        }
    }
}

@Composable
private fun EmptySlot(t: LocalDateTime, onClick: () -> Unit) {
    GlassCard(onClick, Modifier.fillMaxWidth().heightIn(min = 58.dp), level = Glass.Thin) {
        Spacer(Modifier.width(16.dp))
        Text(t.format(Fmt.time), Modifier.width(56.dp), color = K.muted, fontFamily = FontFamily.Monospace, fontSize = 16.sp)
        Text("Boş", color = K.muted, modifier = Modifier.weight(1f))
        Icon(Icons.Outlined.AddCircleOutline, "Ekle", tint = K.accent)
        Spacer(Modifier.width(16.dp))
    }
}

@Composable
private fun BookedSlot(a: Appointment, onClick: () -> Unit) {
    GlassCard(onClick, Modifier.fillMaxWidth().heightIn(min = 62.dp)) {
        Spacer(Modifier.width(16.dp))
        Text(a.start.format(Fmt.time), Modifier.width(56.dp), color = K.ink, fontFamily = FontFamily.Monospace,
            fontWeight = FontWeight.Bold, fontSize = 16.sp)
        Box(Modifier.padding(vertical = 10.dp).width(4.dp).height(38.dp).clip(CircleShape)
            .background(Brush.verticalGradient(listOf(K.accentHi, K.accentDeep))))
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f).padding(vertical = 10.dp)) {
            Text(a.clientName, color = K.text, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
            val info = listOf(a.services.joinToString(", "), Phone.pretty(a.phone), a.note).filter { it.isNotBlank() }
            if (info.isNotEmpty()) Text(info.joinToString(" · "), color = K.text2, fontSize = 13.sp,
                maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
        if (a.price > 0) Text(Fmt.money(a.price), color = K.ink, fontFamily = FontFamily.Monospace, fontSize = 14.sp)
        Icon(Icons.AutoMirrored.Outlined.KeyboardArrowRight, null, tint = K.muted.copy(alpha = .6f))
        Spacer(Modifier.width(10.dp))
    }
}

@Composable
fun Avatar(name: String) {
    val initials = name.split(" ").filter { it.isNotBlank() }.take(2).joinToString("") { it.take(1) }.uppercase(TR)
    Box(Modifier.size(40.dp).clip(CircleShape).background(K.drop), contentAlignment = Alignment.Center) {
        Text(initials.ifEmpty { "#" }, color = Color.White, fontFamily = K.display, fontWeight = FontWeight.SemiBold, fontSize = 15.sp)
    }
}
