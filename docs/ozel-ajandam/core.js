/* Özel Ajandam — çekirdek mantık (arayüzden bağımsız, Node ile de test edilebilir).
   Tarihler her zaman yerel saatle 'YYYY-AA-GG' metni olarak tutulur. */
'use strict';

const CATS = [
  { id: 'ders', ad: 'Ders', ikon: '📚', renk: '#F59E0B' },
  { id: 'randevu', ad: 'Randevu', ikon: '📌', renk: '#3B82F6' },
  { id: 'toplanti', ad: 'Toplantı', ikon: '👥', renk: '#8B5CF6' },
  { id: 'gezi', ad: 'Gezi', ikon: '✈️', renk: '#10B981' },
  { id: 'gorev', ad: 'Görev', ikon: '✅', renk: '#06B6D4' },
  { id: 'dogum', ad: 'Doğum günü', ikon: '🎂', renk: '#EC4899' },
  { id: 'diger', ad: 'Diğer', ikon: '⭐', renk: '#64748B' },
];
const CAT = Object.fromEntries(CATS.map(c => [c.id, c]));

const REMS = [
  [0, 'Zamanında'], [5, '5 dk önce'], [15, '15 dk önce'], [30, '30 dk önce'],
  [60, '1 saat önce'], [120, '2 saat önce'], [1440, '1 gün önce'], [2880, '2 gün önce'], [10080, '1 hafta önce'],
];
const REPS = [
  ['none', 'Tekrar yok'], ['daily', 'Her gün'], ['weekdays', 'Hafta içi her gün'],
  ['weekly', 'Her hafta'], ['monthly', 'Her ay'], ['yearly', 'Her yıl'],
];
const REP_IDS = REPS.map(r => r[0]);
const MONTHS = ['Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz', 'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık'];
const DAYS = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'];
const DAYS_SHORT = ['Paz', 'Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt'];

const HORIZON_DAYS = 60;   // bu kadar gün ilerisinin hatırlatmaları kurulur
const SUMMARY_DAYS = 14;   // günlük özet bildirimleri
const MAX_ALARMS = 300;    // Android uygulama başına 500 alarm sınırının altında kal

const DEFAULT_SETTINGS = {
  theme: 'auto', summary: true, summaryTime: '08:00', defRem: [15], allDayTime: '09:00', webBanner: true,
  defFee: 0, lessonMin: 60, payRemind: true, payDay: 1, payTime: '10:00',
};
const PAY_METHODS = [['nakit', 'Nakit'], ['havale', 'Havale/EFT'], ['kart', 'Kart'], ['diger', 'Diğer']];

// ── Tarih yardımcıları ───────────────────────────────────────
const pad = n => String(n).padStart(2, '0');
const ymd = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
const parseYmd = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const addDays = (s, n) => { const d = parseYmd(s); d.setDate(d.getDate() + n); return ymd(d); };
const todayStr = (now = new Date()) => ymd(now);
const daysBetween = (a, b) => Math.round((parseYmd(b) - parseYmd(a)) / 864e5);
const daysInMonth = (y, m) => new Date(y, m + 1, 0).getDate();
const isYmd = s => typeof s === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(s) && !isNaN(parseYmd(s));
const isHm = s => typeof s === 'string' && /^([01]\d|2[0-3]):[0-5]\d$/.test(s);
const isoDow = d => (d.getDay() + 6) % 7 + 1; // Pzt=1 … Paz=7
function msAt (s, hm) {
  const d = parseYmd(s); const [h, m] = hm.split(':').map(Number);
  d.setHours(h, m, 0, 0); return d.getTime();
}

function longDate (s, withYear) {
  const d = parseYmd(s);
  const y = withYear || d.getFullYear() !== new Date().getFullYear() ? ' ' + d.getFullYear() : '';
  return `${d.getDate()} ${MONTHS[d.getMonth()]}${y}, ${DAYS[d.getDay()]}`;
}
function shortDate (s) { const d = parseYmd(s); return `${d.getDate()} ${MONTHS[d.getMonth()]}`; }
function relDay (s, now = new Date()) {
  const n = daysBetween(todayStr(now), s);
  if (n === 0) return 'Bugün';
  if (n === 1) return 'Yarın';
  if (n === -1) return 'Dün';
  return null;
}
function durLabel (min) {
  if (min % 10080 === 0) return `${min / 10080} hafta`;
  if (min % 1440 === 0) return `${min / 1440} gün`;
  if (min % 60 === 0) return `${min / 60} saat`;
  return `${min} dakika`;
}

