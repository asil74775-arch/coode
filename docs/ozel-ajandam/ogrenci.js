/* Özel Ajandam — öğrenciler, ders kayıtları ve ücret takibi.
   Bakiye = yapılan derslerin ücreti + eklenen borçlar − alınan ödemeler (core.js: balanceOf). */
'use strict';

const ost = { seg: 'list', q: '', showPassive: false, month: todayStr().slice(0, 7), panel: null };
const bal = id => balanceOf(id, db.lessons, db.payments);
const avatar = (x, big) => `<span class="ava${big ? ' big' : ''}" style="--h:${hueOf(x.id + x.name)}" aria-hidden="true">${esc(initials(x.name))}</span>`;
function balBadge (b) {
  if (b > 0) return `<span class="badge due">${fmtTL(b)} borç</span>`;
  if (b < 0) return `<span class="badge pre">${fmtTL(-b)} peşin</span>`;
  return '<span class="badge zero">✓ Ödendi</span>';
}
const fmtInput = n => n ? String(n).replace('.', ',') : '';

// Önümüzdeki derslerden her öğrencinin ilkini bul (tek geçişte)
function nextLessons (days = 60) {
  const out = new Map(); const t0 = todayStr(); const now = new Date(); const hm = `${pad(now.getHours())}:${pad(now.getMinutes())}`;
  for (let i = 0; i <= days; i++) {
    const s = addDays(t0, i);
    for (const x of itemsOn(db.tasks, s)) {
      const t = x.t; if (t.cat !== 'ders' || !t.student || out.has(t.student) || isDone(t, s)) continue;
      if (i === 0 && !t.allDay && (t.endTime || t.time) < hm) continue;
      out.set(t.student, { t, s });
    }
  }
  return out;
}
function upcomingOf (sid, n = 3, days = 60) {
  const out = []; const t0 = todayStr();
  for (let i = 0; i <= days && out.length < n; i++) {
    const s = addDays(t0, i);
    for (const x of itemsOn(db.tasks, s)) if (x.t.cat === 'ders' && x.t.student === sid && out.length < n) out.push({ t: x.t, s });
  }
  return out;
}
const whenTxt = (t, s) => `${relDay(s) || shortDate(s)}${t.allDay ? '' : ' ' + t.time}`;

// ── Liste ve ücret görünümü ──────────────────────────────────
function renderStudents () {
  $('#o-title').textContent = ost.seg === 'list' ? 'Öğrenciler' : 'Ücret takibi';
  $$('#o-seg button').forEach(b => b.setAttribute('aria-selected', b.dataset.seg === ost.seg));
  if (ost.seg === 'list') renderStudentList(); else renderMoney();
}

function renderStudentList () {
  const all = db.students;
  if (!all.length) {
    $('#o-body').innerHTML = `<div class="empty"><span class="big">🎓</span><b>Henüz öğrenci yok</b>Öğrencilerini ekle; derslerini planla, ders ücretlerini ve ödemeleri takip et, sesli notlar al.<br><button class="btn primary" data-stu-new>Öğrenci ekle</button></div>`;
    return;
  }
  const q = ost.q.trim().toLocaleLowerCase('tr-TR');
  const match = x => !q || `${x.name} ${x.subject} ${x.level} ${x.parent}`.toLocaleLowerCase('tr-TR').includes(q);
  const active = all.filter(x => x.active && match(x)).sort(byName);
  const passive = all.filter(x => !x.active && match(x)).sort(byName);
  const next = nextLessons();
  const totalDue = all.reduce((a, x) => a + Math.max(bal(x.id), 0), 0);
  const row = x => {
    const n = next.get(x.id); const b = bal(x.id);
    const sub = [x.subject, x.level].filter(Boolean).join(' · ');
    return `<button class="stu" data-stu="${esc(x.id)}">${avatar(x)}<span class="stu-main"><b>${esc(x.name)}</b><small>${esc(sub || 'Ders bilgisi yok')}</small><small class="next">${n ? `📅 ${esc(whenTxt(n.t, n.s))}` : '📅 Planlı ders yok'}</small></span>${balBadge(b)}</button>`;
  };
  let h = `<div class="search" style="margin-top:12px"><span aria-hidden="true">🔍</span><input id="o-q" type="search" placeholder="Öğrenci ara" aria-label="Öğrenci ara" value="${esc(ost.q)}"></div>`;
  h += `<div class="sumrow"><span>${all.filter(x => x.active).length} aktif öğrenci</span>${totalDue ? `<button class="link" data-seg-go="money">Toplam alacak: <b>${fmtTL(totalDue)}</b> ›</button>` : ''}</div>`;
  h += active.length ? `<div class="list">${active.map(row).join('')}</div>` : `<div class="empty"><b>${q ? 'Eşleşen öğrenci yok' : 'Aktif öğrenci yok'}</b></div>`;
  if (passive.length) {
    h += `<button class="group-title toggle" data-passive aria-expanded="${ost.showPassive}">Pasif öğrenciler <small>${passive.length} ${ost.showPassive ? '▴' : '▾'}</small></button>`;
    if (ost.showPassive) h += `<div class="list passive">${passive.map(row).join('')}</div>`;
  }
  const had = document.activeElement && document.activeElement.id === 'o-q';
  const pos = had ? document.activeElement.selectionStart : 0;
  $('#o-body').innerHTML = h;
  if (had) { const i = $('#o-q'); i.focus(); i.setSelectionRange(pos, pos); }
}

