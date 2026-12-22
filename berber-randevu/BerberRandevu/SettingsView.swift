import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var store: Store
    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    @State private var newServiceName = ""
    @State private var newServicePrice = ""
    @State private var notificationsDenied = false

    var body: some View {
        let s = store.settings
        ScrollView {
            VStack(spacing: 8) {
                TopPill()
                Text("Ayarlar").font(K.display(30)).tracking(-0.6)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 4).padding(.top, 14).padding(.bottom, 4)

                VStack(alignment: .leading, spacing: 0) {
                    SecTitle("Çalışma saatleri")
                    timeRow("İlk randevu", \.openMinutes)
                    timeRow("Son randevu biter", \.closeMinutes)
                    Text("Kaç dakikada bir müşteri").font(K.body(16)).padding(.top, 10)
                    Text(summary).font(K.body(12.5)).foregroundStyle(K.muted).padding(.bottom, 8)
                    Seg(options: Array(Set([15, 20, 30, 45, 60, s.slotLength])).sorted(),
                        value: $store.settings.slotLength) { "\($0) dk" }

                    line
                    SecTitle("Hatırlatma")
                    Text("Randevudan önce bildirim").font(K.body(16)).padding(.bottom, 8)
                    Seg(options: Array(Set([0, 10, 15, 30, 60, s.reminderMinutes])).sorted(),
                        value: $store.settings.reminderMinutes) { $0 == 0 ? "Kapalı" : ($0 % 60 == 0 ? "\($0 / 60) sa" : "\($0) dk") }
                    if notificationsDenied && s.reminderMinutes > 0 {
                        GlassButton(title: "Bildirimler kapalı — aç", icon: "bell.slash", tint: K.danger) {
                            if let u = URL(string: UIApplication.openSettingsURLString) { openURL(u) }
                        }
                        .padding(.top, 10)
                    }
                    Text("Her randevudan önce telefona bildirim gelir: saat, müşteri, istek ve ücret.")
                        .font(K.body(12.5)).foregroundStyle(K.muted).padding(.top, 8)

                    line
                    SecTitle("Hizmetler ve fiyatlar")
                    ForEach($store.settings.services) { $sv in
                        HStack(spacing: 8) {
                            KField(placeholder: "Hizmet", text: $sv.name)
                            KField(placeholder: "0", text: Binding(
                                get: { sv.price > 0 ? String(sv.price) : "" },
                                set: { sv.price = Int(String(Phone.digits($0).prefix(6))) ?? 0 }),
                                keyboard: .numberPad, suffix: "₺", alignEnd: true)
                                .frame(width: 108)
                            GlassButton(icon: "trash", tint: K.danger) {
                                store.settings.services.removeAll { $0.id == sv.id }
                            }
                        }
                        .padding(.bottom, 8)
                    }
                    HStack(spacing: 8) {
                        KField(placeholder: "Yeni hizmet", text: $newServiceName)
                        KField(placeholder: "Fiyat", text: $newServicePrice, keyboard: .numberPad, suffix: "₺", alignEnd: true)
                            .frame(width: 108)
                        GlassButton(icon: "plus", tint: K.accent) {
                            let name = newServiceName.trimmingCharacters(in: .whitespaces)
                            guard !name.isEmpty else { return }
                            store.settings.services.append(Service(name: name, price: Int(Phone.digits(newServicePrice)) ?? 0))
                            newServiceName = ""; newServicePrice = ""
                        }
                    }
                    Text("Randevu eklerken müşterinin isteğini seçersiniz; tahmini ücret bu fiyatlardan hesaplanır.")
                        .font(K.body(12.5)).foregroundStyle(K.muted).padding(.top, 8)
                }
                .padding(.horizontal, 18).padding(.bottom, 18)
                .glass(radius: K.rLg)
            }
            .padding(.horizontal, 14)
            .padding(.top, 6)
            .padding(.bottom, 110)
        }
        .scrollIndicators(.hidden)
        .scrollDismissesKeyboard(.interactively)
        .task { await refreshPermission() }
        .onChange(of: scenePhase) { _ in Task { await refreshPermission() } }
        .onChange(of: store.settings.reminderMinutes) { _ in
            Task {
                try? await Task.sleep(nanoseconds: 1_500_000_000)
                await refreshPermission()
            }
        }
    }

    private var line: some View { Divider().overlay(K.line).padding(.top, 16) }

    private func timeRow(_ title: String, _ key: WritableKeyPath<Settings, Int>) -> some View {
        HStack {
            Text(title).font(K.body(16))
            Spacer()
            DatePicker(title, selection: minutesBinding(key), displayedComponents: .hourAndMinute)
                .labelsHidden()
        }
        .frame(minHeight: 52)
    }

    private func refreshPermission() async {
        notificationsDenied = await Notifier.authorizationStatus() == .denied
    }

    private var summary: String {
        let s = store.settings
        let count = s.closeMinutes > s.openMinutes ? (s.closeMinutes - s.openMinutes) / max(5, s.slotLength) : 0
        return "Günde \(count) randevu kutucuğu oluşur. Mevcut randevular saat değişse de silinmez."
    }

    /// Gün içindeki dakikayı (ör. 540 = 09:00) DatePicker'a bağlar.
    private func minutesBinding(_ key: WritableKeyPath<Settings, Int>) -> Binding<Date> {
        let cal = store.calendar
        let base = cal.startOfDay(for: Date())
        return Binding(
            get: { cal.date(byAdding: .minute, value: store.settings[keyPath: key], to: base) ?? base },
            set: { d in
                let c = cal.dateComponents([.hour, .minute], from: d)
                store.settings[keyPath: key] = (c.hour ?? 0) * 60 + (c.minute ?? 0)
            })
    }
}
