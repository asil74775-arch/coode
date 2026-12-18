import SwiftUI

@main
struct BerberRandevuApp: App {
    @StateObject private var store = Store()

    init() { Notifier.setUp() }

    var body: some Scene {
        WindowGroup {
            RootView()
                .environmentObject(store)
                .environment(\.locale, Locale(identifier: "tr_TR"))
                .preferredColorScheme(.light)   // açık Kloro
        }
    }
}

struct RootView: View {
    @State private var tab = 0
    var body: some View {
        ZStack(alignment: .bottom) {
            Group {
                switch tab {
                case 0: DayView()
                case 1: ClientsView()
                default: SettingsView()
                }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            Dock(tab: $tab).padding(.bottom, 6)
        }
        .kloroScreen()
    }
}

/// Yüzen dok: cam hap içinde üç bölüm.
struct Dock: View {
    @Binding var tab: Int
    private let items = [("Randevular", "calendar"), ("Müşteriler", "person.2"), ("Ayarlar", "gearshape")]
    @Namespace private var ns
    var body: some View {
        HStack(spacing: 4) {
            ForEach(items.indices, id: \.self) { i in
                Button { withAnimation(.spring(response: 0.35, dampingFraction: 0.6)) { tab = i } } label: {
                    VStack(spacing: 2) {
                        Image(systemName: items[i].1).font(.system(size: 20, weight: .medium))
                        Text(items[i].0).font(K.body(11, .medium))
                    }
                    .foregroundStyle(tab == i ? K.ink : K.text2)
                    .frame(width: 88, height: 54)
                    .background {
                        if tab == i { Capsule().fill(K.accent.opacity(0.2)).matchedGeometryEffect(id: "dock", in: ns) }
                    }
                }
                .buttonStyle(Jelly())
            }
        }
        .padding(6)
        .glassPill()
    }
}
