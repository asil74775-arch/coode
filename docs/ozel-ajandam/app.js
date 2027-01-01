/* Özel Ajandam — arayüz. Planlar yalnızca bu cihazda (localStorage) saklanır.
   Android uygulamasında window.AjandamAndroid köprüsüyle, uygulama kapalıyken de bildirim kurulur.
   Tarayıcıda hatırlatmalar sayfa açıkken çalışır. Ortak mantık core.js'de. */
'use strict';

const NATIVE = window.AjandamAndroid || null;
const STORE = 'ozel-ajandam.v1';
const APK_URL = 'https://github.com/asil74775-arch/coode/releases/download/ozel-ajandam/OzelAjandam.apk';
const IS_ANDROID_BROWSER = !NATIVE && /Android/i.test(navigator.userAgent);

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const native = (fn, ...a) => { try { return NATIVE && typeof NATIVE[fn] === 'function' ? NATIVE[fn](...a) : undefined; } catch (e) { console.error(fn, e); } };

// ── Veri ─────────────────────────────────────────────────────
function cleanSettings (s) {
  s = Object.assign({}, DEFAULT_SETTINGS, s && typeof s === 'object' ? s : {});
  if (!['auto', 'light', 'dark'].includes(s.theme)) s.theme = 'auto';
  if (!isHm(s.summaryTime)) s.summaryTime = DEFAULT_SETTINGS.summaryTime;
  if (!isHm(s.allDayTime)) s.allDayTime = DEFAULT_SETTINGS.allDayTime;
  s.summary = !!s.summary; s.webBanner = s.webBanner !== false;
  s.defRem = Array.isArray(s.defRem) ? s.defRem.map(Number).filter(n => REMS.some(r => r[0] === n)) : [15];
  s.defFee = money(s.defFee) || 0;
  s.lessonMin = [30, 40, 45, 50, 60, 75, 90, 120].includes(+s.lessonMin) ? +s.lessonMin : 60;
  s.payRemind = s.payRemind !== false;
  s.payDay = Math.min(Math.max(parseInt(s.payDay, 10) || 1, 1), 28);
  if (!isHm(s.payTime)) s.payTime = DEFAULT_SETTINGS.payTime;
  return s;
}
function load () {
  let d = null;
  try { d = JSON.parse(localStorage.getItem(STORE)); } catch (e) { /* bozuk kayıt: boş başla */ }
  return fromData(d || {});
}
// Kayıt/yedek nesnesinden temiz veri (eski sürüm yedeklerinde yalnız tasks olabilir)
function fromData (d) {
  const arr = (k, ok, norm) => Array.isArray(d[k]) ? d[k].filter(ok).map(norm) : [];
  return {
    tasks: arr('tasks', validTask, normalize),
    students: arr('students', validStudent, normStudent),
    payments: arr('payments', validPayment, normPayment),
    lessons: arr('lessons', validLesson, normLesson),
    voice: Array.isArray(d.voice) ? d.voice.filter(v => v && v.id && v.owner).map(v => ({ id: String(v.id), owner: String(v.owner), at: Number(v.at) || Date.now(), dur: Number(v.dur) || 0, mime: String(v.mime || '') })) : [],
    settings: cleanSettings(d.settings),
  };
}
let db = load();
function persist () {
  try { localStorage.setItem(STORE, JSON.stringify(db)); } catch (e) { toast('Kaydedilemedi: cihazda yer kalmamış olabilir.'); }
  scheduleSync();
}
const findTask = id => db.tasks.find(t => t.id === id);
const findStudent = id => id ? db.students.find(x => x.id === id) : null;
const byName = (a, b) => a.name.localeCompare(b.name, 'tr');

// ── Durum ────────────────────────────────────────────────────
const st = {
  view: 'gun', sel: todayStr(), month: todayStr().slice(0, 7), today: todayStr(),
  cat: 'all', q: '', edit: null, formCat: 'ders', formRems: [], catTouched: false, formId: null, autoTitle: '', autoEnd: '',
};

// ── Tema ─────────────────────────────────────────────────────
function applyTheme () {
  const t = db.settings.theme;
  const sysDark = NATIVE ? !!native('isDark') : matchMedia('(prefers-color-scheme: dark)').matches;
  const dark = t === 'dark' || (t === 'auto' && sysDark);
  document.documentElement.classList.toggle('dark', dark);
  const bg = dark ? '#160F18' : '#F9F5F9';
  $('meta[name=theme-color]').content = bg;
  native('setBars', bg, dark);
}
window.ajandamTheme = applyTheme;
if (!NATIVE) matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyTheme);

