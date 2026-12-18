import SwiftUI

/// İlk sekme: üstte gün şeridi, altta o günün saat kutucukları.
struct DayView: View {
    @EnvironmentObject var store: Store
    @State private var selectedDay = Calendar.current.startOfDay(for: Date())
    @State private var bookingSlot: SlotRef?
    @State private var openAppointment: Appointment?
    @State private var showCalendar = false

    var body: some View {
        let slots = store.slots(for: selectedDay)
        let booked = store.appointments(on: selectedDay).count
        let revenue = store.revenue(on: selectedDay)
        let s = store.settings

        ScrollView {
            LazyVStack(spacing: 8) {
                TopPill {
                    if !store.calendar.isDateInToday(selectedDay) {
                        GlassButton(title: "Bugün") {
                            withAnimation { selectedDay = store.calendar.startOfDay(for: Date()) }
                        }
                    }
                    GlassButton(icon: "calendar") { showCalendar = true }
                }

                VStack(alignment: .leading, spacing: 2) {
                    Text(Fmt.dayTitle.string(from: selectedDay).capitalizedFirst)
                        .font(K.display(30))
                        .tracking(-0.6)
                    Text(relDay(selectedDay)).font(K.body(14)).foregroundStyle(K.muted)
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 4).padding(.top, 14)

                DateStrip(selected: $selectedDay)

                VStack(alignment: .leading, spacing: 10) {
                    HStack(alignment: .lastTextBaseline) {
                        Text("\(booked) randevu").font(K.display(22, bold: false))
                        Spacer()
                        if revenue > 0 { Text("Tahmini \(Money.tl(revenue))").font(K.mono(14)).foregroundStyle(K.ink) }
                    }
                    Tube(fraction: slots.isEmpty ? 0 : Double(booked) / Double(slots.count))
                    Text("\(max(0, slots.count - booked)) boş saat · \(hm(s.openMinutes))–\(hm(s.closeMinutes)) · \(s.slotLength) dk")
                        .font(K.body(13)).foregroundStyle(K.muted)
                }
                .padding(16)
                .glass()
                .padding(.bottom, 6)

                ForEach(slots, id: \.self) { time in
                    if let a = store.appointment(at: time) {
                        Button { openAppointment = a } label: { BookedRow(appointment: a) }
                            .buttonStyle(Jelly())
                            .contextMenu {
                                Button(role: .destructive) { store.delete(a) } label: { Label("Sil", systemImage: "trash") }
                            }
                    } else {
                        Button { bookingSlot = SlotRef(time: time) } label: { EmptyRow(time: time) }
                            .buttonStyle(Jelly())
                    }
                }
            }
            .padding(.horizontal, 14)
            .padding(.top, 6)
            .padding(.bottom, 110)
        }
        .scrollIndicators(.hidden)
        .sheet(item: $bookingSlot) { ref in
            ClientPicker(time: ref.time).kloroSheet()
        }
        .sheet(item: $openAppointment) { a in
            AppointmentDetail(appointment: a).kloroSheet()
        }
        .sheet(isPresented: $showCalendar) {
            VStack(spacing: 0) {
                HStack {
                    Text("Gün seç").font(K.display(21, bold: false))
                    Spacer()
                    GlassButton(icon: "xmark") { showCalendar = false }
                }
                .padding([.horizontal, .top], 18)
                DatePicker("Gün seç", selection: Binding(
                    get: { selectedDay },
                    set: { selectedDay = store.calendar.startOfDay(for: $0); showCalendar = false }
                ), displayedComponents: .date)
                .datePickerStyle(.graphical)
                .padding()
                Spacer()
            }
            .kloroSheet()
            .presentationDetents([.medium, .large])
        }
    }

    private func hm(_ m: Int) -> String { String(format: "%02d:%02d", m / 60, m % 60) }
    private func relDay(_ d: Date) -> String {
        let n = store.calendar.dateComponents([.day], from: store.calendar.startOfDay(for: Date()), to: d).day ?? 0
        switch n { case 0: return "Bugün"; case 1: return "Yarın"; case -1: return "Dün"
        default: return n > 0 ? "\(n) gün sonra" : "\(-n) gün önce" }
    }
}

extension String {
    var capitalizedFirst: String { prefix(1).uppercased(with: Fmt.tr) + dropFirst() }
}

extension View {
    /// Kloro alt sayfası: açık zemin, kalın cam hissi.
    func kloroSheet() -> some View {
        self.background(KloroBackground())
            .foregroundStyle(K.text)
            .tint(K.accent)
            .presentationCornerRadius(K.rXl)
            .presentationDragIndicator(.visible)
    }
}

struct SlotRef: Identifiable {
    let time: Date
    var id: Date { time }
}