function renderMoney () {
  const m = ost.month; const [y, mo] = m.split('-').map(Number);
  const s = monthStats(m, db.lessons, db.payments);
  const debts = db.students.map(x => ({ x, b: bal(x.id) })).filter(d => d.b > 0).sort((a, b) => b.b - a.b);
  const totalDue = debts.reduce((a, d) => a + d.b, 0);
  // Son 6 ay
  const months = []; for (let k = 5; k >= 0; k--) { const d = new Date(y, mo - 1 - k, 1); const key = ymd(d).slice(0, 7); months.push({ key, lbl: MONTHS[d.getMonth()].slice(0, 3), ...monthStats(key, db.lessons, db.payments) }); }
  const max = Math.max(1, ...months.map(x => Math.max(x.earned, x.collected)));
  let h = `<header class="head month"><button class="icon-btn" data-mon="-1" aria-label="Önceki ay">‹</button><h2>${MONTHS[mo - 1]} ${y}</h2><button class="icon-btn" data-mon="1" aria-label="Sonraki ay">›</button></header>`;
  h += `<div class="stats">
<div class="stat"><small>Yapılan ders</small><b>${s.count}</b></div>
<div class="stat"><small>Hak edilen</small><b>${fmtTL(s.earned)}</b></div>
<div class="stat ok"><small>Tahsil edilen</small><b>${fmtTL(s.collected)}</b></div>
<div class="stat due"><small>Toplam alacak</small><b>${fmtTL(totalDue)}</b></div></div>`;
  h += `<div class="bars" role="img" aria-label="Son 6 ay: hak edilen ve tahsil edilen">${months.map(x => `<div class="bcol${x.key === m ? ' cur' : ''}" title="${x.lbl}: ${fmtTL(x.earned)} / ${fmtTL(x.collected)}"><div class="bpair"><i class="be" style="height:${x.earned / max * 100}%"></i><i class="bc" style="height:${x.collected / max * 100}%"></i></div><small>${x.lbl}</small></div>`).join('')}</div>
<div class="legend"><span><i class="be"></i>Hak edilen</span><span><i class="bc"></i>Tahsil edilen</span></div>`;
  h += `<h2 class="group-title">Ödemesi bekleyenler <small>${debts.length} öğrenci</small></h2>`;
  h += debts.length ? `<div class="list">${debts.map(({ x, b }) => `<div class="stu debt">${avatar(x)}<button class="stu-main" data-stu="${esc(x.id)}"><b>${esc(x.name)}</b><small>${fmtTL(b)} borç · ${unpaidCount(x.id)} ders</small></button><button class="mini" data-pay="${esc(x.id)}">Ödeme al</button></div>`).join('')}</div>`
    : '<div class="empty"><span class="big">🎉</span><b>Bekleyen ödeme yok</b></div>';
  // Bu ayın hareketleri
  const moves = db.lessons.filter(l => l.date.startsWith(m)).map(l => ({ type: 'lesson', date: l.date, amount: l.fee, ref: l }))
    .concat(db.payments.filter(p => p.date.startsWith(m)).map(p => ({ type: p.kind, date: p.date, amount: p.amount, ref: p })))
    .sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : b.ref.created - a.ref.created);
  h += `<h2 class="group-title">${MONTHS[mo - 1]} hareketleri <small>${moves.length}</small></h2>`;
  h += moves.length ? `<div class="group">${moves.slice(0, 200).map(x => ledgerRow(x, true)).join('')}</div>` : '<div class="empty"><b>Bu ay hareket yok</b>Öğrencili bir dersi “yapıldı” olarak işaretleyince burada görünür.</div>';
  $('#o-body').innerHTML = h;
}
// Son ödemeden bu yana (yaklaşık) ödenmemiş ders sayısı: bakiyeyi karşılayan son dersler
function unpaidCount (sid) {
  let b = bal(sid); let n = 0;
  for (const l of db.lessons.filter(x => x.student === sid).sort((a, c) => a.date < c.date ? 1 : -1)) { if (b <= 0) break; b -= l.fee; n++; }
  return n;
}
function ledgerRow (x, withName) {
  const who = withName ? findStudent(x.ref.student) : null;
  const name = who ? `${esc(who.name)} · ` : '';
  if (x.type === 'lesson') {
    const l = x.ref;
    return `<button class="row led" data-lesson="${esc(l.id)}"><span><b>📚 ${name}${esc(shortDate(l.date))}</b><small>${esc(l.note || l.title || 'Ders')}</small></span><span class="amt">+${fmtTL(l.fee)}</span></button>`;
  }
  const p = x.ref; const pay = x.type === 'pay';
  const meth = (PAY_METHODS.find(q => q[0] === p.method) || PAY_METHODS[0])[1];
  return `<button class="row led" data-payment="${esc(p.id)}"><span><b>${pay ? '💵' : '🧾'} ${name}${esc(shortDate(p.date))}</b><small>${pay ? meth : 'Ek ücret'}${p.note ? ' · ' + esc(p.note) : ''}</small></span><span class="amt ${pay ? 'ok' : ''}">${pay ? '−' : '+'}${fmtTL(p.amount)}</span></button>`;
}

