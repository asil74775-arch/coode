import SwiftUI

struct ClientsView: View {
    @EnvironmentObject var store: Store
    @Environment(\.openURL) private var openURL
    @State private var search = ""

    var body: some View {
        NavigationStack {
            List {
                ForEach(filtered) { c in
                    HStack {
                        ClientRow(client: c)
                        Spacer()
                        Text("\(store.visitCount(c)) randevu")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                        if !c.phone.isEmpty {
                            Button {
                                if let u = Links.call(c.phone) { openURL(u) }
                            } label: {
                                Image(systemName: "phone.circle.fill").font(.title2)
                            }
                            .buttonStyle(.borderless)
                            .tint(.green)
                        }
                    }
                }
                .onDelete { idx in
                    let ids = idx.map { filtered[$0].id }
                    store.clients.removeAll { ids.contains($0.id) }
                }
            }
            .overlay {
                if store.clients.isEmpty {
                    VStack(spacing: 8) {
                        Image(systemName: "person.2").font(.largeTitle).foregroundStyle(.secondary)
                        Text("Henüz müşteri yok").font(.headline)
                        Text("Randevu ekledikçe müşteriler burada listelenir.")
                            .font(.subheadline).foregroundStyle(.secondary)
                            .multilineTextAlignment(.center)
                    }
                    .padding()
                }
            }
            .searchable(text: $search, prompt: "İsim veya numara")
            .navigationTitle("Müşteriler")
        }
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
