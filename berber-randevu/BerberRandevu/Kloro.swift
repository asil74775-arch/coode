import SwiftUI

/* Kloro — açık tema. Düz yeşilimsi zemin, üstünde süzülen cam katmanlar,
   tek vurgu yeşil, basınca jöle gibi esneyen öğeler. */
enum K {
    static let accent = Color(hex: 0x16A34A)
    static let accentHi = Color(hex: 0x4ADE80)
    static let accentDeep = Color(hex: 0x166534)
    static let ink = Color(hex: 0x14532D)
    static let bg = Color(hex: 0xEAF5EE)
    static let text = Color(hex: 0x0F1F16)
    static let text2 = Color(hex: 0x3D5446)
    static let muted = Color(hex: 0x587061)
    static let danger = Color(hex: 0xDC2626)
    static let soft = Color(hex: 0xCDEBD7)
    static let line = muted.opacity(0.18)

    static let r: CGFloat = 20
    static let rLg: CGFloat = 28
    static let rXl: CGFloat = 36

    /// Damla degradesi: sol üstten aydınlanan yeşil.
    static let drop = RadialGradient(stops: [
        .init(color: accentHi, location: 0), .init(color: accent, location: 0.46), .init(color: accentDeep, location: 1),
    ], center: UnitPoint(x: 0.28, y: 0.12), startRadius: 0, endRadius: 140)

    static func display(_ size: CGFloat, bold: Bool = true) -> Font {
        .custom(bold ? "Outfit-Bold" : "Outfit-SemiBold", size: size, relativeTo: .title)
    }
    static func body(_ size: CGFloat = 16, _ w: Weight = .regular) -> Font {
        .custom(w.rawValue, size: size, relativeTo: .body)
    }
    enum Weight: String { case regular = "Inter-Regular", medium = "Inter-Medium", semibold = "Inter-SemiBold" }
    static func mono(_ size: CGFloat, _ w: Font.Weight = .regular) -> Font {
        .system(size: size, weight: w, design: .monospaced)
    }
}

extension Color {
    init(hex: UInt32, alpha: Double = 1) {
        self.init(.sRGB, red: Double((hex >> 16) & 0xFF) / 255, green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255, opacity: alpha)
    }
}

/// Sayfa zemini: düz yeşilimsi, iki yumuşak ışık lekesi.
struct KloroBackground: View {
    var body: some View {
        GeometryReader { g in
            ZStack {
                K.bg
                RadialGradient(colors: [K.accentHi.opacity(0.22), .clear], center: UnitPoint(x: 0.9, y: -0.05),
                               startRadius: 0, endRadius: g.size.width * 1.1)
                RadialGradient(colors: [K.accent.opacity(0.10), .clear], center: UnitPoint(x: -0.1, y: 0.45),
                               startRadius: 0, endRadius: g.size.width * 0.9)
            }
        }
        .ignoresSafeArea()
    }
}

enum GlassLevel { case thin, normal, thick
    var alpha: Double { switch self { case .thin: 0.38; case .normal: 0.55; case .thick: 0.78 } }
    var shadow: CGFloat { switch self { case .thin: 0; case .normal: 14; case .thick: 18 } }
}

/// Cam katman: yarı saydam beyaz + bulanıklık, sol üstü parlak kırılan kenar, yumuşak gölge.
struct GlassModifier<S: InsettableShape>: ViewModifier {
    let shape: S
    let level: GlassLevel
    func body(content: Content) -> some View {
        content
            .background(
                shape.fill(.ultraThinMaterial)
                    .overlay(shape.fill(Color.white.opacity(level.alpha)))
                    .overlay(shape.strokeBorder(LinearGradient(stops: [
                        .init(color: .white.opacity(0.85), location: 0), .init(color: .clear, location: 0.35),
                        .init(color: .clear, location: 0.65), .init(color: .white.opacity(0.18), location: 1),
                    ], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1))
                    .shadow(color: K.text.opacity(level == .thin ? 0 : 0.12), radius: level.shadow, x: 0, y: level.shadow / 2)
            )
            .clipShape(shape)
    }
}

extension View {
    func glass(_ level: GlassLevel = .normal, radius: CGFloat = K.r) -> some View {
        modifier(GlassModifier(shape: RoundedRectangle(cornerRadius: radius, style: .continuous), level: level))
    }
    func glassPill(_ level: GlassLevel = .thick) -> some View {
        modifier(GlassModifier(shape: Capsule(style: .continuous), level: level))
    }
    func kloroScreen() -> some View {
        background(KloroBackground()).foregroundStyle(K.text).tint(K.accent)
    }
}

/// Basınca jöle gibi esneme.
struct Jelly: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(x: configuration.isPressed ? 0.94 : 1, y: configuration.isPressed ? 0.90 : 1)
            .animation(.spring(response: 0.3, dampingFraction: 0.45), value: configuration.isPressed)
    }
}