private struct EmptyRow: View {
    let time: Date
    var body: some View {
        HStack(spacing: 14) {
            Text(Fmt.time.string(from: time)).font(K.mono(16)).foregroundStyle(K.muted).frame(width: 56, alignment: .leading)
            Text("Boş").font(K.body(16)).foregroundStyle(K.muted)
            Spacer()
            Image(systemName: "plus.circle").font(.system(size: 20)).foregroundStyle(K.accent)
        }
        .padding(.horizontal, 16)
        .frame(minHeight: 58)
        .glass(.thin)
        .contentShape(Rectangle())
    }
}

private struct BookedRow: View {
    let appointment: Appointment
    var body: some View {
        HStack(spacing: 12) {
            Text(Fmt.time.string(from: appointment.start)).font(K.mono(16, .bold)).foregroundStyle(K.ink)
                .frame(width: 56, alignment: .leading)
            Capsule().fill(LinearGradient(colors: [K.accentHi, K.accentDeep], startPoint: .top, endPoint: .bottom))
                .frame(width: 4, height: 38)
            VStack(alignment: .leading, spacing: 2) {
                Text(appointment.clientName).font(K.body(16, .semibold)).foregroundStyle(K.text).lineLimit(1)
                let info = [appointment.services.joined(separator: ", "), Phone.pretty(appointment.phone), appointment.note]
                    .filter { !$0.isEmpty }
                if !info.isEmpty {
                    Text(info.joined(separator: " · ")).font(K.body(13)).foregroundStyle(K.text2).lineLimit(1)
                }
            }
            Spacer(minLength: 4)
            if appointment.price > 0 { Text(Money.tl(appointment.price)).font(K.mono(14)).foregroundStyle(K.ink) }
            Image(systemName: "chevron.right").font(.caption.weight(.semibold)).foregroundStyle(K.muted.opacity(0.6))
        }
        .padding(.horizontal, 16).padding(.vertical, 10)
        .frame(minHeight: 62)
        .glass()
        .contentShape(Rectangle())
    }
}

/// Yatay kaydırılabilir gün seçici.
struct DateStrip: View {
    @EnvironmentObject var store: Store
    @Binding var selected: Date

    private var days: [Date] {
        let today = store.calendar.startOfDay(for: Date())
        let anchor = store.calendar.startOfDay(for: selected)
        let center = abs(anchor.timeIntervalSince(today)) > 60 * 86400 ? anchor : today
        return (-30...90).compactMap { store.calendar.date(byAdding: .day, value: $0, to: center) }
    }

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 8) {
                    ForEach(days, id: \.self) { day in
                        Button { withAnimation(.spring(response: 0.35, dampingFraction: 0.7)) { selected = day } } label: {
                            DayChip(day: day,
                                    isSelected: store.calendar.isDate(day, inSameDayAs: selected),
                                    isToday: store.calendar.isDateInToday(day),
                                    count: store.count(on: day))
                        }
                        .buttonStyle(Jelly())
                        .id(day)
                    }
                }
                .padding(.horizontal, 14).padding(.vertical, 8)
            }
            .padding(.horizontal, -14)
            .onAppear { proxy.scrollTo(store.calendar.startOfDay(for: selected), anchor: .center) }
            .onChange(of: selected) { day in
                withAnimation { proxy.scrollTo(store.calendar.startOfDay(for: day), anchor: .center) }
            }
        }
    }
}

private struct DayChip: View {
    let day: Date
    let isSelected: Bool
    let isToday: Bool
    let count: Int

    var body: some View {
        let fg: Color = isSelected ? .white : (isToday ? K.ink : K.text2)
        VStack(spacing: 2) {
            Text(Fmt.weekdayShort.string(from: day).uppercased(with: Fmt.tr).replacingOccurrences(of: ".", with: ""))
                .font(K.body(11, .semibold)).tracking(0.6)
            Text(Fmt.dayNumber.string(from: day)).font(K.display(21))
            Circle().fill(count > 0 ? (isSelected ? Color.white : K.accent) : .clear).frame(width: 6, height: 6)
        }
        .foregroundStyle(fg)
        .frame(width: 56, height: 76)
        .background {
            if isSelected {
                RoundedRectangle(cornerRadius: 22, style: .continuous).fill(K.drop)
                    .shadow(color: K.accent.opacity(0.45), radius: 10, y: 6)
            }
        }
        .modifier(ConditionalGlass(on: !isSelected))
        .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous)
            .strokeBorder(isToday && !isSelected ? K.accent : .clear, lineWidth: 1.5))
    }
}

private struct ConditionalGlass: ViewModifier {
    let on: Bool
    func body(content: Content) -> some View {
        if on { content.glass(.thin, radius: 22) } else { content }
    }
}
