import Foundation
import UserNotifications
import UIKit

/// Randevu hatırlatmalarını yerel bildirim olarak planlar.
enum Notifier {
    private static let center = UNUserNotificationCenter.current()
    private static let prefix = "randevu-"
    private static var pending: Task<Void, Never>?

    /// Uygulama açıkken de bildirim gösterilsin.
    static func setUp() { center.delegate = ForegroundDelegate.shared }

    static func authorizationStatus() async -> UNAuthorizationStatus {
        await center.notificationSettings().authorizationStatus
    }

    /// Randevular veya ayarlar değişince çağrılır; art arda gelen çağrıları birleştirir.
    @MainActor
    static func resync(_ appointments: [Appointment], minutesBefore: Int) {
        pending?.cancel()
        pending = Task {
            try? await Task.sleep(nanoseconds: 400_000_000)
            guard !Task.isCancelled else { return }
            await schedule(appointments, minutesBefore: minutesBefore)
        }
    }

    private static func schedule(_ appointments: [Appointment], minutesBefore: Int) async {
        let old = await center.pendingNotificationRequests()
            .map(\.identifier).filter { $0.hasPrefix(prefix) }
        center.removePendingNotificationRequests(withIdentifiers: old)
        guard minutesBefore > 0 else { return }

        let now = Date()
        let upcoming = appointments
            .map { ($0, $0.start.addingTimeInterval(TimeInterval(-minutesBefore * 60))) }
            .filter { $0.1 > now }
            .sorted { $0.1 < $1.1 }
            .prefix(60)   // iOS en fazla 64 bekleyen bildirime izin verir
        guard !upcoming.isEmpty else { return }

        let granted = (try? await center.requestAuthorization(options: [.alert, .sound, .badge])) ?? false
        guard granted else { return }

        let cal = Calendar.current
        for (a, fire) in upcoming {
            let content = UNMutableNotificationContent()
            content.title = "💈 \(Fmt.time.string(from: a.start)) · \(a.clientName)"
            var parts = ["\(beforeText(minutesBefore)) randevu"]
            if !a.services.isEmpty { parts.append(a.services.joined(separator: ", ")) }
            if a.price > 0 { parts.append(Money.tl(a.price)) }
            if !a.note.isEmpty { parts.append(a.note) }
            content.body = parts.joined(separator: " · ")
            content.sound = .default

            let comps = cal.dateComponents([.year, .month, .day, .hour, .minute], from: fire)
            let trigger = UNCalendarNotificationTrigger(dateMatching: comps, repeats: false)
            try? await center.add(UNNotificationRequest(identifier: prefix + a.id.uuidString,
                                                        content: content, trigger: trigger))
        }
    }

    static func beforeText(_ m: Int) -> String {
        if m % 60 == 0 { return "\(m / 60) saat sonra" }
        return "\(m) dk sonra"
    }

    static func label(_ m: Int) -> String {
        if m == 0 { return "Kapalı" }
        if m % 60 == 0 { return "\(m / 60) saat önce" }
        return "\(m) dk önce"
    }

    private final class ForegroundDelegate: NSObject, UNUserNotificationCenterDelegate {
        static let shared = ForegroundDelegate()
        func userNotificationCenter(_ center: UNUserNotificationCenter,
                                    willPresent notification: UNNotification,
                                    withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
            completionHandler([.banner, .list, .sound])
        }
    }
}