/// Kloro damlası: ekranda tek birincil eylem.
struct DropButton: View {
    let title: String
    var icon: String? = nil
    var enabled = true
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            HStack(spacing: 8) {
                if let icon { Image(systemName: icon).font(.body.weight(.semibold)) }
                Text(title).font(K.body(16, .semibold))
            }
            .foregroundStyle(.white)
            .frame(maxWidth: .infinity, minHeight: 50)
            .background(
                Capsule(style: .continuous).fill(K.drop)
                    .overlay(alignment: .topLeading) {
                        Ellipse().fill(RadialGradient(colors: [.white.opacity(0.5), .clear], center: .center, startRadius: 0, endRadius: 40))
                            .frame(width: 120, height: 22).offset(x: 24, y: 4)
                    }
                    .overlay(Capsule(style: .continuous).strokeBorder(
                        LinearGradient(colors: [.white.opacity(0.6), .clear], startPoint: .top, endPoint: .bottom), lineWidth: 1))
                    .shadow(color: K.accent.opacity(enabled ? 0.45 : 0), radius: 12, y: 8)
            )
            .clipShape(Capsule(style: .continuous))
            .opacity(enabled ? 1 : 0.45)
        }
        .buttonStyle(Jelly())
        .disabled(!enabled)
    }
}

/// Cam hap buton.
struct GlassButton: View {
    var title: String? = nil
    var icon: String? = nil
    var tint: Color = K.text
    var expand = false
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            HStack(spacing: 8) {
                if let icon { Image(systemName: icon).font(.system(size: 17, weight: .medium)) }
                if let title { Text(title).font(K.body(15, .medium)).lineLimit(1) }
            }
            .foregroundStyle(tint)
            .padding(.horizontal, title == nil ? 0 : 18)
            .frame(minWidth: 44, maxWidth: expand ? .infinity : nil, minHeight: 44)
            .glassPill()
        }
        .buttonStyle(Jelly())
    }
}

/// Seçilebilir çip.
struct KChip: View {
    let title: String
    var trailing: String? = nil
    let selected: Bool
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                Text(title).font(K.body(14, selected ? .semibold : .medium))
                if let trailing { Text(trailing).font(K.mono(12)).foregroundStyle(selected ? K.ink : K.muted) }
            }
            .foregroundStyle(selected ? K.ink : K.text2)
            .padding(.horizontal, 14).frame(minHeight: 38)
            .background(Capsule(style: .continuous).fill(selected ? K.soft : Color.white.opacity(0.5)))
            .overlay(Capsule(style: .continuous).strokeBorder(selected ? K.accent.opacity(0.35) : .white.opacity(0.8), lineWidth: 1))
        }
        .buttonStyle(Jelly())
    }
}

/// Hap biçimli girdi alanı.
struct KField: View {
    let placeholder: String
    @Binding var text: String
    var icon: String? = nil
    var keyboard: UIKeyboardType = .default
    var suffix: String? = nil
    var alignEnd = false
    var multiline = false
    @FocusState private var focused: Bool
    var body: some View {
        HStack(alignment: multiline ? .top : .center, spacing: 10) {
            if let icon { Image(systemName: icon).foregroundStyle(K.muted).frame(width: 20) }
            Group {
                if multiline { TextField(placeholder, text: $text, axis: .vertical).lineLimit(2...5) }
                else { TextField(placeholder, text: $text) }
            }
            .font(K.body(16))
            .keyboardType(keyboard)
            .multilineTextAlignment(alignEnd ? .trailing : .leading)
            .focused($focused)
            if let suffix { Text(suffix).foregroundStyle(K.muted) }
        }
        .padding(.horizontal, 16)
        .padding(.vertical, multiline ? 12 : 0)
        .frame(minHeight: 48)
        .background(RoundedRectangle(cornerRadius: multiline ? 22 : 24, style: .continuous).fill(Color.white.opacity(0.5)))
        .overlay(RoundedRectangle(cornerRadius: multiline ? 22 : 24, style: .continuous)
            .strokeBorder(focused ? K.accent : .white.opacity(0.8), lineWidth: focused ? 1.5 : 1))
        .background(RoundedRectangle(cornerRadius: multiline ? 24 : 26, style: .continuous)
            .stroke(K.accent.opacity(focused ? 0.18 : 0), lineWidth: 4).padding(-2))
        .animation(.easeOut(duration: 0.16), value: focused)
    }
}