// ── Plan kaydı ───────────────────────────────────────────────
const str = (v, n) => (typeof v === 'string' ? v : '').trim().slice(0, n);
const dates = a => Array.isArray(a) ? [...new Set(a.filter(isYmd))].sort() : [];

function normalize (t) {
  const rem = Array.isArray(t.rem) ? [...new Set(t.rem.map(Number).filter(n => Number.isFinite(n) && n >= 0 && n <= 43200))].sort((a, b) => a - b) : [];
  const time = isHm(t.time) ? t.time : '';
  const rep = REP_IDS.includes(t.rep) ? t.rep : 'none';
  return {
    id: String(t.id),
    title: str(t.title, 200),
    cat: CAT[t.cat] ? t.cat : 'diger',
    date: t.date,
    endDate: rep === 'none' && isYmd(t.endDate) && t.endDate > t.date ? t.endDate : '',
    allDay: !!t.allDay || !time,
    time,
    endTime: isHm(t.endTime) ? t.endTime : '',
    place: str(t.place, 200),
    note: str(t.note, 2000),
    student: t.cat === 'ders' ? str(t.student, 40) : '',
    fee: money(t.fee),
    rem,
    rep,
    until: rep !== 'none' && isYmd(t.until) ? t.until : '',
    done: !!t.done,
    doneOn: dates(t.doneOn),
    skip: dates(t.skip),
    created: Number(t.created) || Date.now(),
    updated: Number(t.updated) || Date.now(),
  };
}
// Para: sayı ya da null (boş). "1.250,50" gibi Türkçe yazımı da okur.
function parseMoney (v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : null;
  let x = String(v == null ? '' : v).replace(/[\s₺]|TL/gi, '');
  if (!x) return null;
  if (x.includes(',')) x = x.replace(/\./g, '').replace(',', '.');
  else if (/^\d{1,3}(\.\d{3})+$/.test(x)) x = x.replace(/\./g, '');
  const n = Number(x);
  return Number.isFinite(n) ? n : null;
}
const round2 = n => Math.round(n * 100) / 100;
function money (v) { const n = parseMoney(v); return n === null || n < 0 ? null : round2(n); }
function fmtTL (n) {
  n = round2(Number(n) || 0);
  const neg = n < 0; const [i, d] = Math.abs(n).toFixed(2).split('.');
  return (neg ? '-' : '') + i.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + (d !== '00' ? ',' + d : '') + ' ₺';
}
const validTask = t => t && t.id && typeof t.title === 'string' && t.title.trim() && isYmd(t.date);
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 8);

// ── Tekrar ve tamamlanma ─────────────────────────────────────
function occursOn (t, s) {
  if (s < t.date) return false;
  if (t.rep === 'none') return s <= (t.endDate || t.date);
  if (t.until && s > t.until) return false;
  if (t.skip.includes(s)) return false;
  const d = parseYmd(s); const o = parseYmd(t.date);
  switch (t.rep) {
    case 'daily': return true;
    case 'weekdays': return d.getDay() >= 1 && d.getDay() <= 5;
    case 'weekly': return d.getDay() === o.getDay();
    case 'monthly': return d.getDate() === Math.min(o.getDate(), daysInMonth(d.getFullYear(), d.getMonth()));
    case 'yearly': return d.getMonth() === o.getMonth() &&
      d.getDate() === Math.min(o.getDate(), daysInMonth(d.getFullYear(), d.getMonth()));
  }
  return false;
}
const isDone = (t, s) => t.rep === 'none' ? t.done : t.doneOn.includes(s);
const isMultiDay = t => t.rep === 'none' && !!t.endDate;
// Saat sütununda "Tüm gün" mü gösterilir? (çok günlü gezinin 2. günü vb.)
const showsAllDay = (t, s) => t.allDay || (isMultiDay(t) && s !== t.date);

function sortKey (t, s) { return (showsAllDay(t, s) ? '0' : '1' + t.time) + t.title.toLocaleLowerCase('tr'); }
function itemsOn (tasks, s) {
  return tasks.filter(t => occursOn(t, s)).map(t => ({ t, s }))
    .sort((a, b) => sortKey(a.t, s) < sortKey(b.t, s) ? -1 : 1);
}
function overdue (tasks, now = new Date()) {
  const t0 = todayStr(now);
  return tasks.filter(t => t.rep === 'none' && !t.done && (t.endDate || t.date) < t0)
    .sort((a, b) => a.date < b.date ? -1 : 1);
}
function repLabel (t) {
  if (t.rep === 'weekly') return `Her ${DAYS[parseYmd(t.date).getDay()].toLocaleLowerCase('tr')}`;
  if (t.rep === 'monthly') return `Her ayın ${parseYmd(t.date).getDate()}'i`;
  if (t.rep === 'yearly') return `Her yıl ${shortDate(t.date)}`;
  return (REPS.find(r => r[0] === t.rep) || ['', ''])[1];
}
function remShort (rem) {
  if (!rem.length) return '';
  const first = rem[0] === 0 ? 'zamanında' : durLabel(rem[0]).replace('dakika', 'dk') + ' önce';
  return rem.length > 1 ? `${first} +${rem.length - 1}` : first;
}

