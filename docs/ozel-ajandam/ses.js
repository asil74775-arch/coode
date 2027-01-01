/* Özel Ajandam — sesli notlar ve sesle yazma.
   Ses kayıtları IndexedDB'de (bu cihazda) durur; liste bilgisi db.voice'ta.
   owner: 's:<öğrenci id>' ya da 't:<plan id>'.
   Sesle yazma: tarayıcıda Web Speech API (tr-TR), Android uygulamasında telefonun ses tanıma ekranı. */
'use strict';

// ── IndexedDB ────────────────────────────────────────────────
let idbP = null;
function idb () {
  if (!idbP) {
    idbP = new Promise((res, rej) => {
      if (!window.indexedDB) return rej(new Error('IndexedDB yok'));
      const r = indexedDB.open('ozel-ajandam-ses', 1);
      r.onupgradeneeded = () => r.result.createObjectStore('clips');
      r.onsuccess = () => res(r.result);
      r.onerror = () => rej(r.error);
    });
    idbP.catch(() => { idbP = null; });
  }
  return idbP;
}
async function idbDo (mode, fn) {
  const d = await idb();
  return new Promise((res, rej) => {
    const tx = d.transaction('clips', mode); const store = tx.objectStore('clips');
    const r = fn(store);
    tx.oncomplete = () => res(r && 'result' in r ? r.result : undefined);
    tx.onerror = tx.onabort = () => rej(tx.error);
  });
}
const putClip = (id, blob) => idbDo('readwrite', s => s.put(blob, id));
const getClip = id => idbDo('readonly', s => s.get(id));
const delClip = id => idbDo('readwrite', s => s.delete(id));
const clipKeys = () => idbDo('readonly', s => s.getAllKeys());

const durTxt = sec => `${Math.floor(sec / 60)}:${pad(Math.floor(sec % 60))}`;
const stampTxt = ms => { const d = new Date(ms); return `${shortDate(ymd(d))} ${pad(d.getHours())}:${pad(d.getMinutes())}`; };

function voiceListHTML (owner) {
  const list = db.voice.filter(v => v.owner === owner).sort((a, b) => b.at - a.at);
  const rows = list.map(v => `<div class="vrow" data-vid="${esc(v.id)}">
<button type="button" class="vplay" data-vplay="${esc(v.id)}" aria-label="Sesli notu oynat">▶</button>
<span class="vinfo"><b>${durTxt(v.dur)}</b><small>${esc(stampTxt(v.at))}</small></span>
<button type="button" class="vdel" data-vdel="${esc(v.id)}" aria-label="Sesli notu sil">🗑</button></div>`).join('');
  return `<div class="vlist">${rows}</div><button type="button" class="btn ghost wide" data-vrec="${esc(owner)}">🎙️ Sesli not kaydet</button>`;
}
function refreshVoice (owner) {
  $$('[data-vrec]').forEach(b => { if (b.dataset.vrec === owner) b.parentElement.innerHTML = voiceListHTML(owner); });
  if (owner.startsWith('t:')) render();
}

