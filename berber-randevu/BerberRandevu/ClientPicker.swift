import SwiftUI
import Contacts
import ContactsUI

/// Boş bir saate tıklanınca açılan müşteri seçme ekranı.
struct ClientPicker: View {
    let time: Date
    @EnvironmentObject var store: Store
    @Environment(\.dismiss) private var dismiss

    @State private var search = ""
    @State private var newName = ""
    @State private var newPhone = ""
    @State private var pasteInfo: String?
    @State private var selectedServices: Set<UUID> = []
    @FocusState private var nameFocused: Bool

    var body: some View {
        NavigationStack {
            List {
                if !store.settings.services.isEmpty {
                    Section {
                        ServiceChips(services: store.settings.services, selected: $selectedServices)
                            .listRowInsets(EdgeInsets(top: 10, leading: 12, bottom: 10, trailing: 12))
                    } header: {
                        Text("İstek")
                    } footer: {
                        Text("Tahmini ücret: \(Money.tl(chosenServices.reduce(0) { $0 + $1.price }))")
                            .font(.footnote.weight(.semibold))
                    }
                }

                Section {
                    Button {
                        ContactPickerPresenter.present { name, phone in
                            book(name: name, phone: phone)
                        }
                    } label: {
                        Label("Rehberden seç", systemImage: "person.crop.circle.badge.plus")
                    }

                    PasteButton(payloadType: String.self) { strings in
                        guard let text = strings.first else { return }
                        Task { @MainActor in handlePaste(text) }
                    }
                    .labelStyle(.titleAndIcon)
                    .buttonBorderShape(.capsule)
                } header: {
                    Text("Hızlı ekle")
                } footer: {
                    Text("Son arayanı eklemek için: Telefon › Son Aramalar › numaranın yanındaki ⓘ › numaraya basılı tutun › Kopyala. Sonra buraya dönüp Yapıştır'a dokunun.")
                }

                Section("Yeni müşteri") {
                    TextField("Ad Soyad", text: $newName)
                        .textContentType(.name)
                        .focused($nameFocused)
                    TextField("Telefon", text: $newPhone)
                        .keyboardType(.phonePad)
                        .textContentType(.telephoneNumber)
                    if let pasteInfo {
                        Text(pasteInfo).font(.caption).foregroundStyle(.secondary)
                    }
                    Button {
                        book(name: newName, phone: newPhone)
                    } label: {
                        Label("Randevuyu kaydet", systemImage: "checkmark.circle.fill")
                            .font(.body.weight(.semibold))
                    }
                    .disabled(newName.trimmingCharacters(in: .whitespaces).isEmpty
                              && Phone.digits(newPhone).isEmpty)
                }

                if !filteredClients.isEmpty {
                    Section("Son müşteriler") {
                        ForEach(filteredClients) { c in
                            Button { book(name: c.name, phone: c.phone) } label: {
                                ClientRow(client: c)
                            }
                        }
                    }
                }
            }
            .searchable(text: $search, placement: .navigationBarDrawer(displayMode: .always),
                        prompt: "Müşteri ara")
            .navigationTitle("\(Fmt.time.string(from: time)) · \(Fmt.dayTitle.string(from: time))")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Vazgeç") { dismiss() }
                }
            }
        }
    }

    private var filteredClients: [Client] {
        let all = store.recentClients
        let q = search.trimmingCharacters(in: .whitespaces)
        guard !q.isEmpty else { return Array(all.prefix(30)) }
        let qd = Phone.digits(q)
        return all.filter {
            $0.name.localizedCaseInsensitiveContains(q)
                || (!qd.isEmpty && Phone.digits($0.phone).contains(qd))
        }
    }

    private func book(name: String, phone: String) {
        store.book(at: time, name: name, phone: phone, services: chosenServices)
        dismiss()
    }

    private var chosenServices: [Service] {
        store.settings.services.filter { selectedServices.contains($0.id) }
    }

    private func handlePaste(_ text: String) {
        let digits = Phone.digits(text)
        guard digits.count >= 7 else {
            pasteInfo = "Panoda telefon numarası bulunamadı."
            return
        }
        newPhone = Phone.pretty(digits)
        if let c = store.client(forPhone: digits) {
            newName = c.name
            pasteInfo = "Kayıtlı müşteri bulundu."
            return
        }
        pasteInfo = nil
        ContactLookup.name(forPhone: digits) { name in
            if let name {
                newName = name
                pasteInfo = "Rehberde bulundu."
            } else {
                pasteInfo = "Yeni numara — adını yazın."
                nameFocused = true
            }
        }
    }
}

struct ClientRow: View {
    let client: Client
    var body: some View {
        HStack(spacing: 12) {
            Text(initials)
                .font(.subheadline.weight(.semibold))
                .foregroundStyle(.white)
                .frame(width: 36, height: 36)
                .background(Circle().fill(Color.accentColor.gradient))
            VStack(alignment: .leading, spacing: 2) {
                Text(client.name).foregroundStyle(.primary)
                if !client.phone.isEmpty {
                    Text(Phone.pretty(client.phone)).font(.caption).foregroundStyle(.secondary)
                }
            }
        }
    }
    private var initials: String {
        let parts = client.name.split(separator: " ").prefix(2)
        let s = parts.compactMap(\.first).map(String.init).joined()
        return s.isEmpty ? "#" : s.uppercased(with: Fmt.tr)
    }
}