// ── Görünümler ───────────────────────────────────────────────
function show (view) {
  st.view = view;
  for (const v of ['gun', 'takvim', 'ogrenci', 'liste', 'ayar']) $('#v-' + v).hidden = v !== view;
  $$('.tabs button').forEach(b => b.dataset.view === view ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current'));
  $('#fab').hidden = view === 'ayar';
  render();
  window.scrollTo(0, 0);
}
function render () {
  if (st.view === 'gun') renderDay();
  else if (st.view === 'takvim') renderCal();
  else if (st.view === 'liste') renderList();
  else if (st.view === 'ogrenci') renderStudents();
  else renderSettings();
}
function selectDay (s) { st.sel = s; st.month = s.slice(0, 7); render(); }

function relLabel (s) {
  const r = relDay(s); if (r) return r;
  const n = daysBetween(todayStr(), s);
  return n > 0 ? `${n} gün sonra` : `${-n} gün önce`;
}

function cardHTML (t, s, opt = {}) {
  const c = CAT[t.cat]; const done = isDone(t, s);
  const time = showsAllDay(t, s) ? '<b>Tüm</b><span>gün</span>' : `<b>${t.time}</b>${t.endTime ? `<span>${t.endTime}</span>` : ''}`;
  const meta = [];
  if (opt.date) meta.push(`<span class="tag">${esc(relDay(s) || shortDate(s))}</span>`);
  const stu = t.cat === 'ders' && findStudent(t.student);
  if (stu) meta.push(`<span class="tag">🎓 ${esc(stu.name)}</span>`); else meta.push(`<span class="tag">${c.ad}</span>`);
  if (stu || t.fee != null) { const f = lessonFee(t, stu, db.settings); if (f) meta.push(`<span>💰 ${fmtTL(f)}</span>`); }
  const vn = db.voice.filter(v => v.owner === 't:' + t.id).length;
  if (vn) meta.push(`<span>🎙️ ${vn}</span>`);
  if (isMultiDay(t)) meta.push(`<span>🗓 ${daysBetween(t.date, s) + 1}/${daysBetween(t.date, t.endDate) + 1}. gün</span>`);
  if (t.place) meta.push(`<span>📍 ${esc(t.place)}</span>`);
  if (t.rep !== 'none') meta.push(`<span>🔁 ${esc(repLabel(t))}</span>`);
  if (t.rem.length) meta.push(`<span>🔔 ${esc(remShort(t.rem))}</span>`);
  return `<article class="card${done ? ' done' : ''}${opt.past ? ' past' : ''}" style="--c:${c.renk}" data-id="${esc(t.id)}" data-date="${s}" tabindex="0">
<div class="time">${time}</div>
<div class="body"><div class="title"><span class="ic" aria-hidden="true">${c.ikon}</span>${esc(t.title)}</div><div class="meta">${meta.join('')}</div></div>
<button class="check" data-act="done" aria-label="${esc(t.title)}: ${done ? 'yapılmadı olarak işaretle' : (t.cat === 'ders' ? 'ders yapıldı olarak işaretle' : 'tamamlandı olarak işaretle')}" aria-pressed="${done}"></button>
</article>`;
}

function greeting () {
  const h = new Date().getHours();
  return h < 5 ? 'İyi geceler 🌙' : h < 12 ? 'Günaydın ☀️' : h < 18 ? 'İyi günler 👋' : h < 22 ? 'İyi akşamlar 🌆' : 'İyi geceler 🌙';
}

function renderDay () {
  const s = st.sel; const t0 = todayStr(); const now = new Date();
  $('#g-hello').textContent = s === t0 ? greeting() : relLabel(s);
  $('#g-title').textContent = longDate(s);
  $('#g-today').hidden = s === t0;

  const monday = addDays(s, -((parseYmd(s).getDay() + 6) % 7));
  let w = '<button class="nav" data-week="-7" aria-label="Önceki hafta">‹</button>';
  for (let i = 0; i < 7; i++) {
    const x = addDays(monday, i); const d = parseYmd(x);
    const n = itemsOn(db.tasks, x).length;
    w += `<button class="day${x === s ? ' sel' : ''}${x === t0 ? ' today' : ''}${n ? ' has' : ''}" data-day="${x}" role="tab" aria-selected="${x === s}" aria-label="${longDate(x)}${n ? `, ${n} plan` : ''}"><small>${DAYS_SHORT[d.getDay()]}</small><b>${d.getDate()}</b><i></i></button>`;
  }
  $('#g-week').innerHTML = w + '<button class="nav" data-week="7" aria-label="Sonraki hafta">›</button>';

  const items = itemsOn(db.tasks, s);
  const doneN = items.filter(x => isDone(x.t, s)).length;
  const les = items.filter(x => x.t.cat === 'ders');
  const income = les.reduce((a, x) => a + lessonFee(x.t, findStudent(x.t.student), db.settings), 0);
  const lesTxt = les.length ? ` · 📚 ${les.length} ders${income ? ' · ' + fmtTL(income) : ''}` : '';
  $('#g-progress').innerHTML = items.length
    ? `<span>${items.length} plan · ${doneN} tamamlandı${lesTxt}</span><div class="bar" role="progressbar" aria-valuemin="0" aria-valuemax="${items.length}" aria-valuenow="${doneN}"><i style="width:${Math.round(doneN / items.length * 100)}%"></i></div>`
    : '';

  let notes = '';
  const od = s === t0 ? overdue(db.tasks) : [];
  if (od.length) notes += `<button class="notice" data-goto="liste"><span>⚠️ ${od.length} geciken plan var</span>›</button>`;
  if (IS_ANDROID_BROWSER && db.settings.webBanner) {
    notes += `<div class="notice info"><span>📱 Uygulama kapalıyken de hatırlatma almak için <a href="${APK_URL}">Android uygulamasını indir</a>.</span><button data-act="hide-banner" aria-label="Kapat">✕</button></div>`;
  }
  $('#g-overdue').innerHTML = notes;

  if (!items.length) {
    $('#g-list').innerHTML = `<div class="empty"><span class="big">🗓️</span><b>${s === t0 ? 'Bugün için plan yok' : 'Bu gün için plan yok'}</b>Yukarıya yazarak hızlıca ekleyebilir ya da + düğmesine basabilirsin.<br><button class="btn primary" data-new="${s}">Plan ekle</button></div>`;
    return;
  }
  const nowHm = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
  const nowLine = `<div class="now-line">Şimdi ${nowHm}</div>`;
  let html = ''; let placed = s !== t0;
  for (const x of items) {
    const allDay = showsAllDay(x.t, s);
    if (!placed && !allDay && x.t.time > nowHm) { html += nowLine; placed = true; }
    const past = s < t0 || (s === t0 && !allDay && (x.t.endTime || x.t.time) < nowHm);
    html += cardHTML(x.t, s, { past });
  }
  if (!placed && items.some(x => !showsAllDay(x.t, s))) html += nowLine;
  $('#g-list').innerHTML = html;
}

function renderCal () {
  const [y, m] = st.month.split('-').map(Number);
  $('#t-title').textContent = `${MONTHS[m - 1]} ${y}`;
  const first = `${st.month}-01`;
  const lead = (parseYmd(first).getDay() + 6) % 7;
  const cells = Math.ceil((lead + daysInMonth(y, m - 1)) / 7) * 7;
  const start = addDays(first, -lead); const t0 = todayStr();
  let html = '';
  for (let i = 0; i < cells; i++) {
    const s = addDays(start, i);
    const items = itemsOn(db.tasks, s);
    const cats = [...new Set(items.map(x => x.t.cat))].slice(0, 3);
    const cls = [s.slice(0, 7) !== st.month && 'out', s === t0 && 'today', s === st.sel && 'sel'].filter(Boolean).join(' ');
    html += `<button class="${cls}" data-day="${s}" aria-label="${longDate(s)}${items.length ? `, ${items.length} plan` : ''}" aria-pressed="${s === st.sel}">${parseYmd(s).getDate()}<span class="dots">${cats.map(c => `<i style="background:${CAT[c].renk}"></i>`).join('')}</span></button>`;
  }
  $('#t-grid').innerHTML = html;
  const items = itemsOn(db.tasks, st.sel);
  const r = relDay(st.sel);
  $('#t-day').textContent = `${r ? r + ' · ' : ''}${longDate(st.sel)}${items.length ? ` · ${items.length} plan` : ''}`;
  $('#t-list').innerHTML = items.length
    ? items.map(x => cardHTML(x.t, st.sel)).join('')
    : `<div class="empty"><b>Bu gün boş</b><button class="btn primary" data-new="${st.sel}">Bu güne plan ekle</button></div>`;
}

function renderList () {
  $('#l-cats').innerHTML = [`<button class="chip" data-cat="all" aria-pressed="${st.cat === 'all'}">Tümü</button>`]
    .concat(CATS.map(c => `<button class="chip" data-cat="${c.id}" aria-pressed="${st.cat === c.id}">${c.ikon} ${c.ad}</button>`)).join('');
  const q = st.q.trim().toLocaleLowerCase('tr');
  const match = t => (st.cat === 'all' || t.cat === st.cat) && (!q || `${t.title} ${t.place} ${t.note}`.toLocaleLowerCase('tr').includes(q));
  const t0 = todayStr(); let html = ''; let count = 0;
  const od = overdue(db.tasks).filter(match);
  if (od.length) html += `<h2 class="group-title warn">⚠️ Gecikenler <small>${od.length} plan</small></h2><div class="list">${od.map(t => cardHTML(t, t.date, { date: true })).join('')}</div>`;
  for (let i = 0; i <= 120 && count < 250; i++) {
    const s = addDays(t0, i);
    const items = itemsOn(db.tasks, s).filter(x => match(x.t));
    if (!items.length) continue;
    count += items.length;
    const r = relDay(s);
    html += `<h2 class="group-title">${r || DAYS[parseYmd(s).getDay()]} <small>${r ? longDate(s) : shortDate(s)}</small></h2><div class="list">${items.map(x => cardHTML(x.t, s)).join('')}</div>`;
  }
  if (!html) {
    const filtered = q || st.cat !== 'all';
    html = `<div class="empty"><span class="big">${filtered ? '🔍' : '🌤️'}</span><b>${filtered ? 'Eşleşen plan bulunamadı' : 'Önümüzdeki günlerde plan yok'}</b>${filtered ? '' : 'Yeni plan eklemek için + düğmesine bas.'}</div>`;
  }
  $('#l-list').innerHTML = html;
}

const remChips = sel => REMS.map(([v, l]) => `<button type="button" class="chip" data-rem="${v}" aria-pressed="${sel.includes(v)}">${l}</button>`).join('');

function renderSettings () {
  const S = db.settings;
  $('#a-summary').checked = S.summary;
  $('#a-summary-time').value = S.summaryTime;
  $('#a-summary-row').hidden = !S.summary;
  $('#a-allday-time').value = S.allDayTime;
  $('#a-defrem').innerHTML = remChips(S.defRem);
  $('#a-fee').value = S.defFee ? String(S.defFee).replace('.', ',') : '';
  $('#a-lmin').value = String(S.lessonMin);
  $('#a-pay').checked = S.payRemind;
  $('#a-payday').value = String(S.payDay);
  $('#a-pay-row').hidden = !S.payRemind;
  $$('#a-theme button').forEach(b => b.setAttribute('aria-checked', b.dataset.v === S.theme));
  renderNotif();
  const v = NATIVE ? native('version') : 'web';
  $('#a-about').innerHTML = `Özel Ajandam ${esc(v || '')} · ${db.tasks.length} plan · ${db.students.length} öğrenci<br>Planların yalnızca bu cihazda saklanır. Telefon değiştirmeden önce yedek almayı unutma.`;
}

function statusRow (title, desc, ok, okText, badText, btn) {
  return `<div class="row"><span><b>${title}</b>${desc ? `<small>${desc}</small>` : ''}</span>${ok ? `<span class="status ok">✓ ${okText}</span>` : btn ? `<button class="mini" data-act="${btn[0]}">${btn[1]}</button>` : `<span class="status bad">${badText}</span>`}</div>`;
}
function renderNotif () {
  let h = '';
  if (NATIVE) {
    let s = {}; try { s = JSON.parse(native('status') || '{}'); } catch (e) { /* yok say */ }
    h += statusRow('Bildirim izni', 'Hatırlatmaların görünmesi için gerekli', s.notif, 'Açık', 'Kapalı', ['perm', 'İzin ver']);
    h += statusRow('Tam zamanında hatırlatma', 'Bildirimin dakikası dakikasına gelmesi için', s.exact, 'Açık', 'Kapalı', ['exact', 'Ayarla']);
    h += statusRow('Pil kısıtlaması', 'Xiaomi, Huawei, Samsung gibi telefonlarda bildirimlerin gecikmemesi için', s.battery, 'Kaldırıldı', '', ['battery', 'Kaldır']);
    h += `<button class="row btn-row" data-act="test"><span><b>Deneme bildirimi gönder</b><small>5 saniye sonra gelir; uygulamayı kapatıp deneyebilirsin</small></span><span aria-hidden="true">🔔</span></button>`;
  } else {
    if (!('Notification' in window)) h += '<div class="row"><span><b>Bildirimler</b><small>Bu tarayıcı bildirim göstermiyor; hatırlatmalar sayfa içinde görünür.</small></span></div>';
    else {
      const p = Notification.permission;
      h += statusRow('Tarayıcı bildirimi', p === 'denied' ? 'Engellenmiş: tarayıcının site ayarlarından açabilirsin' : 'Sayfa açıkken hatırlatma bildirimi', p === 'granted', 'Açık', 'Engelli', p === 'default' ? ['perm', 'İzin ver'] : null);
    }
    h += `<div class="row"><span><b>Uygulama kapalıyken hatırlatma</b><small>Tarayıcıda hatırlatmalar yalnızca bu sayfa açıkken çalışır. Telefon kapalıyken bile bildirim için Android uygulamasını kur.</small></span><a class="mini" href="${APK_URL}">İndir</a></div>`;
    h += `<button class="row btn-row" data-act="test"><span><b>Deneme bildirimi</b><small>3 saniye sonra gelir</small></span><span aria-hidden="true">🔔</span></button>`;
  }
  $('#a-notif').innerHTML = h;
}

// ── Form ─────────────────────────────────────────────────────
function defaultTime (s) {
  if (s !== todayStr()) return '09:00';
  const h = new Date().getHours() + 1;
  return h <= 23 ? `${pad(h)}:00` : '23:30';
}
function renderFormCats () {
  $('#f-cats').innerHTML = CATS.map(c => `<button type="button" role="radio" class="chip cat" style="--c:${c.renk}" data-fcat="${c.id}" aria-checked="${st.formCat === c.id}">${c.ikon} ${c.ad}</button>`).join('');
}
function syncFormVisibility () {
  const allDay = $('#f-allday').checked; const rep = $('#f-rep').value;
  $('#f-times').hidden = allDay;
  $('#f-until-row').hidden = rep === 'none';
  $('#f-enddate-row').hidden = rep !== 'none';
  $('#f-lesson').hidden = st.formCat !== 'ders';
}
$('#a-lmin').innerHTML = [30, 40, 45, 50, 60, 75, 90, 120].map(n => `<option value="${n}">${n} dakika</option>`).join('');
$('#a-payday').innerHTML = Array.from({ length: 28 }, (_, i) => `<option value="${i + 1}">Her ayın ${i + 1}. günü</option>`).join('');
function fillStudentSelect (sel) {
  const list = db.students.filter(x => x.active || x.id === sel).sort(byName);
  $('#f-student').innerHTML = `<option value="">— Öğrenci seç —</option>` +
    list.map(x => `<option value="${esc(x.id)}">${esc(x.name)}${x.subject ? ' · ' + esc(x.subject) : ''}</option>`).join('') +
    `<option value="__new">➕ Yeni öğrenci ekle</option>`;
  $('#f-student').value = sel || '';
}
const addMin = (hhmm, m) => { const [h, mi] = hhmm.split(':').map(Number); const x = (h * 60 + mi + m) % 1440; return `${pad(Math.floor(x / 60))}:${pad(x % 60)}`; };
// Ders seçiliyse bitiş saatini ders süresine göre doldur (kullanıcı değiştirmediyse)
function autoEndTime () {
  if (st.formCat !== 'ders' || !isHm($('#f-time').value)) return;
  const e = $('#f-endtime');
  if (!e.value || e.value === st.autoEnd) { st.autoEnd = addMin($('#f-time').value, db.settings.lessonMin); e.value = st.autoEnd; }
}
function onStudentPick () {
  const v = $('#f-student').value;
  if (v === '__new') {
    $('#f-student').value = '';
    openStudentForm(null, id => { fillStudentSelect(id); onStudentPick(); });
    return;
  }
  const x = findStudent(v); if (!x) return;
  const title = $('#f-title');
  if (!title.value.trim() || title.value === st.autoTitle) { st.autoTitle = `${x.name} · ${x.subject || 'Ders'}`; title.value = st.autoTitle; }
  if (!$('#f-fee').value && x.fee) $('#f-fee').value = String(x.fee).replace('.', ',');
  $('#f-fee').placeholder = x.fee ? fmtTL(x.fee) : '0 ₺';
  autoEndTime();
}
$('#f-rep').innerHTML = REPS.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');

function openForm (t, s, pre) {
  st.edit = t ? { id: t.id, date: s || t.date } : null;
  st.catTouched = !!t;
  const base = s || st.sel;
  const f = t || Object.assign({ title: '', cat: 'ders', student: '', fee: null, date: base, endDate: '', allDay: false, time: defaultTime(base), endTime: '', place: '', note: '', rem: [...db.settings.defRem], rep: 'none', until: '' }, pre || {});
  $('#f-head').textContent = t ? 'Planı düzenle' : 'Yeni plan';
  $('#f-title').value = f.title;
  st.formCat = f.cat; renderFormCats();
  st.formId = t ? t.id : uid(); st.autoTitle = ''; st.autoEnd = '';
  fillStudentSelect(f.student || '');
  $('#f-fee').value = f.fee != null ? String(f.fee).replace('.', ',') : '';
  const fs = findStudent(f.student); $('#f-fee').placeholder = fs && fs.fee ? fmtTL(fs.fee) : '0 ₺';
  $('#f-voice').innerHTML = voiceListHTML('t:' + st.formId);
  $('#f-date').value = f.date;
  $('#f-allday').checked = f.allDay;
  $('#f-time').value = f.time || defaultTime(f.date);
  $('#f-endtime').value = f.endTime || '';
  $('#f-enddate').value = f.endDate || '';
  $('#f-rep').value = f.rep;
  $('#f-until').value = f.until || '';
  st.formRems = [...f.rem]; $('#f-rems').innerHTML = remChips(st.formRems);
  $('#f-place').value = f.place || ''; $('#f-note').value = f.note || '';
  $('#f-err').textContent = '';
  syncFormVisibility();
  if (t) {
    const d = st.edit.date;
    $('#f-occ').textContent = t.rep !== 'none' ? `🔁 ${repLabel(t)} tekrarlanır; değişiklikler tüm tekrarlara uygulanır. Açılan gün: ${longDate(d)}.` : '';
    $('#f-done').textContent = isDone(t, d) ? (t.cat === 'ders' ? '↩️ Yapılmadı' : '↩️ Tamamlanmadı') : (t.cat === 'ders' ? '✓ Ders yapıldı' : '✓ Tamamlandı');
    $('#f-actions').hidden = false;
  } else {
    $('#f-occ').textContent = '';
    $('#f-actions').hidden = true;
  }
  openOverlay('#sheet');
  $('#form').scrollTop = 0;
  if (!t && pre && pre.student) { st.autoTitle = $('#f-title').value; }
  if (!t) autoEndTime();
  if (!t && !pre && !db.students.length) setTimeout(() => $('#f-title').focus(), 260);
}

function submitForm (e) {
  e.preventDefault();
  const edit = st.edit;
  const studentId = st.formCat === 'ders' ? $('#f-student').value : '';
  const stu = findStudent(studentId);
  let title = $('#f-title').value.trim();
  if (!title && stu) title = `${stu.name} · ${stu.subject || 'Ders'}`;
  const date = $('#f-date').value;
  const allDay = $('#f-allday').checked;
  const time = $('#f-time').value; const endTime = $('#f-endtime').value;
  const rep = $('#f-rep').value;
  const endDate = rep === 'none' ? $('#f-enddate').value : '';
  const until = rep !== 'none' ? $('#f-until').value : '';
  const err = m => { $('#f-err').textContent = m; $('#form').scrollTop = 0; };
  if (!title) { $('#f-title').focus(); return err(st.formCat === 'ders' ? 'Bir öğrenci seç ya da başlık yaz.' : 'Bir başlık yaz.'); }
  const feeRaw = $('#f-fee').value.trim();
  if (studentId && feeRaw && money(feeRaw) === null) return err('Ders ücretini sayı olarak yaz (ör. 750).');
  if (!isYmd(date)) return err('Bir tarih seç.');
  if (!allDay && !isHm(time)) return err('Başlangıç saatini seç ya da "Tüm gün"ü aç.');
  if (endDate && endDate < date) return err('Bitiş tarihi başlangıçtan önce olamaz.');
  if (until && until < date) return err('Tekrar bitişi başlangıçtan önce olamaz.');
  const data = {
    title, cat: st.formCat, date, endDate, allDay, time: allDay ? '' : time, endTime: allDay ? '' : endTime,
    place: $('#f-place').value, note: $('#f-note').value, rem: st.formRems, rep, until, updated: Date.now(),
    student: studentId, fee: st.formCat === 'ders' && feeRaw ? money(feeRaw) : null,
  };
  if (edit) {
    const i = db.tasks.findIndex(t => t.id === edit.id);
    if (i < 0) return closeOverlay('#sheet');
    db.tasks[i] = normalize(Object.assign({}, db.tasks[i], data));
  } else {
    db.tasks.push(normalize(Object.assign({ id: st.formId || uid(), created: Date.now() }, data)));
    st.sel = date; st.month = date.slice(0, 7);
  }
  persist();
  closeOverlay('#sheet');
  render(); refreshPanel();
  toast(edit ? 'Değişiklikler kaydedildi' : `Eklendi: ${relDay(date) || shortDate(date)}${allDay ? '' : ' ' + time}`);
  if (data.rem.length) askWebPermission();
}

function setDone (t, s, done) {
  if (t.rep === 'none') t.done = done;
  else t.doneOn = done ? [...new Set([...t.doneOn, s])].sort() : t.doneOn.filter(x => x !== s);
  t.updated = Date.now();
  return syncLesson(t, s);
}
// Öğrencili ders "yapıldı" olunca ücret kaydı (o anki ücretle) eklenir, geri alınınca silinir
function syncLesson (t, s) {
  const i = db.lessons.findIndex(l => l.task === t.id && l.date === s);
  if (isDone(t, s) && t.cat === 'ders' && t.student && i < 0) {
    const l = normLesson({ id: uid(), student: t.student, task: t.id, date: s, fee: lessonFee(t, findStudent(t.student), db.settings), title: t.title });
    db.lessons.push(l);
    return l;
  }
  if (!isDone(t, s) && i >= 0) db.lessons.splice(i, 1);
  return null;
}
function toggleDone (id, s, quiet) {
  const t = findTask(id); if (!t) return;
  const l = setDone(t, s, !isDone(t, s));
  persist(); render(); refreshPanel();
  if (quiet || !isDone(t, s)) return;
  const stu = l && findStudent(l.student);
  toast(l ? `Ders yapıldı ✓${l.fee ? `\n${fmtTL(l.fee)} ${stu ? stu.name + ' bakiyesine' : 'bakiyeye'} eklendi` : ''}` : 'Tamamlandı 🎉',
    'Geri al', () => toggleDone(id, s, true));
}

async function deleteCurrent () {
  if (!st.edit) return;
  const { id, date } = st.edit; const t = findTask(id); if (!t) return;
  const before = JSON.stringify(db.tasks);
  if (t.rep !== 'none') {
    const r = await ask('Tekrarlanan plan', `“${t.title}” için neyi silelim?`,
      [['one', `Yalnızca ${shortDate(date)}`, 'ghost'], ['all', 'Tüm tekrarları', 'danger'], [null, 'Vazgeç', 'ghost']]);
    if (r === 'one') t.skip = [...new Set([...t.skip, date])].sort();
    else if (r === 'all') db.tasks = db.tasks.filter(x => x.id !== id);
    else return;
  } else db.tasks = db.tasks.filter(x => x.id !== id);
  persist();
  closeOverlay('#sheet');
  render();
  toast('Plan silindi', 'Geri al', () => { db.tasks = JSON.parse(before).map(normalize); persist(); render(); });
}

// ── Pencereler, bildirim çubuğu ──────────────────────────────
// Tarayıcıda geri tuşu formu kapatsın diye form açılınca geçmişe bir kayıt eklenir
// Açık pencereler üst üste binebilir (öğrenci paneli → plan formu → yeni öğrenci); geri tuşu en üsttekini kapatır.
let ignorePop = 0;
const layers = [];
function openOverlay (sel) {
  $(sel).hidden = false;
  if (!layers.includes(sel)) layers.push(sel);
  $(sel).style.zIndex = sel === '#dialog' ? 55 : 40 + layers.length; // en son açılan üstte
  $('#toast').hidden = true;
  document.body.style.overflow = 'hidden';
  if (!NATIVE && sel !== '#dialog') history.pushState({ overlay: sel }, '');
}
function closeOverlay (sel, fromHistory) {
  const el = $(sel); if (el.hidden) return;
  el.hidden = true;
  layers.splice(layers.indexOf(sel), 1);
  if (sel === '#sheet') st.edit = null;
  if (!layers.length) document.body.style.overflow = '';
  if (!NATIVE && sel !== '#dialog' && !fromHistory && history.state && history.state.overlay === sel) { ignorePop++; history.back(); }
}
function closeTop () {
  const top = layers[layers.length - 1];
  if (!top) return false;
  if (top === '#dialog') dialogDone(null); else closeOverlay(top);
  return true;
}
window.addEventListener('popstate', () => {
  if (ignorePop) { ignorePop--; return; }
  const top = layers[layers.length - 1];
  if (top === '#dialog') {
    dialogDone(null);
    const under = layers[layers.length - 1];
    if (under) history.pushState({ overlay: under }, ''); // alttaki form açık kalsın
  } else if (top) closeOverlay(top, true);
});

let dialogResolve = null;
function ask (title, msg, buttons) {
  $('#d-title').textContent = title;
  $('#d-msg').textContent = msg;
  $('#d-btns').innerHTML = buttons.map(([v, l, cls], i) => `<button class="btn ${cls || 'ghost'}" data-i="${i}">${esc(l)}</button>`).join('');
  $$('#d-btns button').forEach((b, i) => { b.onclick = () => dialogDone(buttons[i][0]); });
  openOverlay('#dialog');
  setTimeout(() => $('#d-btns button').focus(), 50);
  return new Promise(res => { dialogResolve = res; });
}
function dialogDone (v) {
  closeOverlay('#dialog');
  const r = dialogResolve; dialogResolve = null;
  if (r) r(v);
}

let toastTimer = 0;
function toast (msg, actLabel, act, ms = 4000) {
  const el = $('#toast'); const b = $('#toast-act');
  $('#toast-msg').textContent = msg;
  b.hidden = !actLabel; b.textContent = actLabel || '';
  b.onclick = () => { el.hidden = true; if (act) act(); };
  el.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => { el.hidden = true; }, ms);
}

