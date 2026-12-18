import SwiftUI

/// İlk sekme: üstte gün şeridi, altta o günün saat kutucukları.
struct DayView: View {
    @EnvironmentObject var store: Store
    @State private var selectedDay = Calendar.current.startOfDay(for: Date())
    @State private var bookingSlot: SlotRef?
    @State private var openAppointment: Appointment?
    @State private var showCalendar = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                DateStrip(selected: $selectedDay)
                    .padding(.vertical, 8)
                    .background(.bar)
                Divider()
                slotList
            }
            .navigationTitle(Fmt.dayTitle.string(from: selectedDay))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .navigationBarLeading) {
                    if !store.calendar.isDateInToday(selectedDay) {
                        Button("Bugün") {
                            withAnimation { selectedDay = store.calendar.startOfDay(for: Date()) }
                        }
                    }
                }
                ToolbarItem(placement: .navigationBarTrailing) {
                    Button { showCalendar = true } label: { Image(systemName: "calendar") }
                }
            }
            .sheet(item: $bookingSlot) { ref in
                ClientPicker(time: ref.time)
            }
            .sheet(item: $openAppointment) { a in
                AppointmentDetail(appointment: a)
            }
            .sheet(isPresented: $showCalendar) {
                NavigationStack {
                    VStack {
                    DatePicker("Gün seç", selection: Binding(
                        get: { selectedDay },
                        set: { selectedDay = store.calendar.startOfDay(for: $0); showCalendar = false }
                    ), displayedComponents: .date)
                    .datePickerStyle(.graphical)
                    .padding()
                    Spacer()
                    }
                    .navigationTitle("Gün seç")
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbar { Button("Kapat") { showCalendar = false } }
                }
                .presentationDetents([.medium, .large])
            }
        }
    }

    private var slotList: some View {
        let slots = store.slots(for: selectedDay)
        let booked = store.appointments(on: selectedDay).count
        let revenue = store.revenue(on: selectedDay)
        return List {
            Section {
                ForEach(slots, id: \.self) { time in
                    if let a = store.appointment(at: time) {
                        Button { openAppointment = a } label: { BookedRow(appointment: a) }
                            .swipeActions {
                                Button(role: .destructive) { store.delete(a) } label: {
                                    Label("Sil", systemImage: "trash")
                                }
                            }
                    } else {
                        Button { bookingSlot = SlotRef(time: time) } label: { EmptyRow(time: time) }
                    }
                }
            } header: {
                HStack {
                    Text("\(booked) randevu · \(max(0, slots.count - booked)) boş")
                    Spacer()
                    if revenue > 0 { Text("Tahmini: \(Money.tl(revenue))") }
                }
            }
        }
        .listStyle(.insetGrouped)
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
            Text(Fmt.time.string(from: time))
                .font(.system(.body, design: .rounded).monospacedDigit())
                .foregroundStyle(.secondary)
                .frame(width: 52, alignment: .leading)
            Text("Boş")
                .foregroundStyle(.tertiary)
            Spacer()
            Image(systemName: "plus.circle")
                .foregroundStyle(.tint)
        }
        .contentShape(Rectangle())
    }
}

private struct BookedRow: View {
    let appointment: Appointment
    var body: some View {
        HStack(spacing: 14) {
            Text(Fmt.time.string(from: appointment.start))
                .font(.system(.body, design: .rounded).weight(.semibold).monospacedDigit())
                .foregroundStyle(.primary)
                .frame(width: 52, alignment: .leading)
            RoundedRectangle(cornerRadius: 2)
                .fill(Color.accentColor)
                .frame(width: 4, height: 34)
            VStack(alignment: .leading, spacing: 2) {
                Text(appointment.clientName)
                    .font(.body.weight(.medium))
                    .foregroundStyle(.primary)
                let info = [appointment.services.joined(separator: ", "), Phone.pretty(appointment.phone), appointment.note]
                if !info.allSatisfy(\.isEmpty) {
                    Text(info
                        .filter { !$0.isEmpty }.joined(separator: " · "))
                        .font(.caption)
                        .foregroundStyle(.secondary)
                        .lineLimit(1)
                }
            }
            Spacer()
            if appointment.price > 0 {
                Text(Money.tl(appointment.price))
                    .font(.subheadline.monospacedDigit())
                    .foregroundStyle(.secondary)
            }
            Image(systemName: "chevron.right")
                .font(.caption)
                .foregroundStyle(.tertiary)
        }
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
                        DayChip(day: day,
                                isSelected: store.calendar.isDate(day, inSameDayAs: selected),
                                isToday: store.calendar.isDateInToday(day),
                                count: store.count(on: day))
                            .id(day)
                            .onTapGesture { withAnimation(.easeInOut(duration: 0.2)) { selected = day } }
                    }
                }
                .padding(.horizontal, 12)
            }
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
        VStack(spacing: 4) {
            Text(Fmt.weekdayShort.string(from: day).uppercased(with: Fmt.tr))
                .font(.caption2.weight(.semibold))
            Text(Fmt.dayNumber.string(from: day))
                .font(.title3.weight(.bold).monospacedDigit())
            Circle()
                .fill(count > 0 ? (isSelected ? Color.white : Color.accentColor) : .clear)
                .frame(width: 6, height: 6)
        }
        .frame(width: 50, height: 70)
        .foregroundStyle(isSelected ? Color.white : (isToday ? Color.accentColor : Color.primary))
        .background(
            RoundedRectangle(cornerRadius: 14)
                .fill(isSelected ? Color.accentColor : Color(.secondarySystemBackground))
        )
        .overlay(
            RoundedRectangle(cornerRadius: 14)
                .stroke(isToday && !isSelected ? Color.accentColor : .clear, lineWidth: 1.5)
        )
    }
}