// ── Öğrenciler ve ücretler ───────────────────────────────────
function normStudent (s) {
  return {
    id: String(s.id), name: str(s.name, 80), subject: str(s.subject, 60), level: str(s.level, 40),
    fee: money(s.fee) || 0, phone: str(s.phone, 30), parent: str(s.parent, 80), parentPhone: str(s.parentPhone, 30),
    active: s.active !== false,
    notes: Array.isArray(s.notes) ? s.notes.filter(n => n && n.text).map(n => ({ id: String(n.id || uid()), at: Number(n.at) || Date.now(), text: str(n.text, 4000) })) : [],
    created: Number(s.created) || Date.now(), updated: Number(s.updated) || Date.now(),
  };
}
const validStudent = s => s && s.id && typeof s.name === 'string' && s.name.trim();
function normPayment (p) {
  return {
    id: String(p.id), student: String(p.student), date: p.date, amount: money(p.amount) || 0,
    kind: p.kind === 'charge' ? 'charge' : 'pay',
    method: PAY_METHODS.some(m => m[0] === p.method) ? p.method : 'nakit', note: str(p.note, 300),
    created: Number(p.created) || Date.now(),
  };
}
const validPayment = p => p && p.id && p.student && isYmd(p.date) && money(p.amount) > 0;
// Yapılan ders: ücret o anki tutarla saklanır, sonradan ücret değişse de geçmiş bozulmaz
function normLesson (l) {
  return {
    id: String(l.id), student: String(l.student), task: l.task ? String(l.task) : '', date: l.date,
    fee: money(l.fee) || 0, title: str(l.title, 200), note: str(l.note, 4000), created: Number(l.created) || Date.now(),
  };
}
const validLesson = l => l && l.id && l.student && isYmd(l.date);
function lessonFee (t, student, settings) {
  if (t && t.fee != null) return t.fee;
  if (student && student.fee) return student.fee;
  return (settings && settings.defFee) || 0;
}
/** Bakiye > 0: öğrenci borçlu; < 0: peşin ödemiş. */
function balanceOf (sid, lessons, payments) {
  let b = 0;
  for (const l of lessons) if (l.student === sid) b += l.fee;
  for (const p of payments) if (p.student === sid) b += p.kind === 'charge' ? p.amount : -p.amount;
  return round2(b);
}
/** Ay özeti (month: 'YYYY-AA'; sid verilirse tek öğrenci). */
function monthStats (month, lessons, payments, sid) {
  const r = { count: 0, earned: 0, collected: 0 };
  for (const l of lessons) if (l.date.startsWith(month) && (!sid || l.student === sid)) { r.count++; r.earned += l.fee; }
  for (const p of payments) {
    if (!p.date.startsWith(month) || (sid && p.student !== sid)) continue;
    if (p.kind === 'charge') r.earned += p.amount; else r.collected += p.amount;
  }
  r.earned = round2(r.earned); r.collected = round2(r.collected);
  return r;
}
/** Öğrencinin hareketleri (yeniden eskiye). */
function ledgerOf (sid, lessons, payments) {
  return lessons.filter(l => l.student === sid).map(l => ({ type: 'lesson', date: l.date, amount: l.fee, ref: l }))
    .concat(payments.filter(p => p.student === sid).map(p => ({ type: p.kind, date: p.date, amount: p.amount, ref: p })))
    .sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : b.ref.created - a.ref.created);
}
/** Yazıda geçen öğrenci adı: önce ad soyad, sonra yalnız ad (en az 3 harf, tek eşleşme). */
function matchStudent (text, students) {
  const low = ' ' + String(text || '').toLocaleLowerCase('tr-TR') + ' ';
  const has = w => new RegExp('(^|[^\\p{L}])' + reEsc(w) + '(?=[^\\p{L}]|$)', 'u').test(low);
  const act = students.filter(s => s.active);
  const full = act.filter(s => has(s.name.toLocaleLowerCase('tr-TR')));
  if (full.length) return full.sort((a, b) => b.name.length - a.name.length)[0];
  const first = act.filter(s => { const f = s.name.toLocaleLowerCase('tr-TR').split(/\s+/)[0]; return f.length >= 3 && has(f); });
  return first.length === 1 ? first[0] : null;
}
/** WhatsApp için telefon: 0532… / 532… → 90532… */
function waPhone (p) {
  let d = String(p || '').replace(/\D/g, '');
  if (d.startsWith('00')) d = d.slice(2);
  if (d.length === 11 && d.startsWith('0')) d = '9' + d;
  else if (d.length === 10 && d.startsWith('5')) d = '90' + d;
  return d.length >= 10 ? d : '';
}
function initials (name) {
  const p = String(name || '?').trim().split(/\s+/);
  return (p[0][0] + (p.length > 1 ? p[p.length - 1][0] : '')).toLocaleUpperCase('tr-TR');
}
function hueOf (s) { let h = 0; for (const c of String(s)) h = (h * 31 + c.codePointAt(0)) % 360; return h; }