// Android geri tuşu: önce açık pencere kapanır, sonra Gün sekmesine dönülür
window.ajandamBack = () => {
  if (recording()) { stopRec(false); return true; }
  if (closeTop()) return true;
  if (st.view !== 'gun') { show('gun'); return true; }
  return false;
};

// ── Hatırlatmalar ────────────────────────────────────────────
let alarms = []; let syncTimer = 0;
function scheduleSync () { clearTimeout(syncTimer); syncTimer = setTimeout(syncNow, 300); }
function syncNow () {
  clearTimeout(syncTimer);
  const debts = db.students.map(x => ({ name: x.name, amount: balanceOf(x.id, db.lessons, db.payments) }))
    .filter(x => x.amount > 0).sort((a, b) => b.amount - a.amount);
  alarms = buildAlarms(db.tasks, db.settings, Date.now(), { debts });
  if (NATIVE) native('sync', JSON.stringify(alarms));
}

// Bildirimdeki "Tamamlandı" düğmesine basılanları uygula
function takeNativeDone () {
  if (!NATIVE) return;
  let list = []; try { list = JSON.parse(native('takeDone') || '[]'); } catch (e) { /* yok say */ }
  let changed = false;
  for (const x of list) {
    const t = x && findTask(x.task); if (!t || !isYmd(x.date)) continue;
    if (!isDone(t, x.date)) { setDone(t, x.date, true); changed = true; }
  }
  if (changed) persist();
}

