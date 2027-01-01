// Özel Ajandam çekirdek testleri:  node --test ozel-ajandam/test/core.test.js
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const C = require('../../docs/ozel-ajandam/core.js');

// 20 Aralık 2026 Pazar, 10:00
const NOW = new Date(2026, 11, 20, 10, 0);
const q = s => C.parseQuick(s, null, NOW);
const pick = (r, ...k) => Object.fromEntries(k.map(x => [x, r[x]]));

test('hızlı ekleme: gün, saat, kategori, başlık', () => {
  const cases = [
    ['yarın 14:30 dişçi randevusu', { date: '2026-12-21', time: '14:30', cat: 'randevu', title: 'Dişçi randevusu', rep: 'none' }],
    ['her salı saat 10 matematik dersi', { date: '2026-12-22', time: '10:00', cat: 'ders', title: 'Matematik dersi', rep: 'weekly' }],
    ['25 aralık kapadokya gezisi', { date: '2026-12-25', time: null, cat: 'gezi', title: 'Kapadokya gezisi', allDay: true }],
    ['cuma 14:00-15:30 proje toplantısı', { date: '2026-12-25', time: '14:00', endTime: '15:30', cat: 'toplanti', title: 'Proje toplantısı' }],
    ['haftaya cuma sunum', { date: '2026-12-25', cat: 'toplanti', title: 'Sunum' }],
    ["akşam 8'de sinema", { date: '2026-12-20', time: '20:00', title: 'Sinema', cat: 'diger' }],
    ['3 gün sonra fatura öde', { date: '2026-12-23', time: null, cat: 'gorev', title: 'Fatura öde' }],
    ['hafta içi her gün 7:30 spor', { date: '2026-12-21', time: '07:30', rep: 'weekdays', cat: 'gorev', title: 'Spor' }],
    ["14'ten 16'ya kadar ders", { date: '2026-12-20', time: '14:00', endTime: '16:00', cat: 'ders', title: 'Ders' }],
    ['annemin doğum günü 12 mart her yıl', { date: '2027-03-12', rep: 'yearly', cat: 'dogum', title: 'Annemin doğum günü' }],
    ['9:00 toplantı', { date: '2026-12-21', time: '09:00', cat: 'toplanti' }],
    ['bu akşam arkadaşlarla yemek', { date: '2026-12-20', time: '19:00', title: 'Arkadaşlarla yemek' }],
    ['pazartesi 15.30 kuaför', { date: '2026-12-21', time: '15:30', cat: 'randevu', title: 'Kuaför' }],
    ['10.01 diş kontrolü', { date: '2027-01-10', time: null, cat: 'randevu', title: 'Diş kontrolü' }],
    ['saat 3 veli toplantısı', { time: '15:00', cat: 'toplanti', title: 'Veli toplantısı' }],
    ["öğleden sonra 3'te doktor", { time: '15:00', cat: 'randevu', title: 'Doktor' }],
    ['gece 11 uçuş', { time: '23:00', cat: 'gezi', title: 'Uçuş' }],
    ['Ekmek al', { date: '2026-12-20', time: null, cat: 'diger', title: 'Ekmek al' }],
    ['cuma akşam yemeği', { date: '2026-12-25', time: null, title: 'Akşam yemeği' }],
    ['her sabah ilaç iç', { rep: 'daily', time: '09:00', title: 'İlaç iç', date: '2026-12-20' }],
    ["yarın sabah 9'da doktor randevusu", { date: '2026-12-21', time: '09:00', cat: 'randevu', title: 'Doktor randevusu' }],
    ['14:00 ile 15:00 arası toplantı', { time: '14:00', endTime: '15:00', title: 'Toplantı' }],
    ['31.12.2026 yılbaşı partisi', { date: '2026-12-31', title: 'Yılbaşı partisi' }],
    ['öbür gün market alışverişi', { date: '2026-12-22', cat: 'gorev', title: 'Market alışverişi' }],
    ['her ay kira öde', { rep: 'monthly', date: '2026-12-20', cat: 'gorev' }],
    ['pazar kahvaltı', { date: '2026-12-27', title: 'Kahvaltı' }],
    ['cumartesi piknik', { date: '2026-12-26', cat: 'gezi', title: 'Piknik' }],
  ];
  for (const [text, want] of cases) {
    const got = q(text);
    assert.deepEqual(pick(got, ...Object.keys(want)), want, text);
  }
});

test('hızlı ekleme: seçili gün varsayılan olur', () => {
  const r = C.parseQuick('ödev teslimi', '2027-01-05', NOW);
  assert.equal(r.date, '2027-01-05');
  assert.equal(r.cat, 'ders');
});

const T = o => C.normalize(Object.assign({ id: 'x', title: 'Test', date: '2026-12-20', time: '14:30', rem: [15] }, o));