function studentFab () {
  if (ost.seg === 'money' && db.students.length) return openPayForm(null);
  openStudentForm(null);
}

// ── Öğrenci paneli ───────────────────────────────────────────
function openPanel (id) {
  if (!findStudent(id)) return;
  ost.panel = id;
  renderPanel(true);
  openOverlay('#panel');
  $('#panel-body').scrollTop = 0;
}
function refreshPanel () {
  if (ost.panel && !$('#panel').hidden) {
    if (!findStudent(ost.panel)) { closeOverlay('#panel'); ost.panel = null; return; }
    renderPanel(false);
  }
  if (st.view === 'ogrenci') renderStudents();
}
function waMsg (x) {
  const b = bal(x.id); const n = unpaidCount(x.id);
  return b > 0
    ? `Merhaba, ${x.name} için ${n ? n + ' dersin ' : ''}ücreti olan ${fmtTL(b)} ödeme bekliyor. Bilginize, teşekkürler.`
    : `Merhaba, ${x.name} ile ilgili yazıyorum.`;
}
function contactHTML (label, phone, x) {
  if (!phone) return '';
  const wa = waPhone(phone); const tel = phone.replace(/[^\d+]/g, '');
  return `<div class="row"><span><b>${label}</b><small>${esc(phone)}</small></span><span class="cbtns"><a class="cbtn" href="tel:${esc(tel)}" aria-label="${label} ara">📞</a>${wa ? `<a class="cbtn" href="https://wa.me/${wa}?text=${encodeURIComponent(waMsg(x))}" target="_blank" rel="noopener" aria-label="${label} WhatsApp">💬</a>` : ''}</span></div>`;
}
function renderPanel (fresh) {
  const x = findStudent(ost.panel); if (!x) return;
  const body = $('#panel-body');
  const keep = !fresh && $('#p-note') ? $('#p-note').value : '';
  const scroll = body.scrollTop;
  const b = bal(x.id);
  const m = monthStats(todayStr().slice(0, 7), db.lessons, db.payments, x.id);
  const up = upcomingOf(x.id);
  const ledger = ledgerOf(x.id, db.lessons, db.payments);
  const sub = [x.subject, x.level].filter(Boolean).join(' · ');
  let h = `<div class="grab" aria-hidden="true"></div>
<div class="sheet-head"><button type="button" class="link" data-pclose>Kapat</button><h2>Öğrenci</h2><button type="button" class="link strong" data-stu-edit="${esc(x.id)}">Düzenle</button></div>
<div class="phead">${avatar(x, true)}<div><h3>${esc(x.name)}${x.active ? '' : ' <small class="badge zero">Pasif</small>'}</h3><p>${esc(sub || 'Ders bilgisi yok')}${x.fee ? ` · Ders ücreti ${fmtTL(x.fee)}` : ''}</p></div></div>
<div class="balbox ${b > 0 ? 'due' : b < 0 ? 'pre' : ''}"><small>Bakiye</small><b>${b > 0 ? fmtTL(b) + ' borç' : b < 0 ? fmtTL(-b) + ' peşin ödendi' : 'Borç yok ✓'}</b><span>Bu ay: ${m.count} ders · ${fmtTL(m.earned)} · ödenen ${fmtTL(m.collected)}</span></div>
<div class="actions three"><button type="button" class="btn primary" data-pay="${esc(x.id)}">💵 Ödeme al</button><button type="button" class="btn ghost" data-plan="${esc(x.id)}">📅 Ders planla</button><button type="button" class="btn ghost" data-lesson-new="${esc(x.id)}">✓ Ders işle</button></div>`;
  if (x.phone || x.parentPhone) h += `<div class="group" style="margin-top:14px">${contactHTML('Öğrenci', x.phone, x)}${contactHTML(x.parent ? `Veli: ${esc(x.parent)}` : 'Veli', x.parentPhone, x)}</div>`;

  h += `<h3 class="sub">📅 Sıradaki dersler</h3>`;
  h += up.length ? `<div class="list">${up.map(u => cardHTML(u.t, u.s, { date: true })).join('')}</div>`
    : `<div class="group"><button type="button" class="row btn-row" data-plan-weekly="${esc(x.id)}"><span><b>Planlı ders yok</b><small>Her hafta aynı gün ve saatte tekrarlanan ders ekle</small></span><span aria-hidden="true">🔁</span></button></div>`;

  h += `<h3 class="sub">📝 Öğrenci notları</h3>
<div class="group"><div class="row col"><span class="lbl"><label for="p-note"><b>Yeni not</b></label><button type="button" class="mic" data-dictate="p-note">🎤 Sesle yaz</button></span>
<textarea id="p-note" rows="3" maxlength="4000" placeholder="Konuşarak ya da yazarak not al: eksik konular, ödev, veli görüşmesi…"></textarea>
<button type="button" class="btn primary" data-note-add>Notu kaydet</button></div>
${x.notes.slice().sort((a, c) => c.at - a.at).map(n => `<div class="row note"><span><small>${esc(stampTxt(n.at))}</small><span class="ntext">${esc(n.text)}</span></span><button type="button" class="vdel" data-note-del="${esc(n.id)}" aria-label="Notu sil">🗑</button></div>`).join('')}</div>`;

  h += `<h3 class="sub">🎙️ Sesli notlar</h3>${voiceListHTML('s:' + x.id)}`;

  h += `<h3 class="sub">💰 Hareketler</h3>`;
  h += ledger.length ? `<div class="group">${ledger.slice(0, 300).map(r => ledgerRow(r)).join('')}</div>` : '<p class="occ">Henüz ders kaydı ya da ödeme yok. Planlı dersi “yapıldı” olarak işaretleyince ücreti buraya eklenir.</p>';

  h += `<div class="actions" style="margin-top:22px"><button type="button" class="btn ghost" data-stu-active="${esc(x.id)}">${x.active ? '⏸ Pasife al' : '▶ Aktif yap'}</button><button type="button" class="btn danger" data-stu-del="${esc(x.id)}">Öğrenciyi sil</button></div>`;
  body.innerHTML = h;
  if (keep) $('#p-note').value = keep;
  if (!fresh) body.scrollTop = scroll;
}