window.ajandamOpen = (task, date) => {
  while (closeTop()) { /* açık pencereleri kapat */ }
  if (task === '@ucret') { ost.seg = 'money'; return show('ogrenci'); }
  if (date && isYmd(date)) { st.sel = date; st.month = date.slice(0, 7); }
  show('gun');
  const t = task && findTask(task);
  if (t) openForm(t, isYmd(date) ? date : t.date);
};

function onResume () {
  takeNativeDone();
  const t0 = todayStr();
  if (st.today !== t0) { if (st.sel === st.today) { st.sel = t0; st.month = t0.slice(0, 7); } st.today = t0; }
  render(); refreshPanel();
  syncNow();
}
window.ajandamResume = onResume;
if (!NATIVE) document.addEventListener('visibilitychange', () => { if (!document.hidden) onResume(); });

// Tarayıcı: sayfa açıkken zamanı gelen hatırlatmaları göster
let lastCheck = Date.now();
function webTick () {
  const now = Date.now();
  if (now - lastCheck > 3600e3) lastCheck = now - 5 * 60e3; // uzun uykudan sonra yığılmasın
  for (const a of alarms) if (a.at > lastCheck && a.at <= now) webFire(a);
  lastCheck = now;
}
function webFire (a) {
  beep();
  toast(`🔔 ${a.title}\n${a.body.split('\n')[0]}`, a.task ? 'Aç' : null, a.task ? () => window.ajandamOpen(a.task, a.date) : null, 15000);
  if (!('Notification' in window) || Notification.permission !== 'granted') return;
  const opt = { body: a.body, tag: a.id, icon: 'icon-192.png', badge: 'icon-192.png', data: { task: a.task, date: a.date } };
  const plain = () => { try { new Notification(a.title, opt); } catch (e) { /* mobil Chrome yalnızca SW ile gösterir */ } };
  if (navigator.serviceWorker) navigator.serviceWorker.getRegistration().then(r => r ? r.showNotification(a.title, opt) : plain()).catch(plain);
  else plain();
}
function beep () {
  try {
    const ac = new (window.AudioContext || window.webkitAudioContext)();
    const o = ac.createOscillator(); const g = ac.createGain();
    o.connect(g); g.connect(ac.destination); o.frequency.value = 880;
    g.gain.setValueAtTime(0.0001, ac.currentTime);
    g.gain.exponentialRampToValueAtTime(0.2, ac.currentTime + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, ac.currentTime + 0.6);
    o.start(); o.stop(ac.currentTime + 0.65); setTimeout(() => ac.close(), 1000);
  } catch (e) { /* ses yok */ }
}
function askWebPermission () {
  if (NATIVE || !('Notification' in window) || Notification.permission !== 'default') return;
  Notification.requestPermission().then(() => { if (st.view === 'ayar') renderNotif(); }).catch(() => {});
}

