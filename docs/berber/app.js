/* Berber Randevu — Kloro web sürümü. Veriler tarayıcıda (localStorage) saklanır. */
(() => {
'use strict'

// ───────── Yardımcılar
const $ = (s, r = document) => r.querySelector(s)
const $$ = (s, r = document) => [...r.querySelectorAll(s)]
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c])
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2))
const pad = n => String(n).padStart(2, '0')
const dayKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
const parseDay = k => { const [y, m, d] = k.split('-').map(Number); return new Date(y, m - 1, d) }
const addDays = (k, n) => { const d = parseDay(k); d.setDate(d.getDate() + n); return dayKey(d) }
const hm = m => `${pad(Math.floor(m / 60))}:${pad(m % 60)}`
const toMin = s => { const [h, m] = s.split(':').map(Number); return h * 60 + m }
const startDate = a => { const [d, t] = a.start.split('T'); const x = parseDay(d); x.setHours(...t.split(':').map(Number)); return x }
const fDay = new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'long', weekday: 'long' })
const fWd = new Intl.DateTimeFormat('tr-TR', { weekday: 'short' })
const fNum = new Intl.NumberFormat('tr-TR')
const money = v => fNum.format(v || 0) + ' ₺'
const dayTitle = k => fDay.format(parseDay(k))

const Phone = {
  digits: s => String(s || '').replace(/\D/g, ''),
  key: s => Phone.digits(s).slice(-10),
  intl (s) { const d = Phone.digits(s); return d.length === 10 ? '90' + d : (d.length === 11 && d[0] === '0') ? '9' + d : d },
  pretty (s) { const k = Phone.key(s); return k.length === 10 ? `0${k.slice(0, 3)} ${k.slice(3, 6)} ${k.slice(6, 8)} ${k.slice(8)}` : (s || '') },
}

const I = {
  plus: '<svg class="i" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>',
  phone: '<svg class="i" viewBox="0 0 24 24"><path d="M5 3.5h3.2l1.6 4.2-2.1 1.4a11 11 0 0 0 5.2 5.2l1.4-2.1 4.2 1.6V17a3 3 0 0 1-3.2 3A15.5 15.5 0 0 1 2 6.7 3 3 0 0 1 5 3.5z"/></svg>',
  msg: '<svg class="i" viewBox="0 0 24 24"><path d="M4 5.5h16a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H9l-4.5 3.5v-3.5H4A1.5 1.5 0 0 1 2.5 16V7A1.5 1.5 0 0 1 4 5.5z"/></svg>',
  wa: '<svg class="i" viewBox="0 0 24 24"><path d="M3.5 20.5l1.3-4.2A8.6 8.6 0 1 1 8 19.4z"/><path d="M9 8.5c0 3.4 3 6.5 6.5 6.5l1-1.6-2-1-1 .8a5 5 0 0 1-2.2-2.2l.8-1-1-2z"/></svg>',
  trash: '<svg class="i" viewBox="0 0 24 24"><path d="M4 7h16M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/></svg>',
  search: '<svg class="i" viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/></svg>',
  book: '<svg class="i" viewBox="0 0 24 24"><circle cx="12" cy="9" r="3.5"/><path d="M5 20c.8-3.5 3.6-5.5 7-5.5s6.2 2 7 5.5"/></svg>',
  paste: '<svg class="i" viewBox="0 0 24 24"><rect x="5.5" y="4.5" width="13" height="16" rx="2.5"/><path d="M9 4.5V3h6v1.5M9 11h6M9 15h4"/></svg>',
  check: '<svg class="i" viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  close: '<svg class="i" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg>',
  bell: '<svg class="i" viewBox="0 0 24 24"><path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15zM10 20.5a2 2 0 0 0 4 0"/></svg>',
  chev: '<svg class="i" viewBox="0 0 24 24" style="width:16px;height:16px;opacity:.5"><path d="m9 6 6 6-6 6"/></svg>',
}