/// Hizmetleri dokunarak seçilen etiketler halinde gösterir.
struct ServiceChips: View {
    let services: [Service]
    @Binding var selected: Set<UUID>

    var body: some View {
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 140), spacing: 8)], spacing: 8) {
            ForEach(services) { s in
                let on = selected.contains(s.id)
                Button {
                    if on { selected.remove(s.id) } else { selected.insert(s.id) }
                } label: {
                    VStack(spacing: 2) {
                        Text(s.name).font(.subheadline.weight(.medium)).lineLimit(1)
                        Text(Money.tl(s.price)).font(.caption)
                            .foregroundStyle(on ? Color.white.opacity(0.85) : Color.secondary)
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 8)
                    .foregroundStyle(on ? Color.white : Color.primary)
                    .background(RoundedRectangle(cornerRadius: 10)
                        .fill(on ? Color.accentColor : Color(.tertiarySystemFill)))
                }
                .buttonStyle(.plain)
            }
        }
    }
}

// MARK: - Rehber

/// Sistem rehber seçicisini açar. Bu seçici izin istemez; sadece seçilen kişi uygulamaya gelir.
enum ContactPickerPresenter {
    private static var delegate: Delegate?

    @MainActor
    static func present(onPick: @escaping (String, String) -> Void) {
        let picker = CNContactPickerViewController()
        picker.displayedPropertyKeys = [CNContactPhoneNumbersKey]
        picker.predicateForEnablingContact = NSPredicate(format: "phoneNumbers.@count > 0")
        // Tek numarası olan kişi doğrudan seçilir; birden fazlaysa numara seçtirilir.
        picker.predicateForSelectionOfContact = NSPredicate(format: "phoneNumbers.@count == 1")
        let d = Delegate(onPick: onPick)
        delegate = d
        picker.delegate = d
        topViewController()?.present(picker, animated: true)
    }

    private static func topViewController() -> UIViewController? {
        let scene = UIApplication.shared.connectedScenes
            .compactMap { $0 as? UIWindowScene }
            .first { $0.activationState == .foregroundActive }
            ?? UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.first
        var top = scene?.windows.first { $0.isKeyWindow }?.rootViewController
        while let presented = top?.presentedViewController { top = presented }
        return top
    }

    private final class Delegate: NSObject, CNContactPickerDelegate {
        let onPick: (String, String) -> Void
        init(onPick: @escaping (String, String) -> Void) { self.onPick = onPick }

        func contactPicker(_ picker: CNContactPickerViewController, didSelect contact: CNContact) {
            let phone = contact.phoneNumbers.first?.value.stringValue ?? ""
            finish(contact, phone)
        }

        func contactPicker(_ picker: CNContactPickerViewController, didSelect contactProperty: CNContactProperty) {
            let phone = (contactProperty.value as? CNPhoneNumber)?.stringValue ?? ""
            finish(contactProperty.contact, phone)
        }

        func contactPickerDidCancel(_ picker: CNContactPickerViewController) {
            ContactPickerPresenter.delegate = nil
        }

        private func finish(_ contact: CNContact, _ phone: String) {
            var name = CNContactFormatter.string(from: contact, style: .fullName) ?? ""
            if name.isEmpty { name = contact.organizationName }
            let cb = onPick
            DispatchQueue.main.async {
                cb(name, phone)
                ContactPickerPresenter.delegate = nil
            }
        }
    }
}

/// Yapıştırılan numaranın rehberdeki adını bulur (rehber izni ister).
enum ContactLookup {
    static func name(forPhone digits: String, completion: @escaping @MainActor (String?) -> Void) {
        let store = CNContactStore()
        store.requestAccess(for: .contacts) { granted, _ in
            var found: String?
            if granted {
                let keys = [CNContactFormatter.descriptorForRequiredKeys(for: .fullName),
                            CNContactPhoneNumbersKey as CNKeyDescriptor]
                let want = Phone.key(digits)
                // Önce sistemin numara eşleştirmesi, olmazsa son 10 haneye göre tarama.
                let pred = CNContact.predicateForContacts(matching: CNPhoneNumber(stringValue: digits))
                if let c = try? store.unifiedContacts(matching: pred, keysToFetch: keys).first {
                    found = CNContactFormatter.string(from: c, style: .fullName)
                } else {
                    let req = CNContactFetchRequest(keysToFetch: keys)
                    try? store.enumerateContacts(with: req) { c, stop in
                        if c.phoneNumbers.contains(where: { Phone.key($0.value.stringValue) == want }) {
                            found = CNContactFormatter.string(from: c, style: .fullName)
                            stop.pointee = true
                        }
                    }
                }
            }
            let result = found
            Task { @MainActor in completion(result) }
        }
    }
}