// ── Küçük formlar (#sheet2) ──────────────────────────────────
function openSheet2 (title, inner, onSubmit, extra = '') {
  const f = $('#form2');
  f.innerHTML = `<div class="grab" aria-hidden="true"></div>
<div class="sheet-head"><button type="button" class="link" data-s2close>Vazgeç</button><h2 id="s2-head">${esc(title)}</h2><button type="submit" class="link strong">Kaydet</button></div>
<p class="err" id="s2-err" role="alert"></p>${inner}<button type="submit" class="btn primary block">Kaydet</button>${extra}`;
  f.setAttribute('aria-labelledby', 's2-head');
  f.onsubmit = e => {
    e.preventDefault();
    const msg = onSubmit(); // hata metni döner ya da boş
    if (msg) { $('#s2-err').textContent = msg; f.scrollTop = 0; return; }
    closeOverlay('#sheet2');
  };
  openOverlay('#sheet2');
  f.scrollTop = 0;
}
const s2err = m => m;

function openStudentForm (x, cb) {
  const v = x || { name: '', subject: '', level: '', fee: db.settings.defFee, phone: '', parent: '', parentPhone: '' };
  openSheet2(x ? 'Öğrenciyi düzenle' : 'Yeni öğrenci', `
<input id="s-name" class="big-input" type="text" maxlength="80" placeholder="Öğrencinin adı soyadı" aria-label="Ad soyad" value="${esc(v.name)}">
<div class="group" style="margin-top:10px">
<label class="row col"><span><b>Ders / branş</b></span><input id="s-subject" type="text" maxlength="60" list="s-subjects" placeholder="Matematik, İngilizce, Piyano…" value="${esc(v.subject)}"></label>
<label class="row col"><span><b>Sınıf / seviye</b></span><input id="s-level" type="text" maxlength="40" placeholder="8. sınıf, LGS, YKS, B1…" value="${esc(v.level)}"></label>
<label class="row"><span><b>Ders ücreti</b><small>Bir ders için</small></span><input id="s-fee" type="text" inputmode="decimal" placeholder="0 ₺" value="${esc(fmtInput(v.fee))}" style="max-width:40%"></label>
</div>
<h3 class="sub">İletişim</h3>
<div class="group">
<label class="row col"><span><b>Öğrenci telefonu</b></span><input id="s-phone" type="text" inputmode="tel" maxlength="30" placeholder="05xx xxx xx xx" value="${esc(v.phone)}"></label>
<label class="row col"><span><b>Veli adı</b></span><input id="s-parent" type="text" maxlength="80" value="${esc(v.parent)}"></label>
<label class="row col"><span><b>Veli telefonu</b></span><input id="s-pphone" type="text" inputmode="tel" maxlength="30" placeholder="05xx xxx xx xx" value="${esc(v.parentPhone)}"></label>
</div>
<datalist id="s-subjects">${[...new Set(['Matematik', 'Fizik', 'Kimya', 'Biyoloji', 'Türkçe', 'İngilizce', 'Almanca', 'Geometri', 'Fen Bilimleri', 'Piyano', 'Gitar', ...db.students.map(s => s.subject).filter(Boolean)])].map(s => `<option value="${esc(s)}">`).join('')}</datalist>`,
  () => {
    const name = $('#s-name').value.trim().replace(/\s+/g, ' ');
    if (!name) { $('#s-name').focus(); return s2err('Öğrencinin adını yaz.'); }
    const feeRaw = $('#s-fee').value.trim();
    if (feeRaw && money(feeRaw) === null) return s2err('Ders ücretini sayı olarak yaz (ör. 750).');
    const data = { name, subject: $('#s-subject').value, level: $('#s-level').value, fee: money(feeRaw) || 0, phone: $('#s-phone').value, parent: $('#s-parent').value, parentPhone: $('#s-pphone').value, updated: Date.now() };
    let id;
    if (x) { const i = db.students.findIndex(s => s.id === x.id); if (i < 0) return ''; db.students[i] = normStudent(Object.assign({}, db.students[i], data)); id = x.id; } else {
      if (db.students.some(s => s.name.toLocaleLowerCase('tr-TR') === name.toLocaleLowerCase('tr-TR')) && !confirmDup()) return s2err('Bu adla bir öğrenci zaten var. Ayırt etmek için soyadını ya da bir not ekle.');
      const s = normStudent(Object.assign({ id: uid(), created: Date.now() }, data)); db.students.push(s); id = s.id;
    }
    persist();
    setTimeout(() => { refreshPanel(); render(); if (cb) cb(id); else if (!x) { toast(`Eklendi: ${name}`, 'Ders planla', () => planFor(id)); } }, 0);
    return '';
  });
  if (!x) setTimeout(() => $('#s-name').focus(), 260);
}
const confirmDup = () => false;

