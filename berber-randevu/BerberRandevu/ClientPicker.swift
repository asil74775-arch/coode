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

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 0) {
                HStack {
                    Text("\(Fmt.time.string(from: time)) · \(Fmt.dayTitle.string(from: time).capitalizedFirst)")
                        .font(K.display(21, bold: false)).lineLimit(1).minimumScaleFactor(0.8)
                    Spacer()
                    GlassButton(icon: "xmark") { dismiss() }
                }
                .padding(.top, 18)

                if !store.settings.services.isEmpty {
                    SecTitle(text: "İstek") { Badge(text: Money.tl(chosenServices.reduce(0) { $0 + $1.price })) }
                    ServiceChips(services: store.settings.services, selected: $selectedServices)
                    Divider().overlay(K.line).padding(.top, 14)
                }

                SecTitle("Müşteri")
                VStack(spacing: 8) {
                    KField(placeholder: "Ad Soyad", text: $newName, icon: "person")
                    KField(placeholder: "Telefon", text: $newPhone, icon: "phone", keyboard: .phonePad)
                }
                if let pasteInfo {
                    Text(pasteInfo).font(K.body(13)).foregroundStyle(K.ink).padding(.top, 6).padding(.leading, 6)
                }
                HStack(spacing: 8) {
                    GlassButton(title: "Rehberden seç", icon: "person.crop.circle.badge.plus", expand: true) {
                        ContactPickerPresenter.present { name, phone in book(name: name, phone: phone) }
                    }
                    PasteButton(payloadType: String.self) { strings in
                        guard let text = strings.first else { return }
                        Task { @MainActor in handlePaste(text) }
                    }
                    .labelStyle(.titleAndIcon)
                    .buttonBorderShape(.capsule)
                    .tint(K.accent)
                }
                .padding(.top, 10)
                Text("Son arayanı eklemek için: Telefon › Son Aramalar › ⓘ › numaraya basılı tutup Kopyala, sonra Yapıştır.")
                    .font(K.body(12.5)).foregroundStyle(K.muted).padding(.top, 8).padding(.horizontal, 4)

                DropButton(title: "Randevuyu kaydet", icon: "checkmark",
                           enabled: !newName.trimmingCharacters(in: .whitespaces).isEmpty || !Phone.digits(newPhone).isEmpty) {
                    book(name: newName, phone: newPhone)
                }
                .padding(.top, 14)

                if !store.clients.isEmpty {
                    Divider().overlay(K.line).padding(.top, 16)
                    SecTitle("Son müşteriler")
                    KField(placeholder: "Müşteri ara", text: $search, icon: "magnifyingglass").padding(.bottom, 10)
                    VStack(spacing: 8) {
                        ForEach(filteredClients) { c in
                            Button { book(name: c.name, phone: c.phone) } label: { ClientRow(client: c) }
                                .buttonStyle(Jelly())
                        }
                    }
                }
            }
            .padding(.horizontal, 18)
            .padding(.bottom, 30)
        }
        .scrollIndicators(.hidden)
        .scrollDismissesKeyboard(.interactively)
    }

    private var chosenServices: [Service] {
        store.settings.services.filter { selectedServices.contains($0.id) }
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
            }
        }
    }
}

struct ClientRow: View {
    let client: Client
    var trailing: String? = nil
    var body: some View {
        HStack(spacing: 12) {
            Avatar(name: client.name)
            VStack(alignment: .leading, spacing: 2) {
                Text(client.name).font(K.body(16, .semibold)).foregroundStyle(K.text)
                let sub = [Phone.pretty(client.phone), trailing ?? ""].filter { !$0.isEmpty }.joined(separator: " · ")
                if !sub.isEmpty { Text(sub).font(K.body(13)).foregroundStyle(K.muted) }
            }
            Spacer()
        }
        .padding(10)
        .glass(.thin)
        .contentShape(Rectangle())
    }
}

/// Hizmetleri dokunarak seçilen çipler halinde gösterir.
struct ServiceChips: View {
    let services: [Service]
    @Binding var selected: Set<UUID>

    var body: some View {
        FlowLayout(spacing: 8) {
            ForEach(services) { s in
                KChip(title: s.name, trailing: Money.tl(s.price), selected: selected.contains(s.id)) {
                    if selected.contains(s.id) { selected.remove(s.id) } else { selected.insert(s.id) }
                }
            }
        }
    }
}

/// Satır satır sarılan yerleşim (çipler için).
struct FlowLayout: Layout {
    var spacing: CGFloat = 8
    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let maxW = proposal.width ?? .infinity
        var x: CGFloat = 0, y: CGFloat = 0, rowH: CGFloat = 0, width: CGFloat = 0
        for v in subviews {
            let s = v.sizeThatFits(.unspecified)
            if x > 0 && x + s.width > maxW { x = 0; y += rowH + spacing; rowH = 0 }
            x += s.width + spacing; rowH = max(rowH, s.height); width = max(width, x - spacing)
        }
        return CGSize(width: min(width, maxW), height: y + rowH)
    }
    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        var x = bounds.minX, y = bounds.minY, rowH: CGFloat = 0
        for v in subviews {
            let s = v.sizeThatFits(.unspecified)
            if x > bounds.minX && x + s.width > bounds.maxX { x = bounds.minX; y += rowH + spacing; rowH = 0 }
            v.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(s))
            x += s.width + spacing; rowH = max(rowH, s.height)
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