// ── Hatırlatma listesi (Android'e ve web zamanlayıcısına gider) ─
function startMs (t, s, settings) { return msAt(s, t.allDay ? settings.allDayTime : t.time); }

function remBody (t, s, off) {
  let when;
  if (off === 0) when = t.allDay ? 'Bugün' : 'Şimdi başlıyor';
  else if (t.allDay && off === 1440) when = 'Yarın';
  else when = `${durLabel(off)} sonra`;
  const parts = [when];
  if (!t.allDay) parts.push(t.time + (t.endTime ? '–' + t.endTime : ''));
  else if (off >= 1440) parts.push(shortDate(s));
  if (t.place) parts.push('📍 ' + t.place);
  let b = parts.join(' · ');
  if (t.note) b += '\n' + t.note.slice(0, 300);
  return b;
}

function buildAlarms (tasks, settings, nowMs = Date.now(), extras = {}) {
  const out = [];
  const end = nowMs + HORIZON_DAYS * 864e5;
  const t0 = todayStr(new Date(nowMs));
  const last = addDays(t0, HORIZON_DAYS + 8); // 1 hafta önceden hatırlatmalar için pay
  for (const t of tasks) {
    if (!t.rem.length) continue;
    const occ = [];
    if (t.rep === 'none') { if (t.date >= t0 && t.date <= last) occ.push(t.date); } else {
      for (let s = t.date > t0 ? t.date : t0; s <= last && (!t.until || s <= t.until); s = addDays(s, 1)) {
        if (occursOn(t, s)) occ.push(s);
      }
    }
    for (const s of occ) {
      if (isDone(t, s)) continue;
      const start = startMs(t, s, settings);
      for (const off of t.rem) {
        const at = start - off * 60000;
        if (at <= nowMs || at > end) continue;
        out.push({ id: `${t.id}|${s}|${off}`, at, task: t.id, date: s, kind: 'rem',
          title: `${CAT[t.cat].ikon} ${t.title}`, body: remBody(t, s, off) });
      }
    }
  }
  if (settings.summary && isHm(settings.summaryTime)) {
    for (let i = 0; i <= SUMMARY_DAYS; i++) {
      const s = addDays(t0, i); const at = msAt(s, settings.summaryTime);
      if (at <= nowMs) continue;
      const items = itemsOn(tasks, s).filter(x => !isDone(x.t, s));
      if (!items.length) continue;
      const lines = items.slice(0, 6).map(x => `${showsAllDay(x.t, s) ? 'Tüm gün' : x.t.time} · ${x.t.title}`);
      if (items.length > 6) lines.push(`+${items.length - 6} plan daha`);
      out.push({ id: 'ozet|' + s, at, task: '', date: s, kind: 'summary',
        title: `☀️ Bugün ${items.length} planın var`, body: lines.join('\n') });
    }
  }
  // Ayın belirli gününde borcu olan öğrencileri hatırlat
  const debts = extras.debts || [];
  if (settings.payRemind && debts.length && isHm(settings.payTime)) {
    const day = Math.min(Math.max(Number(settings.payDay) || 1, 1), 28);
    const d = new Date(nowMs);
    for (let k = 0; k < 2; k++) {
      const s = ymd(new Date(d.getFullYear(), d.getMonth() + k, day));
      const at = msAt(s, settings.payTime);
      if (at <= nowMs || at > end) continue;
      const total = debts.reduce((a, x) => a + x.amount, 0);
      const lines = debts.slice(0, 6).map(x => `${x.name} · ${fmtTL(x.amount)}`);
      if (debts.length > 6) lines.push(`+${debts.length - 6} öğrenci daha`);
      out.push({ id: 'odeme|' + s, at, task: '@ucret', date: s, kind: 'summary',
        title: `💰 ${debts.length} öğrencinin ödemesi bekliyor (${fmtTL(total)})`, body: lines.join('\n') });
      break;
    }
  }
  out.sort((a, b) => a.at - b.at);
  return out.slice(0, MAX_ALARMS);
}

