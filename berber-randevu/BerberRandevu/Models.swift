import Foundation
import SwiftUI

struct Client: Identifiable, Codable, Hashable {
    var id = UUID()
    var name: String
    var phone: String
    var lastUsed: Date = Date()
}

struct Service: Identifiable, Codable, Hashable {
    var id = UUID()
    var name: String
    var price: Int   // TL
}

struct Appointment: Identifiable, Codable, Hashable {
    var id = UUID()
    var start: Date
    var clientName: String
    var phone: String
    var note: String = ""
    var services: [String] = []
    var price: Int = 0          // tahmini ücret (TL)
}

struct Settings: Codable, Equatable {
    var openMinutes: Int = 9 * 60      // ilk randevu 09:00
    var closeMinutes: Int = 21 * 60    // son randevu bu saatten önce biter
    var slotLength: Int = 30           // kaç dakikada bir müşteri
    var reminderMinutes: Int = 30      // randevudan kaç dk önce bildirim (0 = kapalı)
    var services: [Service] = [
        Service(name: "Saç kesimi", price: 300),
        Service(name: "Sakal", price: 150),
        Service(name: "Saç + Sakal", price: 400),
        Service(name: "Yıkama / Fön", price: 100),
        Service(name: "Çocuk tıraşı", price: 200),
    ]
}

private struct SaveFile: Codable {
    var appointments: [Appointment]
    var clients: [Client]
    var settings: Settings
}

enum Phone {
    /// Sadece rakamlar.
    static func digits(_ s: String) -> String { s.filter(\.isNumber) }

    /// Karşılaştırma anahtarı: son 10 hane (Türkiye: 5XXXXXXXXX).
    static func key(_ s: String) -> String { String(digits(s).suffix(10)) }

    /// WhatsApp için uluslararası biçim (90XXXXXXXXXX).
    static func international(_ s: String) -> String {
        let d = digits(s)
        if d.count == 10 { return "90" + d }
        if d.count == 11, d.hasPrefix("0") { return "9" + d }
        return d
    }

    /// 0532 123 45 67 biçiminde göster.
    static func pretty(_ s: String) -> String {
        let k = key(s)
        guard k.count == 10 else { return s }
        let c = Array(k)
        return "0\(String(c[0..<3])) \(String(c[3..<6])) \(String(c[6..<8])) \(String(c[8..<10]))"
    }
}

@MainActor
final class Store: ObservableObject {
    @Published var appointments: [Appointment] = [] { didSet { save(); syncReminders() } }
    @Published var clients: [Client] = [] { didSet { save() } }
    @Published var settings = Settings() {
        didSet {
            save()
            if settings.reminderMinutes != oldValue.reminderMinutes { syncReminders() }
        }
    }

    private var loading = false
    private let url: URL = {
        let dir = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]
        return dir.appendingPathComponent("randevular.json")
    }()

    let calendar: Calendar = {
        var c = Calendar(identifier: .gregorian)
        c.locale = Locale(identifier: "tr_TR")
        c.firstWeekday = 2
        return c
    }()

    init() {
        load()
        syncReminders()
    }

    func syncReminders() {
        guard !loading else { return }
        Notifier.resync(appointments, minutesBefore: settings.reminderMinutes)
    }

    // MARK: Kayıt

    private func load() {
        loading = true
        defer { loading = false }
        guard let data = try? Data(contentsOf: url),
              let file = try? JSONDecoder().decode(SaveFile.self, from: data) else { return }
        appointments = file.appointments
        clients = file.clients
        settings = file.settings
    }

    private func save() {
        guard !loading else { return }
        let file = SaveFile(appointments: appointments, clients: clients, settings: settings)
        if let data = try? JSONEncoder().encode(file) {
            try? data.write(to: url, options: .atomic)
        }
    }

    // MARK: Günler ve saatler

    func appointments(on day: Date) -> [Appointment] {
        appointments.filter { calendar.isDate($0.start, inSameDayAs: day) }
            .sorted { $0.start < $1.start }
    }

    func revenue(on day: Date) -> Int {
        appointments(on: day).reduce(0) { $0 + $1.price }
    }

    func count(on day: Date) -> Int {
        appointments.reduce(0) { $0 + (calendar.isDate($1.start, inSameDayAs: day) ? 1 : 0) }
    }

    /// O günün saat kutucukları: çalışma saatleri + bu aralığa düşmeyen mevcut randevular.
    func slots(for day: Date) -> [Date] {
        let base = calendar.startOfDay(for: day)
        var times: [Date] = []
        var m = settings.openMinutes
        let step = max(5, settings.slotLength)
        while m + step <= settings.closeMinutes {
            if let t = calendar.date(byAdding: .minute, value: m, to: base) { times.append(t) }
            m += step
        }
        for a in appointments(on: day) where !times.contains(where: { sameMinute($0, a.start) }) {
            times.append(a.start)
        }
        return times.sorted()
    }

    func sameMinute(_ a: Date, _ b: Date) -> Bool {
        calendar.compare(a, to: b, toGranularity: .minute) == .orderedSame
    }

    func appointment(at time: Date) -> Appointment? {
        appointments.first { sameMinute($0.start, time) }
    }

    // MARK: Değişiklikler

    func book(at time: Date, name: String, phone: String, services: [Service] = []) {
        let name = name.trimmingCharacters(in: .whitespacesAndNewlines)
        let phone = phone.trimmingCharacters(in: .whitespacesAndNewlines)
        appointments.append(Appointment(start: time,
                                        clientName: name.isEmpty ? Phone.pretty(phone) : name,
                                        phone: phone,
                                        services: services.map(\.name),
                                        price: services.reduce(0) { $0 + $1.price }))
        rememberClient(name: name, phone: phone)
    }

    func rememberClient(name: String, phone: String) {
        let k = Phone.key(phone)
        if !k.isEmpty, let i = clients.firstIndex(where: { Phone.key($0.phone) == k }) {
            clients[i].lastUsed = Date()
            if !name.isEmpty { clients[i].name = name }
        } else if let i = clients.firstIndex(where: { !name.isEmpty && $0.name == name && Phone.key($0.phone).isEmpty }) {
            clients[i].lastUsed = Date()
            clients[i].phone = phone
        } else if !(name.isEmpty && phone.isEmpty) {
            clients.append(Client(name: name.isEmpty ? Phone.pretty(phone) : name, phone: phone))
        }
    }

    func update(_ a: Appointment) {
        if let i = appointments.firstIndex(where: { $0.id == a.id }) { appointments[i] = a }
    }

    func delete(_ a: Appointment) {
        appointments.removeAll { $0.id == a.id }
    }

    func client(forPhone phone: String) -> Client? {
        let k = Phone.key(phone)
        guard !k.isEmpty else { return nil }
        return clients.first { Phone.key($0.phone) == k }
    }

    func visitCount(_ c: Client) -> Int {
        let k = Phone.key(c.phone)
        return appointments.filter {
            k.isEmpty ? $0.clientName == c.name : Phone.key($0.phone) == k
        }.count
    }

    var recentClients: [Client] { clients.sorted { $0.lastUsed > $1.lastUsed } }
}