test('tekrar kuralları', () => {
  const w = T({ rep: 'weekly', date: '2026-12-22' }); // salı
  assert.ok(C.occursOn(w, '2026-12-29'));
  assert.ok(!C.occursOn(w, '2026-12-30'));
  assert.ok(!C.occursOn(w, '2026-12-15'), 'başlangıçtan önce yok');

  const m = T({ rep: 'monthly', date: '2027-01-31' });
  assert.ok(C.occursOn(m, '2027-02-28'), 'kısa ayda son gün');
  assert.ok(C.occursOn(m, '2027-03-31'));
  assert.ok(!C.occursOn(m, '2027-03-28'));

  const y = T({ rep: 'yearly', date: '2028-02-29' });
  assert.ok(C.occursOn(y, '2029-02-28'));

  const wd = T({ rep: 'weekdays', date: '2026-12-20', until: '2026-12-31', skip: ['2026-12-23'] });
  assert.ok(C.occursOn(wd, '2026-12-21'));
  assert.ok(!C.occursOn(wd, '2026-12-26'), 'cumartesi değil');
  assert.ok(!C.occursOn(wd, '2026-12-23'), 'atlanan gün');
  assert.ok(!C.occursOn(wd, '2027-01-01'), 'bitiş sonrası');

  const trip = T({ date: '2026-12-24', endDate: '2026-12-27', allDay: true });
  assert.ok(C.occursOn(trip, '2026-12-26'));
  assert.ok(!C.occursOn(trip, '2026-12-28'));
  assert.ok(C.showsAllDay(trip, '2026-12-25'));
});

test('kayıt düzeltme', () => {
  const t = C.normalize({ id: 1, title: '  Merhaba ', date: '2026-12-20', time: '25:00', rem: [15, '15', -3, 60], cat: 'yok', rep: 'x', endDate: '2026-12-19' });
  assert.equal(t.title, 'Merhaba');
  assert.equal(t.allDay, true);
  assert.equal(t.cat, 'diger');
  assert.equal(t.rep, 'none');
  assert.equal(t.endDate, '');
  assert.deepEqual(t.rem, [15, 60]);
});

test('hatırlatma listesi', () => {
  const S = Object.assign({}, C.DEFAULT_SETTINGS, { summary: false });
  const now = NOW.getTime();
  const a = C.buildAlarms([T({ date: '2026-12-21', rem: [0, 15] })], S, now);
  assert.equal(a.length, 2);
  assert.equal(a[0].at, new Date(2026, 11, 21, 14, 15).getTime());
  assert.match(a[0].body, /^15 dakika sonra · 14:30/);
  assert.match(a[1].body, /^Şimdi başlıyor/);
  assert.equal(a[0].task, 'x');
  assert.equal(a[0].date, '2026-12-21');

  // geçmiş ve tamamlanmış olanlar kurulmaz
  assert.equal(C.buildAlarms([T({ date: '2026-12-20', time: '09:00' })], S, now).length, 0);
  assert.equal(C.buildAlarms([T({ date: '2026-12-21', done: true })], S, now).length, 0);

  // tüm gün: ayarlardaki saat, 1 gün önce = "Yarın"
  const ad = C.buildAlarms([T({ date: '2026-12-22', allDay: true, time: '', rem: [1440] })], S, now);
  assert.equal(ad[0].at, new Date(2026, 11, 21, 9, 0).getTime());
  assert.match(ad[0].body, /^Yarın · 22 Aralık/);

  // tekrarlı: tamamlanan gün atlanır, sınır uygulanır
  const daily = T({ rep: 'daily', date: '2026-12-01', rem: [0], doneOn: ['2026-12-21'] });
  const d = C.buildAlarms([daily], S, now);
  assert.ok(!d.some(x => x.date === '2026-12-21'));
  assert.equal(d[0].date, '2026-12-20');
  assert.ok(d.length >= 59 && d.length <= 61, String(d.length));
  const many = C.buildAlarms([T({ rep: 'daily', rem: [0, 5, 15, 30, 60, 120] })], S, now);
  assert.equal(many.length, C.MAX_ALARMS);
  assert.ok(many.every((x, i) => i === 0 || many[i - 1].at <= x.at));
});

test('günlük özet', () => {
  const S = Object.assign({}, C.DEFAULT_SETTINGS, { summary: true, summaryTime: '08:00' });
  const a = C.buildAlarms([T({ date: '2026-12-21', rem: [] }), T({ id: 'y', date: '2026-12-21', allDay: true, time: '', rem: [], title: 'Gezi' })], S, NOW.getTime());
  assert.equal(a.length, 1);
  assert.equal(a[0].kind, 'summary');
  assert.equal(a[0].at, new Date(2026, 11, 21, 8, 0).getTime());
  assert.equal(a[0].body, 'Tüm gün · Gezi\n14:30 · Test');
});

test('para: okuma ve yazma', () => {
  assert.equal(C.parseMoney('1.250,50'), 1250.5);
  assert.equal(C.parseMoney('1.250'), 1250);
  assert.equal(C.parseMoney('750 TL'), 750);
  assert.equal(C.parseMoney('₺ 1 000'), 1000);
  assert.equal(C.parseMoney('12.5'), 12.5);
  assert.equal(C.parseMoney(''), null);
  assert.equal(C.parseMoney('abc'), null);
  assert.equal(C.money('-5'), null);
  assert.equal(C.fmtTL(1250), '1.250 ₺');
  assert.equal(C.fmtTL(1250.5), '1.250,50 ₺');
  assert.equal(C.fmtTL(1234567), '1.234.567 ₺');
  assert.equal(C.fmtTL(-300), '-300 ₺');
});