// ── Kayıt ────────────────────────────────────────────────────
let rec = null; // { mr, stream, chunks, owner, t0, timer, save }
const recording = () => !!rec;
function pickMime () {
  if (!window.MediaRecorder || !MediaRecorder.isTypeSupported) return '';
  return ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4', 'audio/ogg;codecs=opus'].find(m => MediaRecorder.isTypeSupported(m)) || '';
}
async function startRec (owner) {
  if (rec) return;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia || !window.MediaRecorder) {
    return toast('Bu tarayıcı ses kaydını desteklemiyor.');
  }
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); } catch (e) {
    const denied = e && (e.name === 'NotAllowedError' || e.name === 'SecurityError');
    if (NATIVE && denied) native('requestMic');
    return toast(denied ? 'Mikrofon izni verilmedi. İzin verip tekrar dene.' : 'Mikrofon açılamadı.');
  }
  const mime = pickMime();
  let mr;
  try { mr = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined); } catch (e) { stream.getTracks().forEach(t => t.stop()); return toast('Ses kaydı başlatılamadı.'); }
  rec = { mr, stream, chunks: [], owner, t0: Date.now(), save: true, timer: 0 };
  mr.ondataavailable = e => { if (e.data && e.data.size) rec && rec.chunks.push(e.data); };
  mr.onstop = finishRec;
  mr.start(1000);
  $('#rec-time').textContent = '0:00';
  $('#recbar').hidden = false;
  rec.timer = setInterval(() => {
    const s = (Date.now() - rec.t0) / 1000;
    $('#rec-time').textContent = durTxt(s);
    if (s >= 600) stopRec(true); // en fazla 10 dakika
  }, 500);
}
function stopRec (save) {
  if (!rec) return;
  rec.save = save;
  clearInterval(rec.timer);
  try { rec.mr.state !== 'inactive' ? rec.mr.stop() : finishRec(); } catch (e) { finishRec(); }
}
async function finishRec () {
  const r = rec; if (!r) return;
  rec = null;
  $('#recbar').hidden = true;
  r.stream.getTracks().forEach(t => t.stop());
  const dur = Math.round((Date.now() - r.t0) / 1000);
  if (!r.save) return toast('Kayıt iptal edildi');
  if (dur < 1 || !r.chunks.length) return toast('Kayıt çok kısa');
  const blob = new Blob(r.chunks, { type: r.mr.mimeType || r.chunks[0].type || 'audio/webm' });
  const v = { id: uid(), owner: r.owner, at: Date.now(), dur, mime: blob.type };
  try { await putClip(v.id, blob); } catch (e) { return toast('Ses kaydedilemedi: cihazda yer kalmamış olabilir.'); }
  db.voice.push(v); persist();
  refreshVoice(r.owner);
  toast(`🎙️ Sesli not kaydedildi (${durTxt(dur)})`);
}

// ── Oynatma ──────────────────────────────────────────────────
let player = null; let playingId = '';
async function playClip (id, btn) {
  if (player) { player.pause(); URL.revokeObjectURL(player.src); $$('.vplay.on').forEach(b => { b.classList.remove('on'); b.textContent = '▶'; }); }
  if (playingId === id) { player = null; playingId = ''; return; }
  let blob; try { blob = await getClip(id); } catch (e) { /* yok */ }
  if (!blob) return toast('Ses dosyası bu cihazda bulunamadı.');
  player = new Audio(URL.createObjectURL(blob)); playingId = id;
  btn.classList.add('on'); btn.textContent = '⏸';
  const end = () => { btn.classList.remove('on'); btn.textContent = '▶'; if (playingId === id) { playingId = ''; player = null; } };
  player.onended = end; player.onerror = () => { end(); toast('Bu ses oynatılamadı.'); };
  player.play().catch(() => { end(); toast('Bu ses oynatılamadı.'); });
}
async function deleteClip (id) {
  const v = db.voice.find(x => x.id === id); if (!v) return;
  const r = await ask('Sesli not silinsin mi?', `${durTxt(v.dur)} uzunluğundaki kayıt silinecek.`, [['yes', 'Sil', 'danger'], [null, 'Vazgeç', 'ghost']]);
  if (r !== 'yes') return;
  db.voice = db.voice.filter(x => x.id !== id); persist();
  delClip(id).catch(() => {});
  refreshVoice(v.owner);
}
// Sahibi silinmiş ya da listede olmayan kayıtları temizle
async function cleanupVoice () {
  const owners = new Set([...db.tasks.map(t => 't:' + t.id), ...db.students.map(x => 's:' + x.id)]);
  const keep = db.voice.filter(v => owners.has(v.owner) || (st.formId && v.owner === 't:' + st.formId));
  if (keep.length !== db.voice.length) { db.voice = keep; persist(); }
  try {
    const ids = new Set(db.voice.map(v => v.id));
    for (const k of await clipKeys()) if (!ids.has(k)) delClip(k);
  } catch (e) { /* IndexedDB yok */ }
}

// ── Yedek: sesler base64 olarak eklenir ──────────────────────
async function exportClips () {
  const out = {};
  for (const v of db.voice) {
    try {
      const b = await getClip(v.id); if (!b) continue;
      out[v.id] = await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.onerror = () => res(null); fr.readAsDataURL(b); });
    } catch (e) { /* atla */ }
  }
  return out;
}
async function importClips (clips) {
  if (!clips || typeof clips !== 'object') return;
  for (const [id, url] of Object.entries(clips)) {
    if (typeof url !== 'string' || !url.startsWith('data:')) continue;
    try { await putClip(id, await (await fetch(url)).blob()); } catch (e) { /* atla */ }
  }
}

