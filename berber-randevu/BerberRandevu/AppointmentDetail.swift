import SwiftUI

struct AppointmentDetail: View {
    @EnvironmentObject var store: Store
    @Environment(\.dismiss) private var dismiss
    @Environment(\.openURL) private var openURL
    @State var appointment: Appointment
    @State private var confirmDelete = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    HStack(spacing: 14) {
                        ClientRow(client: Client(name: appointment.clientName, phone: appointment.phone))
                        Spacer()
                    }
                    if !appointment.phone.isEmpty {
                        HStack(spacing: 10) {
                            action("Ara", "phone.fill", .green) { Links.call(appointment.phone) }
                            action("WhatsApp", "message.fill", .teal) {
                                Links.whatsapp(appointment.phone, Links.reminder(appointment))
                            }
                            action("SMS", "text.bubble.fill", .blue) {
                                Links.sms(appointment.phone, Links.reminder(appointment))
                            }
                        }
                        .listRowInsets(EdgeInsets(top: 8, leading: 12, bottom: 8, trailing: 12))
                    }
                }

                Section("Müşteri") {
                    TextField("Ad Soyad", text: $appointment.clientName)
                    TextField("Telefon", text: $appointment.phone).keyboardType(.phonePad)
                }

                Section("Zaman") {
                    DatePicker("Gün ve saat", selection: $appointment.start)
                }

                if !store.settings.services.isEmpty {
                    Section {
                        ServiceChips(services: store.settings.services, selected: Binding(
                            get: {
                                Set(store.settings.services.filter { appointment.services.contains($0.name) }.map(\.id))
                            },
                            set: { ids in
                                let chosen = store.settings.services.filter { ids.contains($0.id) }
                                appointment.services = chosen.map(\.name)
                                appointment.price = chosen.reduce(0) { $0 + $1.price }
                            }))
                        .listRowInsets(EdgeInsets(top: 10, leading: 12, bottom: 10, trailing: 12))
                        HStack {
                            Text("Ücret")
                            Spacer()
                            TextField("0", value: $appointment.price, format: .number)
                                .keyboardType(.numberPad)
                                .multilineTextAlignment(.trailing)
                                .frame(width: 90)
                            Text("₺")
                        }
                    } header: {
                        Text("İstek ve fiyat")
                    } footer: {
                        Text("Hizmet seçince ücret otomatik hesaplanır; isterseniz elle değiştirebilirsiniz.")
                    }
                }

                Section("Not") {
                    TextField("Örn. kısa kesim, 3 numara", text: $appointment.note, axis: .vertical)
                        .lineLimit(1...4)
                }

                Section {
                    Button("Randevuyu sil", role: .destructive) { confirmDelete = true }
                }
            }
            .navigationTitle(Fmt.time.string(from: appointment.start))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Vazgeç") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Kaydet") {
                        store.update(appointment)
                        store.rememberClient(name: appointment.clientName, phone: appointment.phone)
                        dismiss()
                    }
                }
            }
            .confirmationDialog("Randevu silinsin mi?", isPresented: $confirmDelete, titleVisibility: .visible) {
                Button("Sil", role: .destructive) {
                    store.delete(appointment)
                    dismiss()
                }
            }
        }
    }

    private func action(_ title: String, _ icon: String, _ color: Color, _ url: @escaping () -> URL?) -> some View {
        Button {
            if let u = url() { openURL(u) }
        } label: {
            VStack(spacing: 4) {
                Image(systemName: icon).font(.title3)
                Text(title).font(.caption.weight(.medium))
            }
            .frame(maxWidth: .infinity)
            .padding(.vertical, 10)
            .foregroundStyle(.white)
            .background(RoundedRectangle(cornerRadius: 12).fill(color))
        }
        .buttonStyle(.plain)
    }
}