function planFor (sid, weekly) {
  const x = findStudent(sid); if (!x) return;
  const base = st.sel < todayStr() ? todayStr() : st.sel;
  openForm(null, base, { cat: 'ders', student: x.id, title: `${x.name} · ${x.subject || 'Ders'}`, fee: null, rep: weekly ? 'weekly' : 'none' });
}

function openPayForm (sid, p) {
  const list = db.students.filter(s => s.active || s.id === sid || (p && s.id === p.student)).sort(byName);
  if (!list.length) return toast('Önce bir öğrenci ekle.');
  const cur = p || { student: sid || '', date: todayStr(), amount: null, method: 'nakit', note: '', kind: 'pay' };
  const due = cur.student ? bal(cur.student) : 0;
  let kind = cur.kind; let method = cur.method;
  const methods = () => PAY_METHODS.map(([v, l]) => `<button type="button" class="chip" data-meth="${v}" aria-pressed="${method === v}">${l}</button>`).join('');
  openSheet2(p ? 'Hareketi düzenle' : 'Ödeme al', `
<div class="seg two" id="pay-kind" role="radiogroup" aria-label="Tür"><button type="button" role="radio" data-kind="pay" aria-checked="${kind === 'pay'}">💵 Ödeme alındı</button><button type="button" role="radio" data-kind="charge" aria-checked="${kind === 'charge'}">🧾 Ek ücret / borç</button></div>
<div class="group" style="margin-top:12px">
<label class="row"><span><b>Öğrenci</b></span><select id="p-stu">${sid || p ? '' : '<option value="">— Seç —</option>'}${list.map(s => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('')}</select></label>
<label class="row"><span><b>Tutar</b><small id="p-due">${due > 0 ? `Borç: ${fmtTL(due)}` : ''}</small></span><input id="p-amt" type="text" inputmode="decimal" placeholder="0 ₺" value="${esc(fmtInput(cur.amount != null ? cur.amount : due > 0 ? due : ''))}" style="max-width:40%"></label>
<label class="row"><span><b>Tarih</b></span><input id="p-date" type="date" value="${cur.date}"></label>
</div>
<h3 class="sub" id="p-meth-h">Ödeme şekli</h3><div class="chips wrap" id="p-meth">${methods()}</div>
<div class="group" style="margin-top:12px"><label class="row col"><span><b>Açıklama</b></span><input id="p-note2" type="text" maxlength="300" placeholder="Ör. Ocak ayı, kitap parası…" value="${esc(cur.note)}"></label></div>`,
  () => {
    const student = $('#p-stu').value; const amount = money($('#p-amt').value); const date = $('#p-date').value;
    if (!findStudent(student)) return s2err('Öğrenci seç.');
    if (!amount) return s2err('Tutarı yaz.');
    if (!isYmd(date)) return s2err('Tarih seç.');
    const data = { student, amount, date, kind, method, note: $('#p-note2').value };
    if (p) { const i = db.payments.findIndex(q => q.id === p.id); if (i >= 0) db.payments[i] = normPayment(Object.assign({}, db.payments[i], data)); } else db.payments.push(normPayment(Object.assign({ id: uid(), created: Date.now() }, data)));
    persist();
    setTimeout(() => { refreshPanel(); const nb = bal(student); toast(`${kind === 'pay' ? 'Ödeme kaydedildi' : 'Borç eklendi'}: ${fmtTL(amount)}\n${findStudent(student).name} · ${nb > 0 ? 'kalan borç ' + fmtTL(nb) : nb < 0 ? fmtTL(-nb) + ' peşin' : 'borcu kalmadı ✓'}`); }, 0);
    return '';
  }, p ? `<button type="button" class="btn danger block" data-pay-del="${esc(p.id)}">Bu hareketi sil</button>` : '');
  if (cur.student) $('#p-stu').value = cur.student;
  const syncKind = () => { $('#p-meth').hidden = $('#p-meth-h').hidden = kind !== 'pay'; };
  syncKind();
  $('#pay-kind').onclick = e => { const b = e.target.closest('[data-kind]'); if (!b) return; kind = b.dataset.kind; $$('#pay-kind button').forEach(x => x.setAttribute('aria-checked', x === b)); syncKind(); };
  $('#p-meth').onclick = e => { const b = e.target.closest('[data-meth]'); if (!b) return; method = b.dataset.meth; $('#p-meth').innerHTML = methods(); };
  $('#p-stu').onchange = () => { const d = bal($('#p-stu').value); $('#p-due').textContent = d > 0 ? `Borç: ${fmtTL(d)}` : ''; if (!$('#p-amt').value && d > 0) $('#p-amt').value = fmtInput(d); };
}

