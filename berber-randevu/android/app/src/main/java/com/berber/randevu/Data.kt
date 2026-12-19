package com.berber.randevu

import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.text.NumberFormat
import java.time.LocalDate
import java.time.LocalDateTime
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.util.Locale
import java.util.UUID

val TR: Locale = Locale("tr", "TR")

data class Service(val id: String = UUID.randomUUID().toString(), val name: String, val price: Int)

data class Appointment(
    val id: String = UUID.randomUUID().toString(),
    val start: LocalDateTime,
    val clientName: String,
    val phone: String,
    val note: String = "",
    val services: List<String> = emptyList(),
    val price: Int = 0,
)

data class Client(
    val id: String = UUID.randomUUID().toString(),
    val name: String,
    val phone: String,
    val lastUsed: Long = System.currentTimeMillis(),
)

data class Settings(
    val openMinutes: Int = 9 * 60,     // ilk randevu
    val closeMinutes: Int = 21 * 60,   // son randevu bu saatte biter
    val slotLength: Int = 30,          // kaç dakikada bir müşteri
    val reminderMinutes: Int = 30,     // 0 = kapalı
    val services: List<Service> = listOf(
        Service(name = "Saç kesimi", price = 300),
        Service(name = "Sakal", price = 150),
        Service(name = "Saç + Sakal", price = 400),
        Service(name = "Yıkama / Fön", price = 100),
        Service(name = "Çocuk tıraşı", price = 200),
    ),
)

object Phone {
    fun digits(s: String) = s.filter { it.isDigit() }
    fun key(s: String) = digits(s).takeLast(10)
    fun international(s: String): String {
        val d = digits(s)
        return when {
            d.length == 10 -> "90$d"
            d.length == 11 && d.startsWith("0") -> "9$d"
            else -> d
        }
    }
    fun pretty(s: String): String {
        val k = key(s)
        if (k.length != 10) return s
        return "0${k.substring(0, 3)} ${k.substring(3, 6)} ${k.substring(6, 8)} ${k.substring(8, 10)}"
    }
}

object Fmt {
    val time: DateTimeFormatter = DateTimeFormatter.ofPattern("HH:mm", TR)
    val dayTitle: DateTimeFormatter = DateTimeFormatter.ofPattern("d MMMM EEEE", TR)
    val weekdayShort: DateTimeFormatter = DateTimeFormatter.ofPattern("EEE", TR)
    fun money(v: Int): String = NumberFormat.getIntegerInstance(TR).format(v) + " ₺"
    fun minutes(m: Int): String = "%02d:%02d".format(m / 60, m % 60)
    fun reminderLabel(m: Int) = when {
        m == 0 -> "Kapalı"
        m % 60 == 0 -> "${m / 60} saat önce"
        else -> "$m dk önce"
    }
}

/** Uygulamanın tüm verisi; telefonda JSON dosyasında saklanır. */
object Repo {
    private lateinit var file: File
    private lateinit var appContext: Context
    private var ready = false

    var appointments by mutableStateOf(listOf<Appointment>()); private set
    var clients by mutableStateOf(listOf<Client>()); private set
    var settings by mutableStateOf(Settings()); private set

    fun init(context: Context) {
        if (ready) return
        appContext = context.applicationContext
        file = File(appContext.filesDir, "randevular.json")
        load()
        ready = true
    }

    // ---- Sorgular

    fun appointmentsOn(day: LocalDate) =
        appointments.filter { it.start.toLocalDate() == day }.sortedBy { it.start }

    fun countOn(day: LocalDate) = appointments.count { it.start.toLocalDate() == day }
    fun revenueOn(day: LocalDate) = appointmentsOn(day).sumOf { it.price }

    /** Çalışma saatlerine göre kutucuklar + saat dışına düşen mevcut randevular. */
    fun slots(day: LocalDate): List<LocalDateTime> {
        val step = settings.slotLength.coerceAtLeast(5)
        val times = mutableListOf<LocalDateTime>()
        var m = settings.openMinutes
        while (m + step <= settings.closeMinutes) {
            times += day.atTime(LocalTime.of(m / 60, m % 60))
            m += step
        }
        appointmentsOn(day).forEach { a -> if (times.none { it == a.start }) times += a.start }
        return times.sorted()
    }

    fun appointmentAt(t: LocalDateTime) = appointments.firstOrNull { it.start == t }

    fun clientForPhone(phone: String): Client? {
        val k = Phone.key(phone)
        if (k.isEmpty()) return null
        return clients.firstOrNull { Phone.key(it.phone) == k }
    }

    fun visitCount(c: Client): Int {
        val k = Phone.key(c.phone)
        return appointments.count { if (k.isEmpty()) it.clientName == c.name else Phone.key(it.phone) == k }
    }

    val recentClients get() = clients.sortedByDescending { it.lastUsed }

    // ---- Değişiklikler

