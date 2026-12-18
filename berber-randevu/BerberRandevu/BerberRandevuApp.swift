import SwiftUI

@main
struct BerberRandevuApp: App {
    @StateObject private var store = Store()

    init() { Notifier.setUp() }

    var body: some Scene {
        WindowGroup {
            TabView {
                DayView()
                    .tabItem { Label("Randevular", systemImage: "calendar") }
                ClientsView()
                    .tabItem { Label("Müşteriler", systemImage: "person.2") }
                SettingsView()
                    .tabItem { Label("Ayarlar", systemImage: "gearshape") }
            }
            .environmentObject(store)
            .environment(\.locale, Locale(identifier: "tr_TR"))
        }
    }
}
