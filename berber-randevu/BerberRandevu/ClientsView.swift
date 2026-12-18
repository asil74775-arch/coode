import SwiftUI

struct ClientsView: View {
    @EnvironmentObject var store: Store
    @Environment(\.openURL) private var openURL
    @State private var search = ""
    @State private var toDelete: Client?

    var body: some View {
        ScrollView {
            LazyVStack(spacing: 8) {
                TopPill()
                VStack(alignment: .leading, spacing: 2) {
                    Text("Müşteriler").font(K.display(30)).tracking(-0.6)
                    Text("\(store.clients.count) kişi").font(K.body(14)).foregroundStyle(K.muted)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 4).padding(.top, 14).padding(.bottom, 4)

                KField(placeholder: "İsim veya numara", text: $search, icon: "magnifyingglass").padding(.bottom, 6)

                if store.clients.isEmpty {
                    VStack(spacing: 6) {
                        Text("Henüz müşteri yok").font(K.display(20, bold: false))
                        Text("Randevu ekledikçe müşteriler burada listelenir.")
                            .font(K.body(15)).foregroundStyle(K.muted).multilineTextAlignment(.center)
                    }
                    .frame(maxWidth: .infinity).padding(32)
                    .glass(radius: K.rLg)
                }

                ForEach(filtered) { c in
                    HStack(spacing: 10) {
                        Avatar(name: c.name)
                        VStack(alignment: .leading, spacing: 2) {
                            Text(c.name).font(K.body(16, .semibold))
                            Text([Phone.pretty(c.phone), "\(store.visitCount(c)) randevu"].filter { !$0.isEmpty }
                                .joined(separator: " · ")).font(K.body(13)).foregroundStyle(K.muted)
                        }
                        Spacer()
                        if !c.phone.isEmpty {
                            GlassButton(icon: "phone", tint: K.accent) { if let u = Links.call(c.phone) { openURL(u) } }
                        }
                        GlassButton(icon: "trash", tint: K.danger) { toDelete = c }
                    }
                    .padding(10)
                    .glass()
                }
            }
            .padding(.horizontal, 14)
            .padding(.top, 6)
            .padding(.bottom, 110)
        }
        .scrollIndicators(.hidden)
        .scrollDismissesKeyboard(.interactively)
        .confirmationDialog("\(toDelete?.name ?? "") silinsin mi?", isPresented: Binding(
            get: { toDelete != nil }, set: { if !$0 { toDelete = nil } }), titleVisibility: .visible) {
            Button("Sil", role: .destructive) {
                if let c = toDelete { store.clients.removeAll { $0.id == c.id } }
                toDelete = nil
            }
        } message: { Text("Randevuları silinmez, sadece müşteri listesinden çıkar.") }
    }

    private var filtered: [Client] {
        let all = store.clients.sorted { $0.name.localizedCompare($1.name) == .orderedAscending }
        let q = search.trimmingCharacters(in: .whitespaces)
        guard !q.isEmpty else { return all }
        let qd = Phone.digits(q)
        return all.filter {
            $0.name.localizedCaseInsensitiveContains(q) || (!qd.isEmpty && Phone.digits($0.phone).contains(qd))
        }
    }
}