    fun book(time: LocalDateTime, name: String, phone: String, services: List<Service>) {
        val n = name.trim()
        val p = phone.trim()
        appointments = appointments + Appointment(
            start = time,
            clientName = n.ifEmpty { Phone.pretty(p) },
            phone = p,
            services = services.map { it.name },
            price = services.sumOf { it.price },
        )
        rememberClient(n, p)
        changed(reminders = true)
    }

    fun update(a: Appointment) {
        appointments = appointments.map { if (it.id == a.id) a else it }
        rememberClient(a.clientName, a.phone)
        changed(reminders = true)
    }

    fun delete(a: Appointment) {
        appointments = appointments.filterNot { it.id == a.id }
        changed(reminders = true)
    }

    fun deleteClient(c: Client) {
        clients = clients.filterNot { it.id == c.id }
        changed()
    }

    fun updateSettings(transform: (Settings) -> Settings) {
        val old = settings
        settings = transform(settings)
        changed(reminders = old.reminderMinutes != settings.reminderMinutes)
    }

    private fun rememberClient(name: String, phone: String) {
        val k = Phone.key(phone)
        val now = System.currentTimeMillis()
        val i = if (k.isNotEmpty()) clients.indexOfFirst { Phone.key(it.phone) == k }
                else clients.indexOfFirst { name.isNotEmpty() && it.name == name }
        clients = if (i >= 0) {
            clients.toMutableList().also {
                val c = it[i]
                it[i] = c.copy(name = name.ifEmpty { c.name }, phone = phone.ifEmpty { c.phone }, lastUsed = now)
            }
        } else if (name.isNotEmpty() || phone.isNotEmpty()) {
            clients + Client(name = name.ifEmpty { Phone.pretty(phone) }, phone = phone)
        } else clients
    }

    private fun changed(reminders: Boolean = false) {
        save()
        if (reminders) Reminders.resync(appContext)
    }

    // ---- Kayıt

    private fun save() {
        val root = JSONObject()
        root.put("appointments", JSONArray().apply {
            appointments.forEach { a ->
                put(JSONObject()
                    .put("id", a.id).put("start", a.start.toString())
                    .put("clientName", a.clientName).put("phone", a.phone).put("note", a.note)
                    .put("services", JSONArray(a.services)).put("price", a.price))
            }
        })
        root.put("clients", JSONArray().apply {
            clients.forEach { c ->
                put(JSONObject().put("id", c.id).put("name", c.name).put("phone", c.phone).put("lastUsed", c.lastUsed))
            }
        })
        val s = settings
        root.put("settings", JSONObject()
            .put("openMinutes", s.openMinutes).put("closeMinutes", s.closeMinutes)
            .put("slotLength", s.slotLength).put("reminderMinutes", s.reminderMinutes)
            .put("services", JSONArray().apply {
                s.services.forEach { put(JSONObject().put("id", it.id).put("name", it.name).put("price", it.price)) }
            }))
        val tmp = File(file.parentFile, file.name + ".tmp")
        tmp.writeText(root.toString())
        tmp.renameTo(file)
    }

    private fun load() {
        if (!file.exists()) return
        try {
            val root = JSONObject(file.readText())
            root.optJSONArray("appointments")?.let { arr ->
                appointments = (0 until arr.length()).map { i ->
                    val o = arr.getJSONObject(i)
                    val sv = o.optJSONArray("services")
                    Appointment(
                        id = o.optString("id", UUID.randomUUID().toString()),
                        start = LocalDateTime.parse(o.getString("start")),
                        clientName = o.optString("clientName"),
                        phone = o.optString("phone"),
                        note = o.optString("note"),
                        services = if (sv == null) emptyList() else (0 until sv.length()).map { sv.getString(it) },
                        price = o.optInt("price"),
                    )
                }
            }
            root.optJSONArray("clients")?.let { arr ->
                clients = (0 until arr.length()).map { i ->
                    val o = arr.getJSONObject(i)
                    Client(o.optString("id"), o.optString("name"), o.optString("phone"), o.optLong("lastUsed"))
                }
            }
            root.optJSONObject("settings")?.let { o ->
                val d = Settings()
                val sv = o.optJSONArray("services")
                settings = Settings(
                    openMinutes = o.optInt("openMinutes", d.openMinutes),
                    closeMinutes = o.optInt("closeMinutes", d.closeMinutes),
                    slotLength = o.optInt("slotLength", d.slotLength),
                    reminderMinutes = o.optInt("reminderMinutes", d.reminderMinutes),
                    services = if (sv == null) d.services else (0 until sv.length()).map {
                        val x = sv.getJSONObject(it)
                        Service(x.optString("id"), x.optString("name"), x.optInt("price"))
                    },
                )
            }
        } catch (_: Exception) {
            // Bozuk dosya: varsayılanlarla devam et.
        }
    }
}