// ───────── Veri
const KEY = 'berber-randevu-v1'
const defaults = () => ({
  appointments: [],
  clients: [],
  settings: {
    openMinutes: 9 * 60, closeMinutes: 21 * 60, slotLength: 30, reminderMinutes: 30,
    services: [
      { id: uid(), name: 'Saç kesimi', price: 300 },
      { id: uid(), name: 'Sakal', price: 150 },
      { id: uid(), name: 'Saç + Sakal', price: 400 },
      { id: uid(), name: 'Yıkama / Fön', price: 100 },
      { id: uid(), name: 'Çocuk tıraşı', price: 200 },
    ],
  },
})
let db = load()
function load () {
  try {
    const d = JSON.parse(localStorage.getItem(KEY))
    if (d && d.settings) { const x = defaults(); return { ...x, ...d, settings: { ...x.settings, ...d.settings } } }
  } catch {}
  return defaults()
}
function save () { localStorage.setItem(KEY, JSON.stringify(db)) }

const on = k => db.appointments.filter(a => a.start.slice(0, 10) === k).sort((a, b) => a.start < b.start ? -1 : 1)
const countOn = k => db.appointments.reduce((n, a) => n + (a.start.slice(0, 10) === k), 0)
function slots (k) {
  const s = db.settings, step = Math.max(5, s.slotLength), out = []
  for (let m = s.openMinutes; m + step <= s.closeMinutes; m += step) out.push(`${k}T${hm(m)}`)
  on(k).forEach(a => { if (!out.includes(a.start)) out.push(a.start) })
  return out.sort()
}
const clientFor = p => { const k = Phone.key(p); return k ? db.clients.find(c => Phone.key(c.phone) === k) : null }
const visits = c => { const k = Phone.key(c.phone); return db.appointments.filter(a => k ? Phone.key(a.phone) === k : a.clientName === c.name).length }
function remember (name, phone) {
  name = name.trim(); phone = phone.trim()
  const k = Phone.key(phone)
  const c = k ? db.clients.find(x => Phone.key(x.phone) === k) : db.clients.find(x => name && x.name === name)
  if (c) { if (name) c.name = name; if (phone) c.phone = phone; c.lastUsed = Date.now() }
  else if (name || phone) db.clients.push({ id: uid(), name: name || Phone.pretty(phone), phone, lastUsed: Date.now() })
}
function book (start, name, phone, svcIds) {
  const sv = db.settings.services.filter(s => svcIds.has(s.id))
  name = name.trim(); phone = phone.trim()
  db.appointments.push({ id: uid(), start, clientName: name || Phone.pretty(phone), phone, note: '',
    services: sv.map(s => s.name), price: sv.reduce((t, s) => t + (+s.price || 0), 0) })
  remember(name, phone); save()
}

// ───────── Durum ve gezinme
const today = () => dayKey(new Date())
let sel = today()
let tab = 'day'

$$('.dock button').forEach(b => b.addEventListener('click', () => {
  tab = b.dataset.tab
  $$('.dock button').forEach(x => x.setAttribute('aria-current', String(x === b)))
  $$('main > section').forEach(s => { s.hidden = s.id !== 'screen-' + tab })
  render(); scrollTo({ top: 0, behavior: 'smooth' })
}))
$('#todayBtn').addEventListener('click', () => select(today()))
$('#datePick').addEventListener('change', e => { if (e.target.value) select(e.target.value) })
function select (k) {
  sel = k
  if (tab !== 'day') $('.dock button[data-tab=day]').click(); else render()
}

function render () {
  $('#todayBtn').hidden = sel === today() || tab !== 'day'
  $('#datePick').value = sel
  if (tab === 'day') renderDay()
  else if (tab === 'clients') renderClients()
  else renderSettings()
}