// ── Sesle yazma (konuşmayı yazıya çevir) ─────────────────────
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let dict = null; // { target, btn, sr, base }
function insertText (el, text) {
  text = String(text || '').trim(); if (!text) return;
  text = text[0].toLocaleUpperCase('tr-TR') + text.slice(1);
  const v = el.value.replace(/\s+$/, '');
  el.value = v ? `${v}${/[.!?:]$/.test(v) ? ' ' : '. '}${text}` : text;
  el.dispatchEvent(new Event('input', { bubbles: true }));
}
function dictBtnOff () { if (dict && dict.btn) { dict.btn.classList.remove('on'); dict.btn.textContent = '🎤 Sesle yaz'; } }
function dictate (btn) {
  const target = document.getElementById(btn.dataset.dictate); if (!target) return;
  if (dict) { const same = dict.btn === btn; stopDictate(); if (same) return; }
  if (NATIVE && typeof NATIVE.listen === 'function') {
    dict = { target, btn };
    btn.classList.add('on'); btn.textContent = '● Dinleniyor…';
    if (native('listen', 'Konuş, yazıya çevireyim') === false) { dictBtnOff(); dict = null; toast('Telefonda ses tanıma bulunamadı. Google uygulamasını güncelleyip tekrar dene.'); }
    return;
  }
  if (!SR) return toast('Bu tarayıcı sesle yazmayı desteklemiyor. Chrome ya da Android uygulamasını kullan.');
  const sr = new SR();
  sr.lang = 'tr-TR'; sr.interimResults = true; sr.continuous = true; sr.maxAlternatives = 1;
  dict = { target, btn, sr, base: target.value };
  btn.classList.add('on'); btn.textContent = '● Dinleniyor… (bitir)';
  let finalTxt = '';
  sr.onresult = e => {
    let interim = '';
    for (let i = e.resultIndex; i < e.results.length; i++) {
      if (e.results[i].isFinal) finalTxt += ' ' + e.results[i][0].transcript; else interim += e.results[i][0].transcript;
    }
    target.value = dict.base; insertText(target, (finalTxt + ' ' + interim).trim());
  };
  sr.onerror = e => {
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') toast('Mikrofon izni verilmedi.');
    else if (e.error === 'network') toast('Sesle yazma için internet bağlantısı gerekiyor.');
    else if (e.error === 'no-speech') toast('Ses duyulmadı, tekrar dene.');
  };
  sr.onend = () => { if (dict && dict.sr === sr) { dictBtnOff(); dict = null; } };
  try { sr.start(); } catch (e) { dictBtnOff(); dict = null; toast('Sesle yazma başlatılamadı.'); }
}
function stopDictate () {
  if (!dict) return;
  const d = dict; dict = null;
  if (d.sr) try { d.sr.stop(); } catch (e) { /* yok */ }
  dict = null; d.btn && (d.btn.classList.remove('on'), d.btn.textContent = '🎤 Sesle yaz');
}
// Android: ses tanıma sonucu (text boşsa iptal ya da hata)
window.ajandamSpeech = (text, err) => {
  const d = dict; if (!d) return;
  dictBtnOff(); dict = null;
  if (text) insertText(d.target, text);
  else if (err === 'nomatch') toast('Anlaşılamadı, tekrar dene.');
  else if (err && err !== 'cancel') toast('Ses tanıma kullanılamadı.');
};

// ── Olaylar ──────────────────────────────────────────────────
document.addEventListener('click', e => {
  const t = e.target;
  const r = t.closest('[data-vrec]'); if (r) { e.stopPropagation(); return startRec(r.dataset.vrec); }
  const p = t.closest('[data-vplay]'); if (p) { e.stopPropagation(); return playClip(p.dataset.vplay, p); }
  const d = t.closest('[data-vdel]'); if (d) { e.stopPropagation(); return deleteClip(d.dataset.vdel); }
  const m = t.closest('[data-dictate]'); if (m) { e.preventDefault(); e.stopPropagation(); return dictate(m); }
}, true);
$('#rec-stop').addEventListener('click', () => stopRec(true));
$('#rec-cancel').addEventListener('click', () => stopRec(false));
document.addEventListener('visibilitychange', () => { if (document.hidden && dict && dict.sr) stopDictate(); });