function openLessonForm (sid, l) {
  const x = findStudent(l ? l.student : sid); if (!x) return;
  const cur = l || { date: todayStr(), fee: x.fee || db.settings.defFee, note: '', title: '' };
  openSheet2(l ? 'Ders kaydı' : 'Yapılan dersi işle', `
<p class="occ" style="margin-top:0">🎓 ${esc(x.name)}${cur.title ? ' · ' + esc(cur.title) : ''}${l && l.task ? '<br>Plandaki “yapıldı” işaretinden oluştu.' : ''}</p>
<div class="group">
<label class="row"><span><b>Tarih</b></span><input id="l-date" type="date" value="${cur.date}"></label>
<label class="row"><span><b>Ücret</b></span><input id="l-fee" type="text" inputmode="decimal" placeholder="0 ₺" value="${esc(fmtInput(cur.fee))}" style="max-width:40%"></label>
<div class="row col"><span class="lbl"><label for="l-note"><b>İşlenen konu / ödev</b></label><button type="button" class="mic" data-dictate="l-note">🎤 Sesle yaz</button></span><textarea id="l-note" rows="4" maxlength="4000" placeholder="Bugün ne işlendi, ödev ne verildi?">${esc(cur.note)}</textarea></div>
</div>`,
  () => {
    const date = $('#l-date').value; const feeRaw = $('#l-fee').value.trim(); const fee = money(feeRaw);
    if (!isYmd(date)) return s2err('Tarih seç.');
    if (feeRaw && fee === null) return s2err('Ücreti sayı olarak yaz.');
    const data = { date, fee: fee || 0, note: $('#l-note').value };
    if (l) { const i = db.lessons.findIndex(q => q.id === l.id); if (i >= 0) db.lessons[i] = normLesson(Object.assign({}, db.lessons[i], data)); } else db.lessons.push(normLesson(Object.assign({ id: uid(), student: x.id, created: Date.now(), title: x.subject || 'Ders' }, data)));
    persist();
    setTimeout(() => { refreshPanel(); toast(l ? 'Ders kaydı güncellendi' : `Ders işlendi: ${fmtTL(fee || 0)} bakiyeye eklendi`); }, 0);
    return '';
  }, l ? `<button type="button" class="btn danger block" data-lesson-del="${esc(l.id)}">Ders kaydını sil</button>` : '');
}