// ───────── Randevular ekranı
let stripCenter = today()
function renderDay () {
  const t = today()
  if (Math.abs(parseDay(sel) - parseDay(stripCenter)) > 60 * 864e5) stripCenter = sel
  const days = Array.from({ length: 121 }, (_, i) => addDays(stripCenter, i - 30))
  const list = slots(sel), booked = on(sel), revenue = booked.reduce((n, a) => n + (a.price || 0), 0)
  const pct = list.length ? booked.length / list.length * 100 : 0
  const el = $('#screen-day')
  el.innerHTML = `
    <div class="screen-title"><h2>${esc(cap(dayTitle(sel)))}</h2>
      <p class="muted small">${sel === t ? 'Bugün' : relDay(sel)}</p></div>
    <div class="days" role="tablist" aria-label="Gün seç">${days.map(k => {
      const d = parseDay(k)
      return `<button class="day press glass-thin ${k === t ? 'today' : ''} ${countOn(k) ? 'has' : ''}" data-day="${k}" aria-selected="${k === sel}">
        <small>${esc(fWd.format(d).replace('.', ''))}</small><b>${d.getDate()}</b><i></i></button>`
    }).join('')}</div>
    <div class="summary glass">
      <div class="row"><span class="big">${booked.length} randevu</span>
        <span class="num">${revenue ? 'Tahmini ' + money(revenue) : ''}</span></div>
      <div class="tube"><i style="--p:${pct}%"></i></div>
      <p class="hint" style="margin:8px 0 0">${Math.max(0, list.length - booked.length)} boş saat · ${hm(db.settings.openMinutes)}–${hm(db.settings.closeMinutes)} · ${db.settings.slotLength} dk</p>
    </div>
    <div class="slots">${list.length ? list.map(s => {
      const a = booked.find(x => x.start === s)
      const time = s.slice(11)
      if (!a) return `<button class="slot empty glass-thin press" data-slot="${s}"><span class="t">${time}</span><span class="lbl">Boş</span><span class="plus">${I.plus}</span></button>`
      const info = [a.services.join(', '), Phone.pretty(a.phone), a.note].filter(Boolean).join(' · ')
      return `<button class="slot booked glass press" data-appt="${a.id}"><span class="t">${time}</span><span class="bar"></span>
        <span class="who"><b>${esc(a.clientName)}</b>${info ? `<span>${esc(info)}</span>` : ''}</span>
        ${a.price ? `<span class="price">${money(a.price)}</span>` : ''}${I.chev}</button>`
    }).join('') : `<div class="blank glass"><h3>Kutucuk yok</h3><p class="muted">Ayarlar'dan çalışma saatlerini kontrol edin.</p></div>`}</div>`

  const strip = $('.days', el), cur = $(`.day[data-day="${sel}"]`, strip)
  if (cur) strip.scrollLeft = cur.offsetLeft - strip.clientWidth / 2 + cur.offsetWidth / 2
  strip.addEventListener('click', e => { const b = e.target.closest('[data-day]'); if (b) select(b.dataset.day) })
  $('.slots', el).addEventListener('click', e => {
    const s = e.target.closest('[data-slot]'); if (s) return openBooking(s.dataset.slot)
    const a = e.target.closest('[data-appt]'); if (a) openDetail(a.dataset.appt)
  })
}
const cap = s => s.charAt(0).toLocaleUpperCase('tr') + s.slice(1)
function relDay (k) {
  const n = Math.round((parseDay(k) - parseDay(today())) / 864e5)
  return n === 1 ? 'Yarın' : n === -1 ? 'Dün' : n > 0 ? `${n} gün sonra` : `${-n} gün önce`
}

// ───────── Pencere (alt sayfa)
const dlg = $('#sheet'), body = $('#sheetBody')
dlg.addEventListener('click', e => { if (e.target === dlg) dlg.close() })
dlg.addEventListener('close', () => render())
function openSheet (title, html) {
  body.innerHTML = `<div class="sheet-top"><h3>${title}</h3>
    <button class="btn btn-glass btn-icon press" data-close aria-label="Kapat">${I.close}</button></div>${html}`
  $('[data-close]', body).addEventListener('click', () => dlg.close())
  if (!dlg.open) dlg.showModal()
  body.scrollTop = 0
  Kloro.init(body)
}
const chipsHtml = (ids) => db.settings.services.map(s =>
  `<button class="chip press" data-svc="${s.id}" aria-pressed="${ids.has(s.id)}">${esc(s.name)}<small>${money(s.price)}</small></button>`).join('')
function bindChips (root, ids, onChange) {
  $$('[data-svc]', root).forEach(b => b.addEventListener('click', () => {
    const id = b.dataset.svc
    ids.has(id) ? ids.delete(id) : ids.add(id)
    b.setAttribute('aria-pressed', String(ids.has(id)))
    onChange()
  }))
}

