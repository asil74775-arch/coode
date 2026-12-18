import SwiftUI

struct SettingsView: View {
    @EnvironmentObject var store: Store
    @State private var newServiceName = ""
    @State private var newServicePrice: Int?

    @Environment(\.openURL) private var openURL
    @Environment(\.scenePhase) private var scenePhase
    @State private var notificationsDenied = false

    private let lengths = [10, 15, 20, 30, 40, 45, 60, 90]
    private let reminderOptions = [0, 5, 10, 15, 30, 45, 60, 120]

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    DatePicker("İlk randevu", selection: minutesBinding(\.openMinutes),
                               displayedComponents: .hourAndMinute)
                    DatePicker("Son randevu biter", selection: minutesBinding(\.closeMinutes),
                               displayedComponents: .hourAndMinute)
                    Picker("Kaç dakikada bir müşteri", selection: $store.settings.slotLength) {
                        ForEach(lengths, id: \.self) { Text("\($0) dk").tag($0) }
                    }
                } header: {
                    Text("Çalışma saatleri")
                } footer: {
                    Text(summary)
                }

                Section {
                    Picker("Randevudan", selection: $store.settings.reminderMinutes) {
                        ForEach(reminderOptions, id: \.self) { Text(Notifier.label($0)).tag($0) }
                    }
                    if notificationsDenied && store.settings.reminderMinutes > 0 {
                        Button {
                            if let u = URL(string: UIApplication.openSettingsURLString) { openURL(u) }
                        } label: {
                            Label("Bildirimler kapalı — açmak için dokunun", systemImage: "bell.slash")
                                .foregroundStyle(.red)
                        }
                    }
                } header: {
                    Text("Hatırlatma bildirimi")
                } footer: {
                    Text("Her randevudan önce telefona bildirim gelir: saat, müşteri, istek ve ücret.")
                }

                Section {
                    ForEach($store.settings.services) { $s in
                        HStack {
                            TextField("Hizmet", text: $s.name)
                            TextField("Fiyat", value: $s.price, format: .number)
                                .keyboardType(.numberPad)
                                .multilineTextAlignment(.trailing)
                                .frame(width: 80)
                            Text("₺").foregroundStyle(.secondary)
                        }
                    }
                    .onDelete { store.settings.services.remove(atOffsets: $0) }
                    .onMove { store.settings.services.move(fromOffsets: $0, toOffset: $1) }

                    HStack {
                        TextField("Yeni hizmet", text: $newServiceName)
                        TextField("Fiyat", value: $newServicePrice, format: .number)
                            .keyboardType(.numberPad)
                            .multilineTextAlignment(.trailing)
                            .frame(width: 80)
                        Button {
                            let name = newServiceName.trimmingCharacters(in: .whitespaces)
                            store.settings.services.append(Service(name: name, price: newServicePrice ?? 0))
                            newServiceName = ""
                            newServicePrice = nil
                        } label: {
                            Image(systemName: "plus.circle.fill").font(.title3)
                        }
                        .buttonStyle(.borderless)
                        .disabled(newServiceName.trimmingCharacters(in: .whitespaces).isEmpty)
                    }
                } header: {
                    Text("Hizmetler ve fiyatlar")
                } footer: {
                    Text("Randevu eklerken müşterinin isteğini seçersiniz; tahmini ücret bu fiyatlardan hesaplanır. Silmek için sola kaydırın.")
                }
            }
            .navigationTitle("Ayarlar")
            .toolbar { EditButton() }
            .task { await refreshPermission() }
            .onChange(of: scenePhase) { _ in Task { await refreshPermission() } }
            .onChange(of: store.settings.reminderMinutes) { _ in
                Task {
                    try? await Task.sleep(nanoseconds: 1_500_000_000)
                    await refreshPermission()
                }
            }
        }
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