async function deleteLesson (id) {
  const l = db.lessons.find(q => q.id === id); if (!l) return;
  const r = await ask('Ders kaydı silinsin mi?', `${shortDate(l.date)} · ${fmtTL(l.fee)} bakiyeden düşülecek.${l.task ? ' Plandaki “yapıldı” işareti de kaldırılır.' : ''}`, [['yes', 'Sil', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (r !== 'yes') return;
  db.lessons = db.lessons.filter(q => q.id !== id);
  const t = l.task && findTask(l.task);
  if (t && isDone(t, l.date)) { if (t.rep === 'none') t.done = false; else t.doneOn = t.doneOn.filter(d => d !== l.date); t.updated = Date.now(); }
  persist(); closeOverlay('#sheet2'); refreshPanel(); render();
  toast('Ders kaydı silindi');
}
async function deletePayment (id) {
  const p = db.payments.find(q => q.id === id); if (!p) return;
  const r = await ask('Hareket silinsin mi?', `${shortDate(p.date)} · ${fmtTL(p.amount)}`, [['yes', 'Sil', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (r !== 'yes') return;
  const before = JSON.stringify(db.payments);
  db.payments = db.payments.filter(q => q.id !== id);
  persist(); closeOverlay('#sheet2'); refreshPanel();
  toast('Hareket silindi', 'Geri al', () => { db.payments = JSON.parse(before).map(normPayment); persist(); refreshPanel(); });
}
async function deleteStudent (id) {
  const x = findStudent(id); if (!x) return;
  const nl = db.lessons.filter(l => l.student === id).length; const np = db.payments.filter(p => p.student === id).length;
  const r = await ask(`${x.name} silinsin mi?`, `Öğrencinin ${nl} ders kaydı, ${np} ödemesi, notları ve sesli notları silinecek. Planlanmış dersleri takvimde kalır. Öğrenci artık gelmiyorsa “Pasife al” geçmişi korur.`,
    [['passive', 'Pasife al', 'primary'], ['yes', 'Yine de sil', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (r === 'passive') { x.active = false; x.updated = Date.now(); persist(); refreshPanel(); return; }
  if (r !== 'yes') return;
  const snap = JSON.stringify({ students: db.students, lessons: db.lessons, payments: db.payments, voice: db.voice, tasks: db.tasks });
  db.students = db.students.filter(s => s.id !== id);
  db.lessons = db.lessons.filter(l => l.student !== id);
  db.payments = db.payments.filter(p => p.student !== id);
  const gone = db.voice.filter(v => v.owner === 's:' + id);
  db.voice = db.voice.filter(v => v.owner !== 's:' + id);
  for (const t of db.tasks) if (t.student === id) { t.student = ''; t.updated = Date.now(); }
  persist(); closeOverlay('#panel'); ost.panel = null; render();
  let undone = false;
  toast(`${x.name} silindi`, 'Geri al', () => {
    undone = true;
    const d = fromData(Object.assign(JSON.parse(snap), { settings: db.settings }));
    Object.assign(db, d, { settings: db.settings }); persist(); render();
  }, 6000);
  setTimeout(() => { if (!undone) gone.forEach(v => delClip(v.id).catch(() => {})); }, 6500);
}

// ── Olaylar ──────────────────────────────────────────────────
$('#o-seg').addEventListener('click', e => { const b = e.target.closest('[data-seg]'); if (b) { ost.seg = b.dataset.seg; renderStudents(); } });
$('#o-body').addEventListener('input', e => { if (e.target.id === 'o-q') { ost.q = e.target.value; renderStudentList(); } });
document.addEventListener('click', e => {
  const el = e.target; let b;
  if (el.closest('.card')) return; // kartları app.js açar
  if ((b = el.closest('[data-stu]'))) return openPanel(b.dataset.stu);
  if (el.closest('[data-stu-new]')) return openStudentForm(null);
  if ((b = el.closest('[data-seg-go]'))) { ost.seg = b.dataset.segGo; return renderStudents(); }
  if (el.closest('[data-passive]')) { ost.showPassive = !ost.showPassive; return renderStudentList(); }
  if ((b = el.closest('[data-mon]'))) { const [y, m] = ost.month.split('-').map(Number); ost.month = ymd(new Date(y, m - 1 + +b.dataset.mon, 1)).slice(0, 7); return renderMoney(); }
  if ((b = el.closest('[data-pay]'))) return openPayForm(b.dataset.pay);
  if ((b = el.closest('[data-payment]'))) { const p = db.payments.find(q => q.id === b.dataset.payment); return p && openPayForm(p.student, p); }
  if ((b = el.closest('[data-lesson]'))) { const l = db.lessons.find(q => q.id === b.dataset.lesson); return l && openLessonForm(l.student, l); }
  if ((b = el.closest('[data-lesson-new]'))) return openLessonForm(b.dataset.lessonNew);
  if ((b = el.closest('[data-lesson-del]'))) return deleteLesson(b.dataset.lessonDel);
  if ((b = el.closest('[data-pay-del]'))) return deletePayment(b.dataset.payDel);
  if ((b = el.closest('[data-plan]'))) return planFor(b.dataset.plan);
  if ((b = el.closest('[data-plan-weekly]'))) return planFor(b.dataset.planWeekly, true);
  if ((b = el.closest('[data-stu-edit]'))) return openStudentForm(findStudent(b.dataset.stuEdit));
  if ((b = el.closest('[data-stu-del]'))) return deleteStudent(b.dataset.stuDel);
  if ((b = el.closest('[data-stu-active]'))) { const x = findStudent(b.dataset.stuActive); if (x) { x.active = !x.active; x.updated = Date.now(); persist(); refreshPanel(); toast(x.active ? 'Öğrenci aktif' : 'Öğrenci pasife alındı'); } return; }
  if (el.closest('[data-pclose]')) return closeOverlay('#panel');
  if (el.closest('[data-s2close]')) return closeOverlay('#sheet2');
  if (el.closest('[data-note-add]')) {
    const x = findStudent(ost.panel); const text = $('#p-note').value.trim();
    if (!x) return; if (!text) return toast('Önce notu yaz ya da 🎤 ile söyle.');
    x.notes.push({ id: uid(), at: Date.now(), text: text.slice(0, 4000) }); x.updated = Date.now();
    $('#p-note').value = ''; persist(); renderPanel(false); return toast('Not kaydedildi');
  }
  if ((b = el.closest('[data-note-del]'))) {
    const x = findStudent(ost.panel); if (!x) return;
    const before = x.notes.slice(); x.notes = x.notes.filter(n => n.id !== b.dataset.noteDel); persist(); renderPanel(false);
    return toast('Not silindi', 'Geri al', () => { x.notes = before; persist(); renderPanel(false); });
  }
});
$('#panel').addEventListener('click', e => { if (e.target === e.currentTarget) closeOverlay('#panel'); });
$('#sheet2').addEventListener('click', e => { if (e.target === e.currentTarget) closeOverlay('#sheet2'); });