// ───────── Randevu ekle
function openBooking (start) {
  const ids = new Set()
  const canPick = 'contacts' in navigator && 'select' in navigator.contacts
  const canPaste = !!(navigator.clipboard && navigator.clipboard.readText)
  openSheet(`${start.slice(11)} · ${esc(cap(dayTitle(start.slice(0, 10))))}`, `
    ${db.settings.services.length ? `<div class="sec"><h4>İstek <span class="badge" id="total">${money(0)}</span></h4>
      <div class="chips">${chipsHtml(ids)}</div></div>` : ''}
    <div class="sec"><h4>Müşteri</h4>
      <div class="stack">
        <label class="field">${I.book}<input id="bName" placeholder="Ad Soyad" autocomplete="name"></label>
        <label class="field">${I.phone}<input id="bPhone" placeholder="Telefon" inputmode="tel" autocomplete="tel"></label>
      </div>
      <p class="hint" id="bHint"></p>
      <div class="acts" style="margin-top:10px">
        ${canPick ? `<button class="btn btn-glass press" id="bPick">${I.book}Rehberden seç</button>` : ''}
        ${canPaste ? `<button class="btn btn-glass press" id="bPaste">${I.paste}Yapıştır</button>` : ''}
      </div>
      ${canPaste ? `<p class="hint">Son arayanı eklemek için: Telefon › Son Aramalar › numaraya basılı tutup <b>Kopyala</b>, sonra burada <b>Yapıştır</b>.</p>` : ''}
      <button class="btn btn-drop press wide" id="bSave" style="margin-top:14px" disabled>${I.check}Randevuyu kaydet</button>
    </div>
    ${db.clients.length ? `<div class="sec"><h4>Son müşteriler</h4>
      <label class="field" style="margin-bottom:10px">${I.search}<input id="bSearch" placeholder="Müşteri ara" type="search"></label>
      <div class="list" id="bRecent"></div></div>` : ''}`)

  const name = $('#bName'), phone = $('#bPhone'), hint = $('#bHint'), saveBtn = $('#bSave')
  const total = () => { const t = $('#total'); if (t) t.textContent = money(db.settings.services.filter(s => ids.has(s.id)).reduce((n, s) => n + (+s.price || 0), 0)) }
  bindChips(body, ids, total)
  const upd = () => { saveBtn.disabled = !name.value.trim() && !Phone.digits(phone.value) }
  name.addEventListener('input', upd); phone.addEventListener('input', () => {
    upd(); const c = clientFor(phone.value)
    if (c && !name.value.trim()) { name.value = c.name; hint.innerHTML = '<span class="ok">Kayıtlı müşteri bulundu.</span>'; upd() }
  })
  const done = (n, p) => { book(start, n, p, ids); dlg.close(); toast('Randevu kaydedildi') }
  saveBtn.addEventListener('click', () => done(name.value, phone.value))

  $('#bPick')?.addEventListener('click', async () => {
    try {
      const [c] = await navigator.contacts.select(['name', 'tel'], { multiple: false })
      if (c) done((c.name && c.name[0]) || '', (c.tel && c.tel[0]) || '')
    } catch {}
  })
  $('#bPaste')?.addEventListener('click', async () => {
    try {
      const d = Phone.digits(await navigator.clipboard.readText())
      if (d.length < 7) { hint.textContent = 'Panoda telefon numarası bulunamadı.'; return }
      phone.value = Phone.pretty(d)
      const c = clientFor(d)
      if (c) { name.value = c.name; hint.innerHTML = '<span class="ok">Kayıtlı müşteri bulundu.</span>' }
      else { hint.textContent = 'Yeni numara — adını yazın.'; name.focus() }
      upd()
    } catch { hint.textContent = 'Panoya erişilemedi; numarayı elle yapıştırabilirsiniz.' }
  })

  const recent = $('#bRecent')
  if (recent) {
    const draw = q => {
      const qd = Phone.digits(q)
      const list = [...db.clients].sort((a, b) => b.lastUsed - a.lastUsed)
        .filter(c => !q || c.name.toLocaleLowerCase('tr').includes(q.toLocaleLowerCase('tr')) || (qd && Phone.digits(c.phone).includes(qd)))
        .slice(0, 30)
      recent.innerHTML = list.map(c => `<button class="person glass-thin press" data-c="${c.id}">${avatar(c.name)}
        <span class="who"><b>${esc(c.name)}</b><span>${esc(Phone.pretty(c.phone))}</span></span>${I.chev}</button>`).join('')
        || '<p class="muted small">Eşleşen müşteri yok.</p>'
    }
    draw('')
    $('#bSearch').addEventListener('input', e => draw(e.target.value.trim()))
    recent.addEventListener('click', e => {
      const b = e.target.closest('[data-c]'); if (!b) return
      const c = db.clients.find(x => x.id === b.dataset.c); if (c) done(c.name, c.phone)
    })
  }
}
const avatar = n => `<span class="avatar">${esc((n || '#').split(/\s+/).filter(Boolean).slice(0, 2).map(w => w[0]).join('').toLocaleUpperCase('tr') || '#')}</span>`