enum Fmt {
    static let tr = Locale(identifier: "tr_TR")
    static func f(_ pattern: String) -> DateFormatter {
        let f = DateFormatter()
        f.locale = tr
        f.setLocalizedDateFormatFromTemplate(pattern)
        return f
    }
    static let time = f("HH:mm")
    static let dayTitle = f("d MMMM EEEE")
    static let weekdayShort = f("EEE")
    static let dayNumber = f("d")
    static let month = f("MMM")
}

enum Money {
    static func tl(_ v: Int) -> String {
        let f = NumberFormatter()
        f.locale = Fmt.tr
        f.numberStyle = .decimal
        return "\(f.string(from: NSNumber(value: v)) ?? "\(v)") ₺"
    }
}

enum Links {
    static func call(_ phone: String) -> URL? { URL(string: "tel:\(Phone.digits(phone))") }
    static func sms(_ phone: String, _ text: String) -> URL? {
        let t = text.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        return URL(string: "sms:\(Phone.digits(phone))&body=\(t)")
    }
    static func whatsapp(_ phone: String, _ text: String) -> URL? {
        let t = text.addingPercentEncoding(withAllowedCharacters: .urlQueryAllowed) ?? ""
        return URL(string: "https://wa.me/\(Phone.international(phone))?text=\(t)")
    }
    static func reminder(_ a: Appointment) -> String {
        "Merhaba \(a.clientName), \(Fmt.dayTitle.string(from: a.start)) saat \(Fmt.time.string(from: a.start)) randevunuzu hatırlatırız. 💈"
    }
}

// Eski kayıt dosyalarında olmayan alanlar varsayılan değerle okunur.
extension Appointment {
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decodeIfPresent(UUID.self, forKey: .id) ?? UUID()
        start = try c.decode(Date.self, forKey: .start)
        clientName = try c.decodeIfPresent(String.self, forKey: .clientName) ?? ""
        phone = try c.decodeIfPresent(String.self, forKey: .phone) ?? ""
        note = try c.decodeIfPresent(String.self, forKey: .note) ?? ""
        services = try c.decodeIfPresent([String].self, forKey: .services) ?? []
        price = try c.decodeIfPresent(Int.self, forKey: .price) ?? 0
    }
}

extension Settings {
    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        let d = Settings()
        openMinutes = try c.decodeIfPresent(Int.self, forKey: .openMinutes) ?? d.openMinutes
        closeMinutes = try c.decodeIfPresent(Int.self, forKey: .closeMinutes) ?? d.closeMinutes
        slotLength = try c.decodeIfPresent(Int.self, forKey: .slotLength) ?? d.slotLength
        services = try c.decodeIfPresent([Service].self, forKey: .services) ?? d.services
        reminderMinutes = try c.decodeIfPresent(Int.self, forKey: .reminderMinutes) ?? d.reminderMinutes
    }
}
