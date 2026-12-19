import SwiftUI

struct AppointmentDetail: View {
    @EnvironmentObject var store: Store
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    @State var appointment: Appointment
    @State private var confirmDelete = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 12) {
                    Avatar(name: appointment.clientName)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(appointment.clientName).font(K.display(21, bold: false)).lineLimit(1)
                        Text("\(Fmt.time.string(from: appointment.start)) · \(Fmt.dayTitle.string(from: appointment.start))"
                             + (appointment.price > 0 ? " · \(Money.tl(appointment.price))" : ""))
                            .font(K.body(14)).foregroundStyle(K.muted)
                    }
                    Spacer()
                    GlassButton(icon: "xmark") { dismiss() }
                }
                .padding(.top, 18)

                if !appointment.phone.isEmpty {
                    HStack(spacing: 8) {
                        GlassButton(title: "Ara", icon: "phone", expand: true) { open(Links.call(appointment.phone)) }
                        GlassButton(title: "WhatsApp", icon: "message", expand: true) {
                            open(Links.whatsapp(appointment.phone, Links.reminder(appointment)))
                        }
                        GlassButton(title: "SMS", icon: "text.bubble", expand: true) {
                            open(Links.sms(appointment.phone, Links.reminder(appointment)))
                        }
                    }
                    .padding(.top, 14)
                }
                Divider().overlay(K.line).padding(.top, 16)

                SecTitle("Müşteri")
                VStack(spacing: 8) {
                    KField(placeholder: "Ad Soyad", text: $appointment.clientName, icon: "person")
                    KField(placeholder: "Telefon", text: $appointment.phone, icon: "phone", keyboard: .phonePad)
                }
                Divider().overlay(K.line).padding(.top, 16)

                SecTitle("Zaman")
                DatePicker("Gün ve saat", selection: $appointment.start)
                    .font(K.body(16))
                    .padding(.horizontal, 16).frame(minHeight: 52)
                    .glass(.thin, radius: 26)
                Divider().overlay(K.line).padding(.top, 16)

                if !store.settings.services.isEmpty {
                    SecTitle("İstek ve fiyat")
                    ServiceChips(services: store.settings.services, selected: Binding(
                        get: { Set(store.settings.services.filter { appointment.services.contains($0.name) }.map(\.id)) },
                        set: { ids in
                            let chosen = store.settings.services.filter { ids.contains($0.id) }
                            appointment.services = chosen.map(\.name)
                            appointment.price = chosen.reduce(0) { $0 + $1.price }
                        }))
                    KField(placeholder: "Ücret", text: Binding(
                        get: { appointment.price > 0 ? String(appointment.price) : "" },
                        set: { appointment.price = Int(String(Phone.digits($0).prefix(6))) ?? 0 }),
                        icon: "turkishlirasign", keyboard: .numberPad, suffix: "₺", alignEnd: true)
                        .padding(.top, 10)
                    Text("Hizmet seçince otomatik hesaplanır; isterseniz elle değiştirebilirsiniz.")
                        .font(K.body(12.5)).foregroundStyle(K.muted).padding(.top, 6).padding(.leading, 6)
                    Divider().overlay(K.line).padding(.top, 16)
                }

                SecTitle("Not")
                KField(placeholder: "Örn. kısa kesim, 3 numara", text: $appointment.note, multiline: true)

                HStack(spacing: 8) {
                    DropButton(title: "Kaydet", icon: "checkmark") {
                        store.update(appointment)
                        store.rememberClient(name: appointment.clientName, phone: appointment.phone)
                        dismiss()
                    }
                    GlassButton(title: "Sil", icon: "trash", tint: K.danger) { confirmDelete = true }
                }
                .padding(.top, 20)
            }
            .padding(.horizontal, 18)
            .padding(.bottom, 30)
        }
        .scrollIndicators(.hidden)
        .scrollDismissesKeyboard(.interactively)
        .confirmationDialog("Randevu silinsin mi?", isPresented: $confirmDelete, titleVisibility: .visible) {
            Button("Sil", role: .destructive) {
                store.delete(appointment)
                dismiss()
            }
        }
    }

    private func open(_ url: URL?) { if let url { openURL(url) } }
}