// ───────── Randevu detayı
function openDetail (id) {
  const a = db.appointments.find(x => x.id === id); if (!a) return
  const ids = new Set(db.settings.services.filter(s => a.services.includes(s.name)).map(s => s.id))
  const msg = `Merhaba ${a.clientName}, ${dayTitle(a.start.slice(0, 10))} saat ${a.start.slice(11)} randevunuzu hatırlatırız. 💈`
  const tel = Phone.digits(a.phone)
  openSheet(esc(a.clientName), `
    <div class="sec">
      <p class="muted" style="margin:0 0 12px">${a.start.slice(11)} · ${esc(cap(dayTitle(a.start.slice(0, 10))))}${a.price ? ' · ' + money(a.price) : ''}</p>
      ${tel ? `<div class="acts">
        <a class="btn btn-glass press" href="tel:${tel}">${I.phone}Ara</a>
        <a class="btn btn-glass press" target="_blank" rel="noopener" href="https://wa.me/${Phone.intl(a.phone)}?text=${encodeURIComponent(msg)}">${I.wa}WhatsApp</a>
        <a class="btn btn-glass press" href="sms:${tel}?&body=${encodeURIComponent(msg)}">${I.msg}SMS</a></div>` : ''}
    </div>
    <div class="sec"><h4>Müşteri</h4><div class="stack">
      <label class="field">${I.book}<input id="dName" value="${esc(a.clientName)}" placeholder="Ad Soyad"></label>
      <label class="field">${I.phone}<input id="dPhone" value="${esc(a.phone)}" placeholder="Telefon" inputmode="tel"></label></div></div>
    <div class="sec"><h4>Zaman</h4><div class="acts">
      <label class="field" style="flex:1"><input id="dDate" type="date" value="${a.start.slice(0, 10)}"></label>
      <label class="field" style="flex:0 0 130px"><input id="dTime" type="time" value="${a.start.slice(11)}" step="300"></label></div></div>
    ${db.settings.services.length ? `<div class="sec"><h4>İstek ve fiyat</h4><div class="chips">${chipsHtml(ids)}</div>
      <label class="field" style="margin-top:10px"><span>Ücret</span><input id="dPrice" inputmode="numeric" value="${a.price || ''}" placeholder="0" style="text-align:right"><span>₺</span></label>
      <p class="hint">Hizmet seçince otomatik hesaplanır, elle değiştirebilirsiniz.</p></div>` : ''}
    <div class="sec"><h4>Not</h4><label class="field area"><textarea id="dNote" rows="2" placeholder="Örn. kısa kesim, 3 numara">${esc(a.note)}</textarea></label></div>
    <div class="acts" style="margin-top:6px">
      <button class="btn btn-drop press" id="dSave">${I.check}Kaydet</button>
      <button class="btn btn-glass btn-danger press" id="dDel" style="flex:0 0 auto">${I.trash}Sil</button></div>`)

  const price = $('#dPrice')
  bindChips(body, ids, () => {
    if (price) price.value = db.settings.services.filter(s => ids.has(s.id)).reduce((n, s) => n + (+s.price || 0), 0) || ''
  })
  $('#dSave').addEventListener('click', () => {
    const d = $('#dDate').value || a.start.slice(0, 10), t = ($('#dTime').value || a.start.slice(11)).slice(0, 5)
    a.clientName = $('#dName').value.trim() || Phone.pretty($('#dPhone').value)
    a.phone = $('#dPhone').value.trim()
    a.start = `${d}T${t}`
    a.note = $('#dNote').value.trim()
    if (price) { a.services = db.settings.services.filter(s => ids.has(s.id)).map(s => s.name); a.price = +Phone.digits(price.value) || 0 }
    remember(a.clientName, a.phone); save(); sel = d; dlg.close(); toast('Kaydedildi')
  })
  $('#dDel').addEventListener('click', () => {
    if (!confirm('Randevu silinsin mi?')) return
    db.appointments = db.appointments.filter(x => x.id !== a.id); save(); dlg.close(); toast('Randevu silindi')
  })
}