/// Bölüm başlığı: küçük, büyük harf, soluk.
struct SecTitle<Trailing: View>: View {
    let text: String
    @ViewBuilder var trailing: Trailing
    var body: some View {
        HStack {
            Text(text.uppercased(with: Fmt.tr)).font(K.body(12.5, .semibold)).tracking(0.7).foregroundStyle(K.muted)
            Spacer()
            trailing
        }
        .padding(.top, 18).padding(.bottom, 10)
    }
}
extension SecTitle where Trailing == EmptyView {
    init(_ text: String) { self.text = text; self.trailing = EmptyView() }
}

/// Rozet: yumuşak yeşil hap.
struct Badge: View {
    let text: String
    var body: some View {
        Text(text).font(K.body(13, .semibold)).foregroundStyle(K.ink)
            .padding(.horizontal, 10).padding(.vertical, 3)
            .background(Capsule().fill(K.accent.opacity(0.18)))
    }
}

/// Cam tüp ilerleme çubuğu.
struct Tube: View {
    let fraction: Double
    var body: some View {
        GeometryReader { g in
            ZStack(alignment: .leading) {
                Capsule().fill(Color.white.opacity(0.45))
                Capsule().fill(LinearGradient(colors: [K.accentHi, K.accent, K.accentDeep], startPoint: .top, endPoint: .bottom))
                    .frame(width: max(0, min(1, fraction)) * g.size.width)
                    .overlay(alignment: .top) { Capsule().fill(.white.opacity(0.45)).frame(height: 3).padding(.horizontal, 6).padding(.top, 2) }
                    .opacity(fraction > 0 ? 1 : 0)
            }
        }
        .frame(height: 12)
        .animation(.easeOut(duration: 0.5), value: fraction)
    }
}

/// Kloro uygulama ikonu: damla degradeli yumuşak kare, içinde makas.
struct KloroIcon: View {
    var size: CGFloat = 40
    var body: some View {
        RoundedRectangle(cornerRadius: size * 0.28, style: .continuous).fill(K.drop)
            .frame(width: size, height: size)
            .overlay(Image(systemName: "scissors").font(.system(size: size * 0.45, weight: .semibold)).foregroundStyle(.white))
            .shadow(color: K.accent.opacity(0.45), radius: 8, y: 4)
    }
}

/// Akan seçim: cam hap içinde seçenekler.
struct Seg: View {
    let options: [Int]
    @Binding var value: Int
    let label: (Int) -> String
    @Namespace private var ns
    var body: some View {
        HStack(spacing: 4) {
            ForEach(options, id: \.self) { o in
                Button { withAnimation(.spring(response: 0.35, dampingFraction: 0.6)) { value = o } } label: {
                    Text(label(o)).font(K.body(13, o == value ? .semibold : .medium))
                        .foregroundStyle(o == value ? K.ink : K.text2)
                        .frame(maxWidth: .infinity, minHeight: 36)
                        .background {
                            if o == value { Capsule().fill(K.soft).matchedGeometryEffect(id: "thumb", in: ns) }
                        }
                }
                .buttonStyle(Jelly())
            }
        }
        .padding(4)
        .glassPill(.thin)
    }
}

/// Yuvarlak baş harfli avatar.
struct Avatar: View {
    let name: String
    var body: some View {
        let s = name.split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined().uppercased(with: Fmt.tr)
        Circle().fill(K.drop).frame(width: 40, height: 40)
            .overlay(Text(s.isEmpty ? "#" : s).font(K.display(15, bold: false)).foregroundStyle(.white))
    }
}

/// Üstte süzülen cam başlık.
struct TopPill<Actions: View>: View {
    var title = "Randevu"
    @ViewBuilder var actions: Actions
    var body: some View {
        HStack(spacing: 10) {
            KloroIcon(size: 40)
            Text(title).font(K.display(20, bold: false))
            Spacer()
            actions
        }
        .padding(8)
        .glassPill()
    }
}
extension TopPill where Actions == EmptyView {
    init() { self.actions = EmptyView() }
}
