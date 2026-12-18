package com.berber.randevu

import android.app.DatePickerDialog
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.outlined.AddCircleOutline
import androidx.compose.material.icons.outlined.CalendarMonth
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import java.time.LocalDate
import java.time.LocalDateTime

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DayScreen(modifier: Modifier = Modifier) {
    val today = LocalDate.now()
    var selected by rememberSaveable { mutableStateOf(today) }
    var booking by remember { mutableStateOf<LocalDateTime?>(null) }
    var detail by remember { mutableStateOf<Appointment?>(null) }
    val ctx = LocalContext.current

    Column(modifier.fillMaxSize()) {
        TopAppBar(
            title = {
                Text(selected.format(Fmt.dayTitle).replaceFirstChar { it.titlecase(TR) },
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            },
            actions = {
                if (selected != today) TextButton({ selected = today }) { Text("Bugün") }
                IconButton({
                    DatePickerDialog(ctx, { _, y, m, d -> selected = LocalDate.of(y, m + 1, d) },
                        selected.year, selected.monthValue - 1, selected.dayOfMonth).show()
                }) { Icon(Icons.Outlined.CalendarMonth, "Takvim") }
            },
            windowInsets = WindowInsets(0),
        )
        DateStrip(selected) { selected = it }
        HorizontalDivider()

        val slots = Repo.slots(selected)
        val booked = Repo.countOn(selected)
        val revenue = Repo.revenueOn(selected)
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp)) {
            Text("$booked randevu · ${(slots.size - booked).coerceAtLeast(0)} boş",
                style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.onSurfaceVariant)
            Spacer(Modifier.weight(1f))
            if (revenue > 0) Text("Tahmini: ${Fmt.money(revenue)}",
                style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
        }
        LazyColumn(
            contentPadding = PaddingValues(start = 12.dp, end = 12.dp, bottom = 16.dp),
            verticalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            items(slots, key = { it.toString() }) { t ->
                val a = Repo.appointmentAt(t)
                if (a == null) EmptySlot(t) { booking = t } else BookedSlot(a) { detail = a }
            }
        }
    }

    booking?.let { t -> BookingSheet(t) { booking = null } }
    detail?.let { a -> DetailSheet(a) { detail = null } }
}

@Composable
private fun DateStrip(selected: LocalDate, onSelect: (LocalDate) -> Unit) {
    val today = LocalDate.now()
    val center = if (kotlin.math.abs(selected.toEpochDay() - today.toEpochDay()) > 60) selected else today
    val days = remember(center) { (-30L..90L).map { center.plusDays(it) } }
    val state = rememberLazyListState(initialFirstVisibleItemIndex = (days.indexOf(selected) - 2).coerceAtLeast(0))
    LaunchedEffect(selected) {
        val i = days.indexOf(selected)
        if (i >= 0) state.animateScrollToItem((i - 2).coerceAtLeast(0))
    }
    LazyRow(state = state, contentPadding = PaddingValues(horizontal = 12.dp, vertical = 8.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        items(days, key = { it.toEpochDay() }) { d ->
            val sel = d == selected
            val isToday = d == today
            val count = Repo.countOn(d)
            val cs = MaterialTheme.colorScheme
            Surface(
                onClick = { onSelect(d) },
                shape = RoundedCornerShape(14.dp),
                color = if (sel) cs.primary else cs.surfaceVariant,
                contentColor = if (sel) cs.onPrimary else if (isToday) cs.primary else cs.onSurface,
                border = if (isToday && !sel) BorderStroke(1.5.dp, cs.primary) else null,
                modifier = Modifier.size(width = 52.dp, height = 72.dp),
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                    Text(d.format(Fmt.weekdayShort).uppercase(TR), style = MaterialTheme.typography.labelSmall,
                        fontWeight = FontWeight.SemiBold)
                    Text("${d.dayOfMonth}", style = MaterialTheme.typography.titleLarge, fontWeight = FontWeight.Bold)
                    Box(Modifier.size(6.dp).background(
                        if (count > 0) (if (sel) cs.onPrimary else cs.primary) else androidx.compose.ui.graphics.Color.Transparent,
                        CircleShape))
                }
            }
        }
    }
}

@Composable
private fun EmptySlot(t: LocalDateTime, onClick: () -> Unit) {
    Surface(onClick = onClick, shape = RoundedCornerShape(12.dp),
        color = MaterialTheme.colorScheme.surfaceContainerLow) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically) {
            Text(t.format(Fmt.time), Modifier.width(56.dp), color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.bodyLarge)
            Text("Boş", color = MaterialTheme.colorScheme.outline)
            Spacer(Modifier.weight(1f))
            Icon(Icons.Outlined.AddCircleOutline, "Ekle", tint = MaterialTheme.colorScheme.primary)
        }
    }
}

@Composable
private fun BookedSlot(a: Appointment, onClick: () -> Unit) {
    val cs = MaterialTheme.colorScheme
    Surface(onClick = onClick, shape = RoundedCornerShape(12.dp), color = cs.primaryContainer,
        contentColor = cs.onPrimaryContainer) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically) {
            Text(a.start.format(Fmt.time), Modifier.width(56.dp), fontWeight = FontWeight.Bold,
                style = MaterialTheme.typography.bodyLarge)
            Column(Modifier.weight(1f)) {
                Text(a.clientName, fontWeight = FontWeight.SemiBold, maxLines = 1, overflow = TextOverflow.Ellipsis)
                val info = listOf(a.services.joinToString(", "), Phone.pretty(a.phone), a.note).filter { it.isNotBlank() }
                if (info.isNotEmpty()) Text(info.joinToString(" · "), style = MaterialTheme.typography.bodySmall,
                    maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            if (a.price > 0) Text(Fmt.money(a.price), style = MaterialTheme.typography.labelLarge)
        }
    }
}

@Composable
fun Avatar(name: String) {
    val initials = name.split(" ").filter { it.isNotBlank() }.take(2).joinToString("") { it.take(1) }.uppercase(TR)
    Box(Modifier.size(40.dp).background(MaterialTheme.colorScheme.primary, CircleShape),
        contentAlignment = Alignment.Center) {
        Text(initials.ifEmpty { "#" }, color = MaterialTheme.colorScheme.onPrimary, fontWeight = FontWeight.SemiBold)
    }
}

@Composable
fun SectionTitle(text: String) {
    Text(text, style = MaterialTheme.typography.titleSmall, color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(top = 16.dp, bottom = 6.dp))
}

@Composable
fun ClickRow(onClick: () -> Unit, content: @Composable RowScope.() -> Unit) {
    Row(Modifier.fillMaxWidth().clip12().clickable(onClick = onClick).padding(vertical = 8.dp, horizontal = 4.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(12.dp),
        content = content)
}

private fun Modifier.clip12() = this.then(Modifier.clip(RoundedCornerShape(12.dp)))