// ───────── Müşteriler ekranı
let clientQuery = ''
function renderClients () {
  const el = $('#screen-clients')
  el.innerHTML = `<div class="screen-title"><h2>Müşteriler</h2><p class="muted small">${db.clients.length} kişi</p></div>
    <label class="field glass-thin" style="margin-bottom:14px">${I.search}<input id="cSearch" type="search" placeholder="İsim veya numara" value="${esc(clientQuery)}"></label>
    <div class="list" id="cList"></div>`
  const draw = () => {
    const q = clientQuery.trim(), qd = Phone.digits(q)
    const list = [...db.clients].sort((a, b) => a.name.localeCompare(b.name, 'tr'))
      .filter(c => !q || c.name.toLocaleLowerCase('tr').includes(q.toLocaleLowerCase('tr')) || (qd && Phone.digits(c.phone).includes(qd)))
    $('#cList').innerHTML = !db.clients.length
      ? `<div class="blank glass"><h3>Henüz müşteri yok</h3><p class="muted">Randevu ekledikçe müşteriler burada listelenir.</p></div>`
      : list.map(c => `<div class="person glass">${avatar(c.name)}
          <span class="who"><b>${esc(c.name)}</b><span>${[Phone.pretty(c.phone), visits(c) + ' randevu'].filter(Boolean).map(esc).join(' · ')}</span></span>
          ${Phone.digits(c.phone) ? `<a class="btn btn-glass btn-icon press" href="tel:${Phone.digits(c.phone)}" aria-label="Ara">${I.phone}</a>` : ''}
          <button class="btn btn-glass btn-icon btn-danger press" data-del="${c.id}" aria-label="Sil">${I.trash}</button></div>`).join('')
  }
  draw()
  $('#cSearch').addEventListener('input', e => { clientQuery = e.target.value; draw() })
  $('#cList').addEventListener('click', e => {
    const b = e.target.closest('[data-del]'); if (!b) return
    const c = db.clients.find(x => x.id === b.dataset.del)
    if (c && confirm(`${c.name} silinsin mi? Randevuları silinmez.`)) { db.clients = db.clients.filter(x => x !== c); save(); draw() }
  })
}