// ── Yedekleme ────────────────────────────────────────────────
async function exportData () {
  toast('Yedek hazırlanıyor…');
  const clips = await exportClips();
  const text = JSON.stringify(Object.assign({ app: 'ozel-ajandam', version: 2, exported: new Date().toISOString() }, db, { clips }));
  const name = `ozel-ajandam-yedek-${todayStr()}.json`;
  if (NATIVE) {
    const r = native('saveFile', name, text);
    toast(r === 'downloads' ? `İndirilenler klasörüne kaydedildi:\n${name}` : r === 'shared' ? 'Yedeği nereye göndereceğini seç' : 'Yedek kaydedilemedi');
    return;
  }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  toast('Yedek dosyası indirildi');
}
async function importData (file) {
  let d;
  try { d = JSON.parse(await file.text()); } catch (e) { return toast('Dosya okunamadı. Özel Ajandam ya da Ajandam yedeği olduğundan emin ol.'); }
  if (Array.isArray(d)) d = { tasks: d };
  if (!d || typeof d !== 'object') return toast('Bu dosyada plan bulunamadı.');
  const inc = fromData(d);
  if (!inc.tasks.length && !inc.students.length) return toast('Bu dosyada plan ya da öğrenci bulunamadı.');
  const r = await ask('Yedekten geri yükle', `${inc.tasks.length} plan, ${inc.students.length} öğrenci, ${inc.lessons.length} ders kaydı, ${inc.payments.length} ödeme bulundu. Ne yapalım?`,
    [['merge', 'Mevcut verilerime ekle', 'primary'], ['replace', 'Mevcutları silip yedeği yükle', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (!r) return;
  if (r === 'replace') {
    const settings = d.settings ? inc.settings : db.settings;
    db = Object.assign(inc, { settings }); applyTheme();
  } else {
    for (const k of ['tasks', 'students', 'payments', 'lessons', 'voice']) {
      const byId = new Map(db[k].map(x => [x.id, x]));
      for (const x of inc[k]) { const old = byId.get(x.id); if (!old || (x.updated || 0) > (old.updated || 0)) byId.set(x.id, x); }
      db[k] = [...byId.values()];
    }
  }
  await importClips(d.clips);
  persist(); render();
  toast(`${inc.tasks.length} plan ve ${inc.students.length} öğrenci yüklendi`);
}

// ── Olaylar ──────────────────────────────────────────────────
document.addEventListener('click', e => {
  const el = e.target;
  const tab = el.closest('.tabs button'); if (tab) return show(tab.dataset.view);
  const check = el.closest('[data-act="done"]');
  const card = el.closest('.card');
  if (check && card) return toggleDone(card.dataset.id, card.dataset.date);
  if (card) { const t = findTask(card.dataset.id); return t && openForm(t, card.dataset.date); }
  const day = el.closest('[data-day]'); if (day) return selectDay(day.dataset.day);
  const wk = el.closest('[data-week]'); if (wk) return selectDay(addDays(st.sel, +wk.dataset.week));
  const nw = el.closest('[data-new]'); if (nw) return openForm(null, nw.dataset.new);
  const go = el.closest('[data-goto]'); if (go) return show(go.dataset.goto);
  const act = el.closest('[data-act]');
  if (act) {
    const a = act.dataset.act;
    if (a === 'hide-banner') { db.settings.webBanner = false; persist(); return renderDay(); }
    if (a === 'perm') { if (NATIVE) native('requestNotif'); else askWebPermission(); return; }
    if (a === 'exact') return native('openExactSettings');
    if (a === 'battery') return native('openBattery');
    if (a === 'test') {
      if (NATIVE) { native('test'); return toast('Deneme bildirimi 5 saniye içinde gelecek'); }
      askWebPermission();
      setTimeout(() => webFire({ id: 'test', title: '🔔 Özel Ajandam', body: 'Hatırlatmalar çalışıyor!', task: '', date: '' }), 3000);
      return toast('Deneme bildirimi 3 saniye içinde gelecek');
    }
  }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Enter' && e.target.classList && e.target.classList.contains('card')) {
    const t = findTask(e.target.dataset.id); if (t) openForm(t, e.target.dataset.date);
  }
  if (e.key === 'Escape') window.ajandamBack();
});

$('#fab').addEventListener('click', () => {
  if (st.view === 'ogrenci') return studentFab();
  openForm(null, st.view === 'liste' ? todayStr() : st.sel);
});
$('#g-today').addEventListener('click', () => selectDay(todayStr()));
$('#t-prev').addEventListener('click', () => { const [y, m] = st.month.split('-').map(Number); st.month = ymd(new Date(y, m - 2, 1)).slice(0, 7); renderCal(); });
$('#t-next').addEventListener('click', () => { const [y, m] = st.month.split('-').map(Number); st.month = ymd(new Date(y, m, 1)).slice(0, 7); renderCal(); });

// Gün görünümünde sağa/sola kaydırarak gün değiştir
(() => {
  let x0 = null; let y0 = 0;
  const v = $('#v-gun');
  v.addEventListener('touchstart', e => { if (e.target.closest('input,textarea')) return; x0 = e.touches[0].clientX; y0 = e.touches[0].clientY; }, { passive: true });
  v.addEventListener('touchend', e => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0; const dy = e.changedTouches[0].clientY - y0; x0 = null;
    if (Math.abs(dx) > 70 && Math.abs(dy) < 50) selectDay(addDays(st.sel, dx < 0 ? 1 : -1));
  }, { passive: true });
})();

// Hızlı ekle
$('#quick-in').addEventListener('input', () => {
  const v = $('#quick-in').value.trim();
  if (!v) { $('#quick-prev').textContent = ''; return; }
  const r = quickParse(v);
  const when = `${relDay(r.date) || shortDate(r.date)}${r.time ? ' ' + r.time + (r.endTime ? '–' + r.endTime : '') : ' · tüm gün'}`;
  const rep = r.rep !== 'none' ? ' · 🔁 ' + REPS.find(x => x[0] === r.rep)[1] : '';
  const who = r.student ? ` · 🎓 ${esc(findStudent(r.student).name)}` : '';
  $('#quick-prev').innerHTML = `${CAT[r.cat].ikon} <b>${esc(r.title)}</b> · ${esc(when)}${rep}${who}`;
});
$('#quick').addEventListener('submit', e => {
  e.preventDefault();
  const v = $('#quick-in').value.trim();
  if (!v) return openForm(null, st.sel);
  const r = quickParse(v);
  const birthday = r.cat === 'dogum';
  const t = normalize({
    id: uid(), title: r.title, cat: r.cat, date: r.date, allDay: r.allDay, time: r.time || '', endTime: r.endTime || '', student: r.student || '',
    rem: birthday && r.allDay ? [0, 1440] : [...db.settings.defRem], rep: birthday && r.rep === 'none' ? 'yearly' : r.rep,
  });
  db.tasks.push(t); persist();
  $('#quick-in').value = ''; $('#quick-prev').textContent = ''; $('#quick-in').blur();
  selectDay(t.date);
  toast(`Eklendi: ${t.title}\n${relDay(t.date) || shortDate(t.date)}${t.allDay ? ', tüm gün' : ' ' + t.time}`, 'Düzenle', () => { const x = findTask(t.id); if (x) openForm(x, x.date); });
  if (t.rem.length) askWebPermission();
});

// Hızlı eklemede öğrenci adı geçiyorsa: ders + öğrenci + ders süresi
function quickParse (v) {
  const r = parseQuick(v, st.sel);
  const x = matchStudent(v, db.students);
  if (x) {
    r.cat = 'ders'; r.student = x.id;
    const t = r.title.toLocaleLowerCase('tr-TR');
    const bare = t.replace(x.name.toLocaleLowerCase('tr-TR'), '').replace(x.name.split(/\s+/)[0].toLocaleLowerCase('tr-TR'), '')
      .replace(/\b(ile|dersi|ders|özel|ile)\b|['’]?(ın|in|un|ün|nın|nin|yla|yle|la|le)\b/gu, '').trim();
    if (!bare) r.title = `${x.name} · ${x.subject || 'Ders'}`;
  }
  if (r.cat === 'ders' && r.time && !r.endTime) r.endTime = addMin(r.time, db.settings.lessonMin);
  return r;
}

// Liste: arama ve süzgeç
$('#l-q').addEventListener('input', e => { st.q = e.target.value; renderList(); });
$('#l-cats').addEventListener('click', e => { const c = e.target.closest('[data-cat]'); if (c) { st.cat = c.dataset.cat; renderList(); } });

// Form olayları
$('#form').addEventListener('submit', submitForm);
$('#f-cancel').addEventListener('click', () => closeOverlay('#sheet'));
$('#sheet').addEventListener('click', e => { if (e.target === e.currentTarget) closeOverlay('#sheet'); });
$('#dialog').addEventListener('click', e => { if (e.target === e.currentTarget) dialogDone(null); });
$('#f-allday').addEventListener('change', syncFormVisibility);
$('#f-student').addEventListener('change', onStudentPick);
$('#f-time').addEventListener('change', autoEndTime);
$('#f-rep').addEventListener('change', syncFormVisibility);
$('#f-title').addEventListener('input', () => {
  if (st.catTouched) return;
  const c = guessCat($('#f-title').value);
  if (c && c !== st.formCat) { st.formCat = c; renderFormCats(); syncFormVisibility(); }
});
$('#f-cats').addEventListener('click', e => {
  const b = e.target.closest('[data-fcat]'); if (!b) return;
  st.formCat = b.dataset.fcat; st.catTouched = true; renderFormCats(); syncFormVisibility(); autoEndTime();
  if (!st.edit && st.formCat === 'dogum' && $('#f-rep').value === 'none') {
    $('#f-rep').value = 'yearly'; $('#f-allday').checked = true; syncFormVisibility();
  }
});
$('#f-rems').addEventListener('click', e => {
  const b = e.target.closest('[data-rem]'); if (!b) return;
  const v = +b.dataset.rem;
  st.formRems = st.formRems.includes(v) ? st.formRems.filter(x => x !== v) : [...st.formRems, v].sort((a, c) => a - c);
  b.setAttribute('aria-pressed', st.formRems.includes(v));
});
$('#f-done').addEventListener('click', () => {
  if (!st.edit) return;
  const { id, date } = st.edit;
  toggleDone(id, date, true);
  closeOverlay('#sheet');
});
$('#f-delete').addEventListener('click', deleteCurrent);

// Ayar olayları
$('#a-summary').addEventListener('change', e => { db.settings.summary = e.target.checked; persist(); renderSettings(); });
$('#a-summary-time').addEventListener('change', e => { if (isHm(e.target.value)) { db.settings.summaryTime = e.target.value; persist(); } });
$('#a-allday-time').addEventListener('change', e => { if (isHm(e.target.value)) { db.settings.allDayTime = e.target.value; persist(); } });
$('#a-defrem').addEventListener('click', e => {
  const b = e.target.closest('[data-rem]'); if (!b) return;
  const v = +b.dataset.rem; const S = db.settings;
  S.defRem = S.defRem.includes(v) ? S.defRem.filter(x => x !== v) : [...S.defRem, v].sort((a, c) => a - c);
  persist(); b.setAttribute('aria-pressed', S.defRem.includes(v));
});
$('#a-theme').addEventListener('click', e => {
  const b = e.target.closest('[data-v]'); if (!b) return;
  db.settings.theme = b.dataset.v; persist(); applyTheme(); renderSettings();
});
$('#a-fee').addEventListener('change', e => { db.settings.defFee = money(e.target.value) || 0; persist(); });
$('#a-lmin').addEventListener('change', e => { db.settings.lessonMin = +e.target.value; persist(); });
$('#a-pay').addEventListener('change', e => { db.settings.payRemind = e.target.checked; persist(); renderSettings(); });
$('#a-payday').addEventListener('change', e => { db.settings.payDay = +e.target.value; persist(); });
$('#a-export').addEventListener('click', exportData);
$('#a-import').addEventListener('change', e => { const f = e.target.files[0]; e.target.value = ''; if (f) importData(f); });
$('#a-wipe').addEventListener('click', async () => {
  if (!db.tasks.length) return toast('Silinecek plan yok');
  const r = await ask('Tüm planlar silinsin mi?', `${db.tasks.length} plan ve hatırlatmaları silinecek.`, [['yes', 'Evet, hepsini sil', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (r !== 'yes') return;
  const before = JSON.stringify(db.tasks);
  db.tasks = []; persist(); render();
  toast('Tüm planlar silindi', 'Geri al', () => { db.tasks = JSON.parse(before).map(normalize); persist(); render(); }, 8000);
});

// ── Başlangıç (ses.js ve ogrenci.js de yüklendikten sonra) ──
document.addEventListener('DOMContentLoaded', boot);
function boot () {
applyTheme();
takeNativeDone();
show('gun');
syncNow();
if (NATIVE) {
  let p = null; try { p = JSON.parse(native('pendingOpen') || 'null'); } catch (e) { /* yok say */ }
  if (p) window.ajandamOpen(p.task, p.date);
} else {
  setInterval(webTick, 15000);
  if ('serviceWorker' in navigator && location.protocol === 'https:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
    navigator.serviceWorker.addEventListener('message', e => { if (e.data && e.data.open) window.ajandamOpen(e.data.open.task, e.data.open.date); });
  }
}
// Her dakika: "şimdi" çizgisi, gece yarısı gün değişimi; yarım saatte bir hatırlatma ufkunu ilerlet
setInterval(() => {
  const t0 = todayStr();
  if (st.today !== t0) { onResume(); return; }
  if (st.view === 'gun' && $('#sheet').hidden) renderDay();
}, 60e3);
setInterval(syncNow, 30 * 60e3);
cleanupVoice();
}