// ── Hızlı ekleme: "yarın 15:00 dişçi randevusu" → plan ────────
const MONTH_KEYS = ['ocak', 'şubat', 'mart', 'nisan', 'mayıs', 'haziran', 'temmuz', 'ağustos', 'eylül', 'ekim', 'kasım', 'aralık'];
const DAY_KEYS = ['pazar', 'pazartesi', 'salı', 'çarşamba', 'perşembe', 'cuma', 'cumartesi']; // getDay() sırası
const DAY_ORDER = [1, 6, 3, 4, 2, 5, 0]; // pazartesi/cumartesi önce denensin (pazar/cuma ile karışmasın)
const DAY_SUFFIX = /^(|ye|ya|yi|yı|günü|gunu|leri|ları|dan|den|da|de|ki)$/;
const MONTH_SUFFIX = /^(|ta|te|da|de|ın|in|un|ün|a|e|ya|ye)$/;
const NUM_SUFFIX = '(?:d[ae]|t[ae]|e|a|ye|ya|dan|den|tan|ten)';
// Sıra önemli: açık sözcükler ("randevu", "toplantı"...) önce, ipuçları sonra. Sonu boşluklu kök = tam sözcük.
const CAT_STEMS = [
  ['dogum', ['doğum gün', 'doğumgün', 'yıldönüm', 'yıl dönüm']],
  ['randevu', ['randevu']],
  ['toplanti', ['toplantı']],
  ['ders', ['ders', 'sınav', 'etüt', 'özel ders']],
  ['gezi', ['gezi', 'tatil', 'seyahat']],
  ['toplanti', ['görüşme', 'meeting', 'zoom ', 'teams ', 'sunum', 'mülakat']],
  ['randevu', ['doktor', 'dişçi', 'diş ', 'hastane', 'kuaför', 'berber', 'muayene', 'veteriner', 'avukat', 'tahlil', 'aşı ', 'aşısı', 'noter', 'klinik']],
  ['ders', ['kurs', 'etüt', 'ödev', 'okul', 'quiz', 'seminer', 'konferans', 'final ', 'finali', 'vize sınav', 'lab ']],
  ['gezi', ['uçuş', 'uçak', 'otobüs', 'tren ', 'treni', 'otel', 'piknik', 'kamp', 'yolculuk', 'havaalan', 'havalimanı', 'tur ', 'turu ', 'müze']],
  ['gorev', ['alışveriş', 'market', 'fatura', 'ödeme', 'öde ', 'temizlik', 'teslim', 'spor', 'antrenman', 'çamaşır', 'kira', 'yatır', 'gönder', 'ara ', 'bitir', 'hazırla']],
];
const PERIODS = { sabah: 'sabah', sabahı: 'sabah', öğle: 'öğle', öğlen: 'öğle', öğleyin: 'öğle', akşam: 'akşam', akşamı: 'akşam', akşama: 'akşam', akşamüstü: 'akşam', gece: 'gece', gecesi: 'gece', geceleyin: 'gece' };
const PERIOD_DEFAULT = { sabah: '09:00', öğle: '12:00', öğleden: '14:00', akşam: '19:00', gece: '22:00' };
const FILLER = new Set(['saat', 'de', 'da', 'ile', 'için', '-', '–', 'arası', 'arasında', 'kadar', 'at', 've']);
const reEsc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function guessCat (text) {
  const s = ' ' + String(text || '').toLocaleLowerCase('tr-TR') + ' ';
  for (const [id, stems] of CAT_STEMS) {
    for (const st of stems) {
      const whole = st.endsWith(' ');
      const re = new RegExp('(^|[\\s,.;:!?(])' + reEsc(st.trim()) + (whole ? '(?=[\\s,.;:!?)])' : ''), 'u');
      if (re.test(s)) return id;
    }
  }
  return null;
}