test('öğrenci bakiyesi ve ay özeti', () => {
  const L = [
    C.normLesson({ id: 'l1', student: 'a', date: '2026-11-28', fee: 500 }),
    C.normLesson({ id: 'l2', student: 'a', date: '2026-12-05', fee: 500 }),
    C.normLesson({ id: 'l3', student: 'a', date: '2026-12-12', fee: 600 }),
    C.normLesson({ id: 'l4', student: 'b', date: '2026-12-12', fee: 800 }),
  ];
  const P = [
    C.normPayment({ id: 'p1', student: 'a', date: '2026-12-01', amount: 500 }),
    C.normPayment({ id: 'p2', student: 'a', date: '2026-12-10', amount: 150, kind: 'charge', note: 'kitap' }),
    C.normPayment({ id: 'p3', student: 'b', date: '2026-12-15', amount: 1000 }),
  ];
  assert.equal(C.balanceOf('a', L, P), 1250); // 1600 ders + 150 ek − 500
  assert.equal(C.balanceOf('b', L, P), -200); // peşin
  assert.equal(C.balanceOf('yok', L, P), 0);
  assert.deepEqual(C.monthStats('2026-12', L, P), { count: 3, earned: 2050, collected: 1500 });
  assert.deepEqual(C.monthStats('2026-12', L, P, 'a'), { count: 2, earned: 1250, collected: 500 });
  const led = C.ledgerOf('a', L, P);
  assert.deepEqual(led.map(x => x.date), ['2026-12-12', '2026-12-10', '2026-12-05', '2026-12-01', '2026-11-28']);
  assert.equal(C.validPayment({ id: 'x', student: 'a', date: '2026-12-01', amount: 0 }), false);
});

test('ders ücreti önceliği ve görev alanları', () => {
  const S = Object.assign({}, C.DEFAULT_SETTINGS, { defFee: 400 });
  const stu = C.normStudent({ id: 's', name: 'Ayşe', fee: 700 });
  assert.equal(C.lessonFee({ fee: 900 }, stu, S), 900);
  assert.equal(C.lessonFee({ fee: null }, stu, S), 700);
  assert.equal(C.lessonFee({ fee: null }, null, S), 400);
  const t = C.normalize({ id: 'x', title: 'Ders', cat: 'ders', date: '2026-12-21', time: '10:00', student: 's', fee: '750' });
  assert.equal(t.student, 's'); assert.equal(t.fee, 750);
  const o = C.normalize({ id: 'y', title: 'Dişçi', cat: 'randevu', date: '2026-12-21', time: '10:00', student: 's' });
  assert.equal(o.student, ''); assert.equal(o.fee, null);
});

test('yazıda öğrenci adı bulma, telefon', () => {
  const list = [C.normStudent({ id: '1', name: 'Ayşe Yılmaz' }), C.normStudent({ id: '2', name: 'Ali Can' }), C.normStudent({ id: '3', name: 'Ali Demir' }), C.normStudent({ id: '4', name: 'Zeynep Kaya', active: false })];
  assert.equal(C.matchStudent('yarın 15:00 Ayşe', list).id, '1');
  assert.equal(C.matchStudent("Ayşe'nin dersi cuma", list).id, '1');
  assert.equal(C.matchStudent('ali demir pazartesi 17:00', list).id, '3');
  assert.equal(C.matchStudent('Ali yarın', list), null); // iki Ali var
  assert.equal(C.matchStudent('Zeynep yarın', list), null); // pasif
  assert.equal(C.matchStudent('Aliye yarın', list), null);
  assert.equal(C.waPhone('0532 123 45 67'), '905321234567');
  assert.equal(C.waPhone('+90 532 123 4567'), '905321234567');
  assert.equal(C.waPhone('123'), '');
  assert.equal(C.initials('ayşe nur yılmaz'), 'AY');
});

test('ödeme hatırlatması', () => {
  const S = Object.assign({}, C.DEFAULT_SETTINGS, { summary: false, payRemind: true, payDay: 1, payTime: '10:00' });
  const debts = [{ name: 'Ayşe', amount: 1250 }, { name: 'Ali', amount: 500 }];
  const a = C.buildAlarms([], S, NOW.getTime(), { debts });
  assert.equal(a.length, 1);
  assert.equal(a[0].at, new Date(2027, 0, 1, 10, 0).getTime());
  assert.equal(a[0].task, '@ucret');
  assert.match(a[0].title, /2 öğrencinin ödemesi bekliyor \(1\.750 ₺\)/);
  assert.equal(a[0].body, 'Ayşe · 1.250 ₺\nAli · 500 ₺');
  assert.equal(C.buildAlarms([], S, NOW.getTime(), { debts: [] }).length, 0);
  assert.equal(C.buildAlarms([], Object.assign({}, S, { payRemind: false }), NOW.getTime(), { debts }).length, 0);
});