// ───────── Ayarlar ekranı
function renderSettings () {
  const s = db.settings
  const seg = (name, opts, cur, label) => `<div class="seg full glass-thin" data-seg="${name}">${opts.map(o =>
    `<button data-value="${o}" aria-selected="${o === cur}">${label(o)}</button>`).join('')}</div>`
  const lengths = [...new Set([15, 20, 30, 45, 60, s.slotLength])].sort((a, b) => a - b)
  const rem = [...new Set([0, 10, 15, 30, 60, s.reminderMinutes])].sort((a, b) => a - b)
  const perm = 'Notification' in window ? Notification.permission : 'unsupported'
  const count = s.closeMinutes > s.openMinutes ? Math.floor((s.closeMinutes - s.openMinutes) / Math.max(5, s.slotLength)) : 0
  const el = $('#screen-settings')
  el.innerHTML = `<div class="screen-title"><h2>Ayarlar</h2></div>
    <div class="glass panel" style="padding:4px 18px 8px;border-radius:var(--r-lg);margin-bottom:16px">
      <div class="sec"><h4>Çalışma saatleri</h4>
        <div class="set-row"><span>İlk randevu</span><label class="field"><input type="time" id="sOpen" value="${hm(s.openMinutes)}" step="300"></label></div>
        <div class="set-row"><span>Son randevu biter</span><label class="field"><input type="time" id="sClose" value="${hm(s.closeMinutes)}" step="300"></label></div>
        <div class="set-row col"><span>Kaç dakikada bir müşteri<small>Günde ${count} randevu kutucuğu oluşur.</small></span>${seg('slotLength', lengths, s.slotLength, o => o + ' dk')}</div>
      </div>
      <div class="sec"><h4>Hatırlatma</h4>
        <div class="set-row col"><span>Randevudan önce bildirim</span>${seg('reminderMinutes', rem, s.reminderMinutes, o => o ? (o % 60 ? o + ' dk' : o / 60 + ' sa') : 'Kapalı')}</div>
        ${perm === 'default' ? `<button class="btn btn-glass press" id="sPerm">${I.bell}Bildirimlere izin ver</button>` : ''}
        ${perm === 'denied' ? `<p class="hint" style="color:var(--danger)">Bildirimler engelli; tarayıcı ayarlarından açın.</p>` : ''}
        <p class="hint">Web sürümünde hatırlatma, uygulama açıkken (arka planda bile) gelir; tamamen kapalıyken gelmez. iPhone'da önce "Ana Ekrana Ekle" ile kurun.</p>
      </div>
      <div class="sec"><h4>Hizmetler ve fiyatlar</h4><div id="svcList"></div>
        <div class="svc"><label class="field name"><input id="nName" placeholder="Yeni hizmet"></label>
          <label class="field cost"><input id="nPrice" inputmode="numeric" placeholder="Fiyat"><span>₺</span></label>
          <button class="btn btn-glass btn-icon press" id="nAdd" aria-label="Ekle">${I.plus}</button></div>
        <p class="hint">Randevu eklerken müşterinin isteğini seçersiniz; tahmini ücret bu fiyatlardan hesaplanır.</p>
      </div>
      <div class="sec"><h4>Yedek</h4>
        <p class="hint" style="margin:0 0 10px">Veriler bu cihazın tarayıcısında durur. Telefon değiştirirken yedek alın.</p>
        <div class="acts"><button class="btn btn-glass press" id="bExport">Yedeği indir</button>
          <label class="btn btn-glass press">Yedeği yükle<input type="file" id="bImport" accept="application/json" hidden></label></div>
      </div>
      <div class="sec"><h4>Telefona kur</h4>
        <p class="hint" style="margin:0">iPhone: Safari'de <b>Paylaş › Ana Ekrana Ekle</b>. Android: Chrome menüsü › <b>Uygulamayı yükle</b>.</p>
      </div>
    </div>`

  const drawSvcs = () => {
    $('#svcList').innerHTML = s.services.map(v => `<div class="svc" data-id="${v.id}">
      <label class="field name"><input data-k="name" value="${esc(v.name)}"></label>
      <label class="field cost"><input data-k="price" inputmode="numeric" value="${v.price || ''}" placeholder="0"><span>₺</span></label>
      <button class="btn btn-glass btn-icon btn-danger press" data-rm aria-label="Sil">${I.trash}</button></div>`).join('')
  }
  drawSvcs()
  $('#svcList').addEventListener('input', e => {
    const row = e.target.closest('[data-id]'), v = s.services.find(x => x.id === row.dataset.id)
    if (e.target.dataset.k === 'name') v.name = e.target.value
    else { e.target.value = Phone.digits(e.target.value).slice(0, 6); v.price = +e.target.value || 0 }
    save()
  })
  $('#svcList').addEventListener('click', e => {
    if (!e.target.closest('[data-rm]')) return
    const id = e.target.closest('[data-id]').dataset.id
    s.services = s.services.filter(x => x.id !== id); save(); drawSvcs()
  })
  $('#nPrice').addEventListener('input', e => { e.target.value = Phone.digits(e.target.value).slice(0, 6) })
  $('#nAdd').addEventListener('click', () => {
    const n = $('#nName').value.trim(); if (!n) return $('#nName').focus()
    s.services.push({ id: uid(), name: n, price: +$('#nPrice').value || 0 }); save(); renderSettings()
  })
  $('#sOpen').addEventListener('change', e => { if (e.target.value) { s.openMinutes = toMin(e.target.value); save(); renderSettings() } })
  $('#sClose').addEventListener('change', e => { if (e.target.value) { s.closeMinutes = toMin(e.target.value); save(); renderSettings() } })
  $$('[data-seg]', el).forEach(g => g.addEventListener('kloro:change', e => {
    s[g.dataset.seg] = +e.detail.value; save()
    if (g.dataset.seg === 'slotLength') setTimeout(renderSettings, 350)
    if (g.dataset.seg === 'reminderMinutes' && s.reminderMinutes && 'Notification' in window && Notification.permission === 'default') askPerm()
  }))
  $('#sPerm')?.addEventListener('click', askPerm)
  $('#bExport').addEventListener('click', () => {
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify(db, null, 2)], { type: 'application/json' }))
    a.download = `berber-yedek-${today()}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  })
  $('#bImport').addEventListener('change', async e => {
    const f = e.target.files[0]; if (!f) return
    try {
      const d = JSON.parse(await f.text())
      if (!Array.isArray(d.appointments) || !d.settings) throw 0
      if (!confirm('Mevcut veriler yedektekilerle değiştirilsin mi?')) return
      localStorage.setItem(KEY, JSON.stringify(d)); db = load(); toast('Yedek yüklendi'); renderSettings()
    } catch { toast('Geçersiz yedek dosyası') }
  })
  Kloro.init(el)
}
async function askPerm () {
  try { await Notification.requestPermission() } catch {}
  if (tab === 'settings') renderSettings()
}

// ───────── Hatırlatmalar (uygulama açıkken)
const SENT = 'berber-hatirlatilan'
function checkReminders () {
  const m = db.settings.reminderMinutes; if (!m) return
  const now = Date.now(), sent = new Set(JSON.parse(localStorage.getItem(SENT) || '[]'))
  db.appointments.forEach(a => {
    const at = startDate(a).getTime(), tag = a.id + a.start
    if (now >= at - m * 6e4 && now < at && !sent.has(tag)) {
      sent.add(tag)
      const left = Math.max(1, Math.round((at - now) / 6e4))
      const bodyTxt = [`${left} dk sonra randevu`, a.services.join(', '), a.price ? money(a.price) : '', a.note].filter(Boolean).join(' · ')
      notify(`💈 ${a.start.slice(11)} · ${a.clientName}`, bodyTxt, tag)
    }
  })
  localStorage.setItem(SENT, JSON.stringify([...sent].slice(-500)))
}
async function notify (title, text, tag) {
  toast(`${title} — ${text}`, 8000)
  if (!('Notification' in window) || Notification.permission !== 'granted') return
  try {
    const reg = await navigator.serviceWorker?.getRegistration()
    if (reg) reg.showNotification(title, { body: text, tag, icon: 'icon-192.png', badge: 'icon-192.png' })
    else new Notification(title, { body: text, tag, icon: 'icon-192.png' })
  } catch {}
}

// ───────── Bildirim baloncuğu
let toastT
function toast (msg, ms = 2200) {
  const t = $('#toast'); t.innerHTML = `<span class="dot"></span><span>${esc(msg)}</span>`; t.hidden = false
  clearTimeout(toastT); toastT = setTimeout(() => { t.hidden = true }, ms)
}

// ───────── Başlat
render()
checkReminders()
setInterval(checkReminders, 20000)
document.addEventListener('visibilitychange', () => { if (!document.hidden) { checkReminders(); if (!dlg.open) render() } })
let lastDay = today()
setInterval(() => { if (today() !== lastDay) { if (sel === lastDay) sel = today(); lastDay = today(); if (!dlg.open) render() } }, 60000)
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {})
})()