const hm = (h, m) => `${pad(h)}:${pad(m)}`;
function applyPeriod (h, p) {
  if (p === 'öğle') return h <= 6 ? h + 12 : h;          // öğlen 1 → 13
  if (p === 'öğleden' || p === 'akşam') return h < 12 ? h + 12 : h;
  if (p === 'gece') return h === 12 ? 0 : (h >= 8 && h < 12 ? h + 12 : h); // gece 11 → 23, gece 2 → 02
  return h === 12 && p === 'sabah' ? 0 : h;
}
function monthDate (y, mo, d) { return `${y}-${pad(mo + 1)}-${pad(Math.min(Math.max(d, 1), daysInMonth(y, mo)))}`; }

function parseQuick (text, base, now = new Date()) {
  const raw = String(text || '').trim().split(/\s+/).filter(Boolean);
  const low = raw.map(w => w.toLocaleLowerCase('tr-TR').replace(/[,;!?]+$/, ''));
  const at = k => low[k] || '';
  const stem = w => w.replace(/['’].*$/, ''); // "15'te" → "15", "cuma'ya" → "cuma"
  const used = new Set();
  const use = (...ix) => ix.forEach(k => { if (k >= 0 && k < low.length) used.add(k); });
  const t0 = todayStr(now);
  const res = { title: '', date: null, time: null, endTime: null, rep: 'none', cat: null, allDay: true };
  let period = null; // sabah / öğle / öğleden / akşam / gece
  let weekday = null; // getDay()
  let nextWeek = false;
  const setDate = s => { if (!res.date) res.date = s; };

  const timeTok = w => { // 14:30, 14.30, 14:30'da
    const m = stem(w).match(new RegExp('^(\\d{1,2})[:.](\\d{2})' + NUM_SUFFIX + '?$'));
    return m && +m[1] <= 24 && +m[2] <= 59 ? { h: +m[1] % 24, m: +m[2] } : null;
  };
  const hourTok = w => { // 15'te, 9'da
    const m = w.match(new RegExp('^(\\d{1,2})[\'’]' + NUM_SUFFIX + '$'));
    return m && +m[1] <= 24 ? { h: +m[1] % 24, m: 0 } : null;
  };
  const dayName = w => {
    const s = stem(w);
    for (const d of DAY_ORDER) if (s.startsWith(DAY_KEYS[d]) && DAY_SUFFIX.test(s.slice(DAY_KEYS[d].length))) return d;
    return null;
  };
  const monthName = w => {
    const s = stem(w);
    for (let k = 0; k < 12; k++) if (s.startsWith(MONTH_KEYS[k]) && MONTH_SUFFIX.test(s.slice(MONTH_KEYS[k].length))) return k;
    return null;
  };
  // k konumunda (zamandan hemen önce) bir gün dilimi var mı? "akşam 8", "öğleden sonra 3"
  const periodAt = k => {
    if (at(k) === 'sonra' && at(k - 1) === 'öğleden') return { p: 'öğleden', ix: [k - 1, k] };
    return PERIODS[at(k)] ? { p: PERIODS[at(k)], ix: [k] } : null;
  };

  for (let i = 0; i < low.length; i++) {
    if (used.has(i)) continue;
    const w = low[i]; const s = stem(w); const nx = at(i + 1);

    // ── Tekrar ──
    if (s === 'hergün' || (s === 'her' && /^gün/.test(nx))) { res.rep = 'daily'; use(i, s === 'her' ? i + 1 : -1); continue; }
    if ((s === 'hafta' && /^içi/.test(nx)) || s === 'haftaiçi') {
      res.rep = 'weekdays'; use(i); if (s === 'hafta') use(i + 1);
      if (at(i - 1) === 'her') use(i - 1);
      const k = s === 'hafta' ? i + 2 : i + 1;
      if (at(k) === 'her' && /^gün/.test(at(k + 1))) use(k, k + 1);
      continue;
    }
    if (s === 'her') {
      if (/^hafta/.test(nx) && !/^içi/.test(at(i + 2))) { res.rep = 'weekly'; use(i, i + 1); continue; }
      if (nx === 'ay' || nx === 'ayın') { res.rep = 'monthly'; use(i, i + 1); continue; }
      if (/^(yıl|sene)/.test(nx)) { res.rep = 'yearly'; use(i, i + 1); continue; }
      const d = dayName(nx);
      if (d !== null) { res.rep = 'weekly'; weekday = d; use(i, i + 1); continue; }
      if (PERIODS[nx]) { res.rep = 'daily'; use(i); continue; } // "her sabah"
    }

    // ── Göreli günler ──
    if (/^bugün/.test(s)) { setDate(t0); use(i); continue; }
    if (s === 'bu' && PERIODS[nx]) { setDate(t0); use(i); continue; } // "bu akşam"
    if (s === 'bu' && dayName(nx) !== null) { use(i); continue; }   // "bu cuma"
    if (s === 'yarından' && nx === 'sonra') { setDate(addDays(t0, 2)); use(i, i + 1); continue; }
    if (/^yarın/.test(s)) { setDate(addDays(t0, 1)); use(i); continue; }
    if ((s === 'öbür' || s === 'ertesi') && /^gün/.test(nx)) { setDate(addDays(t0, 2)); use(i, i + 1); continue; }
    if (s === 'öbürgün') { setDate(addDays(t0, 2)); use(i); continue; }
    if (s === 'haftaya' || ((s === 'gelecek' || s === 'önümüzdeki') && /^hafta/.test(nx))) {
      nextWeek = true; use(i); if (s !== 'haftaya') use(i + 1);
      if (dayName(at(s === 'haftaya' ? i + 1 : i + 2)) === null) setDate(addDays(t0, 7));
      continue;
    }
    if (/^\d{1,3}$/.test(s) && /^(gün|hafta|ay)$/.test(nx) && at(i + 2) === 'sonra') {
      setDate(addDays(t0, +s * (nx === 'gün' ? 1 : nx === 'hafta' ? 7 : 30))); use(i, i + 1, i + 2); continue;
    }

    // ── Gün adı ──
    const dn = dayName(w);
    if (dn !== null && weekday === null) { weekday = dn; use(i); continue; }

    // ── Açık tarih ──
    if (/^\d{4}-\d{2}-\d{2}$/.test(s) && isYmd(s)) { setDate(s); use(i); continue; }
    let m = s.match(/^(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?$/);
    // "25.12" tarihtir; "14.30" (ikinci kısım > 12) ya da "saat 10.11" saattir
    if (m && (m[3] !== undefined || (+m[2] <= 12 && at(i - 1) !== 'saat'))) {
      const d = +m[1]; const mo = +m[2] - 1;
      let y = m[3] === undefined ? now.getFullYear() : +m[3] < 100 ? 2000 + +m[3] : +m[3];
      if (d >= 1 && d <= 31 && mo >= 0 && mo < 12) {
        let ds = monthDate(y, mo, d);
        if (m[3] === undefined && ds < t0) { y++; ds = monthDate(y, mo, d); }
        setDate(ds); use(i); continue;
      }
    }
    if (/^\d{1,2}$/.test(s) && monthName(nx) !== null) { // 25 aralık [2027]
      const mo = monthName(nx); let y = now.getFullYear(); let n = 2;
      if (/^\d{4}$/.test(stem(at(i + 2)))) { y = +stem(at(i + 2)); n = 3; }
      let ds = monthDate(y, mo, +s);
      if (n === 2 && ds < t0) ds = monthDate(y + 1, mo, +s);
      setDate(ds); use(i, i + 1, n === 3 ? i + 2 : -1); continue;
    }

    // ── Saat ──
    m = s.match(/^(\d{1,2})[:.](\d{2})[-–](\d{1,2})[:.](\d{2})$/); // 14:00-15:30
    if (m && !res.time && +m[1] <= 24 && +m[3] <= 24) {
      res.time = hm(+m[1] % 24, Math.min(+m[2], 59)); res.endTime = hm(+m[3] % 24, Math.min(+m[4], 59)); use(i); continue;
    }
    let ti = i; // saati taşıyan sözcüğün yeri
    let tm = timeTok(w) || hourTok(w);
    let hourOnly = !!tm && !timeTok(w);
    if (!tm && s === 'saat') {
      tm = timeTok(nx) || hourTok(nx) || (/^\d{1,2}$/.test(nx) && +nx <= 24 ? { h: +nx % 24, m: 0 } : null);
      if (tm) { hourOnly = !timeTok(nx); ti = i + 1; }
    }
    if (!tm && /^\d{1,2}$/.test(s) && +s >= 1 && +s <= 12 && periodAt(i - 1)) { tm = { h: +s, m: 0 }; hourOnly = true; }
    if (tm && !res.time) {
      const pre = periodAt(i - 1);
      const post = PERIODS[at(ti + 1)] && !/^yeme/.test(at(ti + 2)) ? { p: PERIODS[at(ti + 1)], ix: [ti + 1] } : null;
      const pp = pre || post;
      if (pp) { period = pp.p; use(...pp.ix); }
      let h = tm.h;
      if (period) h = applyPeriod(h, period);
      else if (hourOnly && h >= 1 && h <= 6) h += 12; // "saat 3" çoğunlukla 15:00 demek
      res.time = hm(h, tm.m); use(i, ti);
      // Bitiş: "14:00 - 15:30", "14:00 ile 15:30 arası", "14'ten 16'ya kadar"
      let j = ti + 1; while (used.has(j)) j++;
      let e = null; let ei = -1;
      if (['-', '–', 'ile'].includes(at(j))) ei = j + 1;
      else if (new RegExp('(dan|den|tan|ten)$').test(at(ti))) ei = j;
      if (ei >= 0) e = timeTok(at(ei)) || hourTok(at(ei)) || (/^\d{1,2}$/.test(at(ei)) && +at(ei) <= 24 ? { h: +at(ei) % 24, m: 0 } : null);
      if (e) {
        let eh = e.h;
        if (period) eh = applyPeriod(eh, period);
        else if (eh < h && eh + 12 > h && eh + 12 <= 23) eh += 12;
        res.endTime = hm(eh, e.m); use(ei, ei === j ? -1 : j);
        if (/^(arası|arasında|kadar)$/.test(at(ei + 1))) use(ei + 1);
      }
      continue;
    }

    // ── Saatsiz gün dilimi: "yarın akşam", "bu sabah", "öğleden sonra" ──
    if (s === 'öğleden' && nx === 'sonra') { if (!period) period = 'öğleden'; use(i, i + 1); continue; }
    if (PERIODS[s] && !period && !/^yeme/.test(nx)) {
      const afterDate = used.has(i - 1) || /^(yarın|bugün)/.test(at(i - 1)) || dayName(at(i - 1)) !== null;
      const nextIsHour = /^\d{1,2}$/.test(nx);
      if (!nextIsHour && (afterDate || i === low.length - 1)) { period = PERIODS[s]; use(i); }
    }
  }

  // Gün adı → tarih
  if (weekday !== null) {
    if (nextWeek) {
      const monday = addDays(t0, 8 - isoDow(parseYmd(t0)));
      res.date = addDays(monday, (weekday + 6) % 7);
    } else if (!res.date) {
      let d = (weekday - parseYmd(t0).getDay() + 7) % 7;
      if (d === 0 && res.rep === 'none') d = 7; // "cuma" (bugün cumaysa) → gelecek cuma
      res.date = addDays(t0, d);
    }
  }
  if (!res.time && period) res.time = PERIOD_DEFAULT[period];
  if (!res.date) {
    res.date = res.rep === 'none' && base ? base : t0;
    // Gün söylenmediyse ve saat bugün geçtiyse yarına al
    if (res.date === t0 && res.rep === 'none' && res.time && msAt(t0, res.time) <= now.getTime()) res.date = addDays(t0, 1);
  }
  if (res.rep === 'weekdays') while ([0, 6].includes(parseYmd(res.date).getDay())) res.date = addDays(res.date, 1);

  // Başlık: kullanılmayan sözcükler, asıl yazımıyla
  const rest = raw.filter((_, k) => !used.has(k));
  while (rest.length && FILLER.has(rest[0].toLocaleLowerCase('tr-TR'))) rest.shift();
  while (rest.length && FILLER.has(rest[rest.length - 1].toLocaleLowerCase('tr-TR'))) rest.pop();
  const title = rest.join(' ').replace(/^[,;:\-–\s]+|[,;:\-–\s]+$/g, '');
  res.cat = guessCat(text) || 'diger';
  res.title = title ? title.charAt(0).toLocaleUpperCase('tr-TR') + title.slice(1) : CAT[res.cat].ad;
  res.allDay = !res.time;
  return res;
}

if (typeof module === 'object' && module.exports) {
  module.exports = {
    CATS, CAT, REMS, REPS, MONTHS, DAYS, DAYS_SHORT, DEFAULT_SETTINGS, HORIZON_DAYS, MAX_ALARMS,
    ymd, parseYmd, addDays, todayStr, daysBetween, msAt, isYmd, isHm, longDate, shortDate, relDay, durLabel,
    normalize, validTask, uid, occursOn, isDone, isMultiDay, showsAllDay, itemsOn, overdue, repLabel, remShort,
    buildAlarms, remBody, parseQuick, guessCat,
    PAY_METHODS, parseMoney, money, fmtTL, normStudent, validStudent, normPayment, validPayment, normLesson, validLesson,
    lessonFee, balanceOf, monthStats, ledgerOf, matchStudent, waPhone, initials, hueOf,
  };
}
