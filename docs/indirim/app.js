/* İndirim Botu — site mantığı.
   Veriler depodaki docs/indirim/data/ klasöründe durur. Okuma herkese açık;
   yazma (takip listesi, sohbet) ve botu tetikleme için GitHub anahtarı gerekir. */
'use strict'

const REPO = 'asil74775-arch/coode'
const DAL = 'main'
const VERI = 'docs/indirim/data/'
const API = 'https://api.github.com/repos/' + REPO

const $ = s => document.querySelector(s)

// ── Cihaza özel ayarlar (localStorage) ───────────────────────
const VARSAYILAN = { tema: 'sistem', yazi: 'normal', cam: false, hareket: false, acilis: 'takip', kurus: true, yenile: true, minDusus: 0 }
const ayar = { ...VARSAYILAN, ...(() => { try { return JSON.parse(localStorage.getItem('indirim.ayarlar')) || {} } catch (_) { return {} } })() }
function ayarKaydet () { localStorage.setItem('indirim.ayarlar', JSON.stringify(ayar)) }
function ayarUygula () {
  const kok = document.documentElement
  if (ayar.tema === 'sistem') delete kok.dataset.theme
  else kok.dataset.theme = ayar.tema === 'koyu' ? 'dark' : 'light'
  const koyu = ayar.tema === 'koyu' || (ayar.tema === 'sistem' && matchMedia('(prefers-color-scheme: dark)').matches)
  document.querySelectorAll('meta[name=theme-color]').forEach(m => { m.content = koyu ? '#06110b' : '#eaf5ee'; m.removeAttribute('media') })
  kok.classList.toggle('az-cam', ayar.cam)
  kok.classList.toggle('az-hareket', ayar.hareket)
  document.body.style.zoom = { kucuk: 0.9, normal: 1, buyuk: 1.12 }[ayar.yazi] || 1
}
ayarUygula()
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', ayarUygula)
const token = () => localStorage.getItem('indirim.token') || ''

// ── Yardımcılar ──────────────────────────────────────────────
function el (tag, attrs = {}, ...kids) {
  const e = document.createElement(tag)
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue
    if (k === 'class') e.className = v
    else if (k.startsWith('on')) e.addEventListener(k.slice(2), v)
    else e.setAttribute(k, v)
  }
  for (const k of kids.flat()) if (k != null && k !== false) e.append(k.nodeType ? k : String(k))
  return e
}
const guvenliLink = u => (typeof u === 'string' && u.startsWith('https://')) ? u : null
const tl = f => f == null ? '-' : new Intl.NumberFormat('tr-TR', { maximumFractionDigits: ayar.kurus ? 2 : 0 }).format(f) + ' TL'
const yuzde = n => '%' + new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 }).format(n)
function zaman (iso) {
  if (!iso) return 'henüz yok'
  const d = new Date(iso), fark = (Date.now() - d) / 60000
  if (fark < 1) return 'az önce'
  if (fark < 60) return Math.round(fark) + ' dk önce'
  if (fark < 1440) return Math.round(fark / 60) + ' sa önce'
  return d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' }) + ' ' + d.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' })
}
function resim (src, alt) {
  const u = guvenliLink(src)
  return u ? el('img', { src: u, alt: alt || '', loading: 'lazy', referrerpolicy: 'no-referrer' }) : el('span', { class: 'glass-thin', style: 'width:72px;height:72px;border-radius:12px;display:block' })
}
let toastT
function toast (metin, hata) {
  document.querySelector('.toast')?.remove()
  const t = el('div', { class: 'toast glass-thick', role: 'status' }, el('span', { class: 'dot', style: hata ? 'background:var(--danger);box-shadow:none' : '' }), metin)
  document.body.append(t)
  clearTimeout(toastT); toastT = setTimeout(() => t.remove(), 4200)
}
const b64 = s => btoa(String.fromCharCode(...new TextEncoder().encode(s)))
const unb64 = s => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g, '')), c => c.charCodeAt(0)))

// ── GitHub ───────────────────────────────────────────────────
async function gh (yol, secenek = {}) {
  const r = await fetch(API + yol, {
    ...secenek,
    cache: 'no-store',
    headers: { Accept: 'application/vnd.github+json', Authorization: 'Bearer ' + token(), ...(secenek.headers || {}) }
  })
  if (r.status === 401) throw new Error('GitHub anahtarı geçersiz ya da süresi dolmuş')
  if (r.status === 403) throw new Error('Anahtarın izinleri yetmiyor (Contents ve Actions: Read and write)')
  return r
}

// Dosyayı oku: anahtar varsa GitHub'dan en güncel hâli, yoksa sitenin kopyası.
async function oku (ad, varsayilan) {
  try {
    if (token()) {
      const r = await gh('/contents/' + VERI + ad + '?ref=' + DAL)
      if (r.status === 404) return { veri: varsayilan, sha: null }
      if (!r.ok) throw new Error('GitHub ' + r.status)
      const j = await r.json()
      return { veri: JSON.parse(unb64(j.content)), sha: j.sha }
    }
    const r = await fetch('data/' + ad + '?t=' + Date.now(), { cache: 'no-store' })
    if (!r.ok) return { veri: varsayilan, sha: null }
    return { veri: await r.json(), sha: null }
  } catch (e) {
    if (token()) throw e
    return { veri: varsayilan, sha: null }
  }
}

// Dosyayı değiştir: en güncel hâli okuyup `degistir` ile düzenler, çakışırsa yeniden dener.
async function guncelle (ad, varsayilan, degistir, mesaj) {
  if (!token()) { ayarlariAc(); throw new Error('Önce bağlantı ayarını yap') }
  for (let deneme = 0; deneme < 3; deneme++) {
    const { veri, sha } = await oku(ad, varsayilan)
    const yeni = degistir(structuredClone(veri))
    const r = await gh('/contents/' + VERI + ad, {
      method: 'PUT',
      body: JSON.stringify({ message: mesaj, branch: DAL, sha: sha || undefined, content: b64(JSON.stringify(yeni, null, 1) + '\n') })
    })
    if (r.ok) return yeni
    if (r.status !== 409 && r.status !== 422) throw new Error('Kaydedilemedi (GitHub ' + r.status + ')')
    await new Promise(res => setTimeout(res, 800))
  }
  throw new Error('Kaydedilemedi, biraz sonra tekrar dene')
}

async function calistir (dosya, girdiler) {
  if (!token()) { ayarlariAc(); throw new Error('Önce bağlantı ayarını yap') }
  const r = await gh('/actions/workflows/' + dosya + '/dispatches', { method: 'POST', body: JSON.stringify({ ref: DAL, inputs: girdiler }) })
  if (!r.ok) throw new Error('Bot başlatılamadı (GitHub ' + r.status + ')')
}

// ── Ayarlar penceresi ────────────────────────────────────────
let botAyar = { mail: { acik: true, kosul: 'her', min_yuzde: 5, min60: true } }
const segSec = (id, deger) => {
  const el = $(id), i = [...el.querySelectorAll('button')].findIndex(b => b.dataset.value === deger)
  Kloro.segment(el); el._kloro.set(Math.max(0, i), false)
}
const segDeger = id => $(id).querySelector('[aria-selected="true"]')?.dataset.value
function aralikYaz () {
  $('#ayMinDususYazi').textContent = '%' + $('#ayMinDusus').value
  $('#ayMailYuzdeYazi').textContent = '%' + $('#ayMailYuzde').value
  $('#ayYuzdeSatir').hidden = segDeger('#ayKosul') !== 'yuzde'
}

async function ayarlariAc () {
  $('#token').value = token()
  $('#ayCam').checked = ayar.cam; $('#ayHareket').checked = ayar.hareket
  $('#ayKurus').checked = ayar.kurus; $('#ayYenile').checked = ayar.yenile
  $('#ayMinDusus').value = ayar.minDusus
  $('#ayarlar').showModal()
  segSec('#ayTema', ayar.tema); segSec('#ayYazi', ayar.yazi); segSec('#ayAcilis', ayar.acilis)
  try { botAyar = (await oku('ayarlar.json', botAyar)).veri } catch (_) {}
  const m = { acik: true, kosul: 'her', min_yuzde: 5, min60: true, ...(botAyar.mail || {}) }
  $('#ayMail').checked = m.acik; $('#ayMin60').checked = m.min60; $('#ayMailYuzde').value = m.min_yuzde
  segSec('#ayKosul', m.kosul)
  Kloro.range($('#ayMinDusus')); Kloro.range($('#ayMailYuzde'))
  $('#ayMinDusus').dispatchEvent(new Event('input')); $('#ayMailYuzde').dispatchEvent(new Event('input'))
  $('#ayBotDurum').textContent = token() ? '' : 'Kaydetmek için önce bağlantı anahtarı gerekir.'
  aralikYaz()
}
$('#ayarBtn').addEventListener('click', ayarlariAc)
$('#ayarKapat').addEventListener('click', () => $('#ayarlar').close())
$('#ayarlar').addEventListener('click', e => { if (e.target === $('#ayarlar')) $('#ayarlar').close() })

// Görünüm ve uygulama ayarları anında uygulanır
for (const [id, anahtar] of [['#ayTema', 'tema'], ['#ayYazi', 'yazi'], ['#ayAcilis', 'acilis']]) {
  $(id).addEventListener('kloro:change', e => { ayar[anahtar] = e.detail.value; ayarKaydet(); ayarUygula() })
}
for (const [id, anahtar] of [['#ayCam', 'cam'], ['#ayHareket', 'hareket'], ['#ayKurus', 'kurus'], ['#ayYenile', 'yenile']]) {
  $(id).addEventListener('change', e => {
    ayar[anahtar] = e.target.checked; ayarKaydet(); ayarUygula()
    if (anahtar === 'kurus') { takipCiz(); firsatCiz(); mesajCiz() }
    if (anahtar === 'yenile') otomatikYenile()
  })
}
$('#ayMinDusus').addEventListener('input', e => { ayar.minDusus = Number(e.target.value); ayarKaydet(); aralikYaz(); firsatCiz() })
$('#ayMailYuzde').addEventListener('input', aralikYaz)
$('#ayKosul').addEventListener('kloro:change', aralikYaz)

$('#ayBotKaydet').addEventListener('click', async () => {
  const mail = { acik: $('#ayMail').checked, kosul: segDeger('#ayKosul') || 'her',
    min_yuzde: Number($('#ayMailYuzde').value), min60: $('#ayMin60').checked }
  try {
    botAyar = await guncelle('ayarlar.json', {}, d => ({ ...d, mail }), 'Ayarlar: mail bildirimleri güncellendi')
    $('#ayBotDurum').textContent = 'Kaydedildi, bir sonraki taramadan itibaren geçerli.'
    toast('Bildirim ayarları kaydedildi')
  } catch (err) { toast(err.message, true) }
})

$('#tokenKaydet').addEventListener('click', async () => {
  const t = $('#token').value.trim()
  if (!t) return toast('Önce anahtarı yapıştır', true)
  localStorage.setItem('indirim.token', t)
  await baglantiKontrol(); yukle()
  toast($('#baglanti').lastElementChild.textContent === 'Bağlı' ? 'Bağlandı' : 'Anahtar kaydedildi ama bağlantı kurulamadı', $('#baglanti').lastElementChild.textContent !== 'Bağlı')
})
$('#tokenSil').addEventListener('click', async () => {
  if (!confirm('Bu cihazdaki GitHub anahtarı silinsin mi?')) return
  localStorage.removeItem('indirim.token'); $('#token').value = ''
  await baglantiKontrol(); yukle(); toast('Anahtar silindi')
})

let yenileT
function otomatikYenile () {
  clearInterval(yenileT)
  if (ayar.yenile) yenileT = setInterval(() => { if (!document.hidden && !$('#ayarlar').open) yukle() }, 600000)
}

async function baglantiKontrol () {
  const b = $('#baglanti'), yazi = b.lastElementChild, nokta = b.firstElementChild
  if (!token()) { yazi.textContent = 'Sadece okuma'; nokta.className = 'dot'; nokta.style.cssText = 'background:var(--warning);box-shadow:none'; return }
  try {
    const r = await gh('')
    const ok = r.ok && (await r.json()).permissions?.push
    yazi.textContent = ok ? 'Bağlı' : 'Yazma izni yok'
    nokta.className = ok ? 'dot live' : 'dot'
    nokta.style.cssText = ok ? '' : 'background:var(--danger);box-shadow:none'
  } catch (e) { yazi.textContent = 'Anahtar hatalı'; nokta.style.cssText = 'background:var(--danger);box-shadow:none' }
}

// ── Ekranlar ─────────────────────────────────────────────────
const dok = document.querySelectorAll('.dock button')
function ekranAc (ad) {
  document.querySelectorAll('.screen').forEach(s => { s.hidden = s.id !== ad })
  dok.forEach(b => b.setAttribute('aria-current', String(b.dataset.ekran === ad)))
  history.replaceState(null, '', '#' + ad)
  if (ad === 'firsat') requestAnimationFrame(() => $('#sirala')._kloro?.place())
}
dok.forEach(b => b.addEventListener('click', () => ekranAc(b.dataset.ekran)))

// ── Takip ────────────────────────────────────────────────────
let takip = { urunler: [] }, fiyatlar = { urunler: {} }

function cizgi (gecmis) {
  const g = (gecmis || []).slice(0, 30).reverse()
  if (g.length < 2) return null
  const fs = g.map(k => k.fiyat), min = Math.min(...fs), max = Math.max(...fs), w = 120, h = 32
  const d = fs.map((f, i) => (i ? 'L' : 'M') + (i / (fs.length - 1) * (w - 4) + 2).toFixed(1) + ' ' + (max === min ? h / 2 : (h - 4) - (f - min) / (max - min) * (h - 8) + 2).toFixed(1)).join(' ')
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('class', 'spark'); s.setAttribute('aria-label', 'Son 6 ay fiyat değişimi')
  const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d); s.append(p)
  return s
}

function takipCiz () {
  const liste = $('#takipListe'); liste.replaceChildren()
  $('#takipAlt').textContent = fiyatlar.guncellendi
    ? 'Son kontrol: ' + zaman(fiyatlar.guncellendi) + '. Günde 4 kez (06:23, 12:23, 18:23, 00:23) tüm mağazalar kontrol edilir; fiyat düşünce mail gelir.'
    : 'Yazdığın ürünler günde 4 kez (06:23, 12:23, 18:23, 00:23) tüm mağazalarda kontrol edilir; fiyat düşünce mail gelir.'
  if (!takip.urunler.length) {
    liste.append(el('div', { class: 'empty glass' }, el('h3', {}, 'Takip listen boş'), el('p', { class: 'muted' }, 'Yukarıya bir ürün adı yaz. Ne kadar net yazarsan (marka, model, hafıza) o kadar doğru ürün bulunur.')))
    return
  }
  for (const t of [...takip.urunler].reverse()) {
    const f = fiyatlar.urunler?.[t.id] || {}
    const enDusuk = f.fiyat != null && f.min60 != null && f.fiyat <= f.min60
    const hedefte = t.hedef && f.fiyat != null && f.fiyat <= t.hedef
    const link = guvenliLink(f.link) || guvenliLink(f.akakce)
    liste.append(el('article', { class: 'item glass' },
      resim(f.resim, f.ad),
      el('div', {},
        el('h3', {}, f.ad || t.sorgu),
        f.fiyat != null
          ? el('div', { class: 'row', style: 'gap:16px' }, el('span', { class: 'price' }, tl(f.fiyat)), cizgi(f.gecmis))
          : el('div', { class: 'muted small row', style: 'gap:8px' }, f.hata ? '' : [el('span', { class: 'dot live' }), 'Bot fiyatı ve görseli arıyor, birkaç dakika sürebilir']),
        el('div', { class: 'meta' },
          f.satici && el('span', {}, 'En ucuz: ' + f.satici),
          f.teklif_sayisi && el('span', { class: 'muted' }, f.teklif_sayisi + ' satıcı'),
          enDusuk && el('span', { class: 'badge' }, el('span', { class: 'dot' }), '2 ayın en düşüğü'),
          f.min60 != null && !enDusuk && el('span', { class: 'muted' }, '2 ayın en düşüğü: ' + tl(f.min60)),
          t.hedef && el('span', { class: hedefte ? 'badge' : 'muted' }, (hedefte ? '✓ ' : '') + 'Hedef ' + tl(t.hedef)),
          f.hata && el('span', { class: 'err' }, '⚠ ' + f.hata),
          f.kontrol && el('span', { class: 'muted' }, zaman(f.kontrol)))
      ),
      el('div', { class: 'acts' },
        link && el('a', { class: 'btn btn-glass press', href: link, target: '_blank', rel: 'noopener noreferrer' }, 'Satıcıya git'),
        guvenliLink(f.akakce) && f.link && el('a', { class: 'small muted', href: f.akakce, target: '_blank', rel: 'noopener noreferrer' }, 'Tüm fiyatlar'),
        el('button', { class: 'btn btn-glass btn-danger press', onclick: () => takipSil(t), 'aria-label': 'Takipten çıkar: ' + (f.ad || t.sorgu) }, 'Çıkar'))
    ))
  }
}

$('#ekleForm').addEventListener('submit', async e => {
  e.preventDefault()
  const sorgu = $('#sorgu').value.trim()
  const h = $('#hedef').value.replace(/\./g, '').replace(',', '.').replace(/[^\d.]/g, '')
  if (!sorgu) return
  const yeni = { id: 't' + Date.now().toString(36), sorgu, hedef: h ? Number(h) : null, eklendi: new Date().toISOString() }
  try {
    takip = await guncelle('takip.json', { urunler: [] }, d => { d.urunler.push(yeni); return d }, 'Takibe eklendi: ' + sorgu.slice(0, 60))
    $('#sorgu').value = ''; $('#hedef').value = ''
    takipCiz()
    toast('Eklendi. Fiyatı bulmak için bot şimdi çalışıyor (1-2 dk).')
    calistir('indirim.yml', { mod: 'takip' }).then(fiyatiBekle).catch(err => toast(err.message, true))
  } catch (err) { toast(err.message, true) }
})

async function takipSil (t) {
  if (!confirm('"' + t.sorgu + '" takipten çıkarılsın mı?')) return
  try {
    takip = await guncelle('takip.json', { urunler: [] }, d => { d.urunler = d.urunler.filter(x => x.id !== t.id); return d }, 'Takipten çıkarıldı: ' + t.sorgu.slice(0, 60))
    takipCiz()
  } catch (err) { toast(err.message, true) }
}

$('#simdiKontrol').addEventListener('click', async () => {
  try { await calistir('indirim.yml', { mod: 'takip' }); toast('Bot başladı. Birkaç dakika içinde fiyatlar yenilenecek.'); setTimeout(yukle, 150000) } catch (err) { toast(err.message, true) }
})

// ── Fırsatlar ────────────────────────────────────────────────
let firsatlar = { urunler: [] }, kategori = null, siralama = 'dusus'
const kategoriAdi = k => (k || 'diğer').replace(/-/g, ' ').replace(/^./, c => c.toLocaleUpperCase('tr-TR'))

function firsatCiz () {
  $('#firsatAlt').textContent = firsatlar.guncellendi
    ? `${firsatlar.urunler.length} ürün şu an son 2 ayın en düşük fiyatında · ${zaman(firsatlar.guncellendi)} güncellendi`
    : 'İndirime giren ve şu an son 2 ayın en düşük fiyatında olan ürünler. İlk liste botun ilk çalışmasından sonra gelir.'
  const sayac = {}
  firsatlar.urunler.forEach(u => { sayac[u.kategori] = (sayac[u.kategori] || 0) + 1 })
  const ks = Object.entries(sayac).sort((a, b) => b[1] - a[1]).slice(0, 12)
  const kc = $('#kategoriler'); kc.replaceChildren()
  if (ks.length > 1) {
    kc.append(el('button', { class: 'chip press', 'aria-pressed': String(!kategori), onclick: () => { kategori = null; firsatCiz() } }, 'Hepsi'))
    ks.forEach(([k, n]) => kc.append(el('button', { class: 'chip press', 'aria-pressed': String(kategori === k), onclick: () => { kategori = k; firsatCiz() } }, kategoriAdi(k) + ' ', el('span', { class: 'num muted' }, n))))
  }
  const q = $('#firsatAra').value.trim().toLocaleLowerCase('tr-TR')
  let us = firsatlar.urunler.filter(u => (!kategori || u.kategori === kategori) && (u.dusus_yuzde || 0) >= ayar.minDusus && (!q || (u.ad || '').toLocaleLowerCase('tr-TR').includes(q)))
  us = us.sort(siralama === 'ucuz' ? (a, b) => a.fiyat - b.fiyat : (a, b) => (b.dusus_yuzde || 0) - (a.dusus_yuzde || 0))
  const g = $('#firsatListe'); g.replaceChildren()
  if (!us.length) { g.append(el('div', { class: 'empty glass', style: 'grid-column:1/-1' }, el('h3', {}, 'Burada henüz ürün yok'), el('p', { class: 'muted' }, firsatlar.urunler.length ? 'Aramanı ya da kategoriyi değiştir.' : 'Bot her sabah 06:23 civarında listeyi yeniler.'))); return }
  for (const u of us.slice(0, 300)) {
    const link = guvenliLink(u.link) || guvenliLink(u.akakce)
    g.append(el('a', { class: 'card glass press', href: link || '#', target: '_blank', rel: 'noopener noreferrer' },
      resim(u.resim, u.ad),
      el('h3', {}, u.ad),
      el('div', { class: 'meta' }, el('span', {}, u.satici || ''), u.dusus_yuzde ? el('span', { class: 'pct' }, '↓ ' + yuzde(u.dusus_yuzde)) : null),
      el('div', { class: 'bottom' }, el('span', { class: 'price', style: 'font-size:20px' }, tl(u.fiyat)), u.onceki ? el('span', { class: 'old' }, tl(u.onceki)) : null)
    ))
  }
}
$('#firsatAra').addEventListener('input', firsatCiz)
$('#sirala').addEventListener('kloro:change', e => { siralama = e.detail.value; firsatCiz() })

// ── Ürün bul ─────────────────────────────────────────────────
let sohbetler = { sohbetler: [] }, aktif = null, bekleT = null

const copKutusu = () => {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true')
  s.innerHTML = '<path d="M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3"/>'
  return s
}

function sohbetListeCiz () {
  const n = $('#sohbetListe')
  n.querySelectorAll('.sohbet-satir,.muted,.tumunu-sil').forEach(x => x.remove())
  if (!sohbetler.sohbetler.length) n.append(el('p', { class: 'muted small', style: 'padding:8px 14px;margin:0' }, 'Kayıtlı sohbet yok'))
  for (const s of sohbetler.sohbetler) {
    n.append(el('div', { class: 'sohbet-satir' },
      el('button', { class: 'menu-item', 'aria-current': String(aktif?.id === s.id), onclick: () => sohbetAc(s.id) }, s.baslik),
      el('button', { class: 'sil press', title: 'Sohbeti sil', 'aria-label': 'Sohbeti sil: ' + s.baslik, onclick: () => sohbetSil([s.id], '"' + s.baslik + '" sohbeti silinsin mi?') }, copKutusu())))
  }
  if (sohbetler.sohbetler.length > 1) {
    n.append(el('button', { class: 'tumunu-sil btn btn-glass btn-danger press', onclick: () => sohbetSil(sohbetler.sohbetler.map(s => s.id), 'Kayıtlı ' + sohbetler.sohbetler.length + ' sohbetin hepsi silinsin mi? Bu geri alınamaz.') }, 'Tümünü sil'))
  }
}

// Sohbet dosyalarını depodan siler, sonra listeden çıkarır.
async function sohbetSil (idler, soru) {
  if (!token()) { ayarlariAc(); return }
  if (!confirm(soru)) return
  let silinen = 0
  try {
    for (const id of idler) {
      const yol = '/contents/' + VERI + 'sohbetler/' + id + '.json'
      for (let deneme = 0; deneme < 3; deneme++) {
        const r = await gh(yol + '?ref=' + DAL)
        if (r.status === 404) break
        if (!r.ok) throw new Error('Silinemedi (GitHub ' + r.status + ')')
        const { sha } = await r.json()
        const d = await gh(yol, { method: 'DELETE', body: JSON.stringify({ message: 'Ürün bul: sohbet silindi', sha, branch: DAL }) })
        if (d.ok || d.status === 404) break
        if (d.status !== 409 && d.status !== 422) throw new Error('Silinemedi (GitHub ' + d.status + ')')
        await new Promise(res => setTimeout(res, 800))
      }
      silinen++
    }
  } catch (err) { toast(err.message, true) }
  const gidenler = new Set(idler.slice(0, silinen))
  if (!gidenler.size) return
  try {
    sohbetler = await guncelle('sohbetler/index.json', { sohbetler: [] }, d => {
      d.sohbetler = d.sohbetler.filter(s => !gidenler.has(s.id)); return d
    }, 'Ürün bul: sohbet listesi güncellendi')
  } catch (err) { toast(err.message, true) }
  if (aktif && gidenler.has(aktif.id)) { clearTimeout(bekleT); aktif = null; mesajCiz() }
  sohbetListeCiz()
  toast(gidenler.size === 1 ? 'Sohbet silindi' : gidenler.size + ' sohbet silindi')
}

function mesajCiz () {
  const m = $('#mesajlar'); m.replaceChildren()
  if (!aktif) {
    m.append(el('div', { class: 'msg bot' }, 'Merhaba! Ne almak istiyorsun? Özellikleri, bütçeni ve hangi yıl ya da sonrasında çıkmış olması gerektiğini yaz. Uygun ürünleri bulup en ucuz fiyatlarını ve linklerini getiririm.'))
  } else {
    for (const x of aktif.mesajlar) {
      const kutu = el('div', { class: 'msg ' + (x.rol === 'kullanici' ? 'me' : 'bot') + (x.hata ? ' err' : '') }, x.metin || '')
      if (x.urunler?.length) {
        kutu.append(el('div', { class: 'found' }, x.urunler.map((u, i) => el('div', { class: 'item' },
          resim(u.resim, u.ad),
          el('div', {},
            el('div', { style: 'font-weight:600' }, (i === 0 ? '★ ' : '') + u.ad),
            el('div', { class: 'meta' }, el('span', { class: 'price' }, tl(u.fiyat)), u.satici && el('span', {}, u.satici),
              u.cikis_yili && el('span', { class: 'muted' }, 'Çıkış ' + u.cikis_yili),
              u.min60 != null && u.fiyat <= u.min60 && el('span', { class: 'badge' }, '2 ayın en düşüğü'))),
          el('div', { class: 'acts' },
            guvenliLink(u.link) && el('a', { class: 'btn btn-glass press', href: u.link, target: '_blank', rel: 'noopener noreferrer' }, 'Satıcıya git'),
            el('button', { class: 'btn btn-glass press', onclick: () => takibeAl(u) }, 'Takibe al'))
        ))))
      }
      if (x.zaman) kutu.append(el('span', { class: 'when' }, zaman(x.zaman)))
      m.append(kutu)
    }
    if (aktif.durum === 'bekliyor') {
      m.append(el('div', { class: 'waiting', role: 'status' }, el('span', { class: 'small' }, 'Mağazalarda arıyorum… genelde 1-3 dakika sürer.'), el('div', { class: 'tube indet' }, el('i'))))
    }
  }
  $('#gonder').disabled = aktif?.durum === 'bekliyor'
  m.scrollTop = m.scrollHeight
}

async function sohbetAc (id) {
  clearTimeout(bekleT)
  try {
    aktif = (await oku('sohbetler/' + id + '.json', null)).veri
    sohbetListeCiz(); mesajCiz()
    if (aktif?.durum === 'bekliyor') bekle(id, 0)
  } catch (err) { toast(err.message, true) }
}

function bekle (id, n) {
  clearTimeout(bekleT)
  if (n > 50) { toast('Cevap gecikti. Sayfayı sonra yenileyip tekrar bak.', true); return }
  bekleT = setTimeout(async () => {
    try {
      const s = (await oku('sohbetler/' + id + '.json', null)).veri
      if (aktif?.id !== id) return
      if (s && s.durum !== 'bekliyor') { aktif = s; mesajCiz(); return }
    } catch (_) {}
    bekle(id, n + 1)
  }, 8000)
}

$('#yeniSohbet').addEventListener('click', () => { clearTimeout(bekleT); aktif = null; sohbetListeCiz(); mesajCiz(); $('#soru').focus() })
$('#soru').addEventListener('input', e => { e.target.style.height = 'auto'; e.target.style.height = e.target.scrollHeight + 'px' })
$('#soru').addEventListener('keydown', e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); $('#soruForm').requestSubmit() } })

$('#soruForm').addEventListener('submit', async e => {
  e.preventDefault()
  const metin = $('#soru').value.trim()
  if (!metin || aktif?.durum === 'bekliyor') return
  const yeniMi = !aktif
  const id = aktif?.id || (Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 6))
  const mesaj = { rol: 'kullanici', metin, zaman: new Date().toISOString() }
  try {
    $('#gonder').disabled = true
    aktif = await guncelle('sohbetler/' + id + '.json', null, d => {
      d = d || { id, baslik: metin.slice(0, 60), olusturuldu: mesaj.zaman, mesajlar: [] }
      d.mesajlar.push(mesaj); d.durum = 'bekliyor'; d.guncellendi = mesaj.zaman
      return d
    }, 'Ürün bul: yeni soru')
    $('#soru').value = ''; $('#soru').style.height = ''
    mesajCiz()
    if (yeniMi) {
      sohbetler = await guncelle('sohbetler/index.json', { sohbetler: [] }, d => {
        d.sohbetler = [{ id, baslik: aktif.baslik, olusturuldu: aktif.olusturuldu }, ...d.sohbetler.filter(s => s.id !== id)]
        return d
      }, 'Ürün bul: sohbet kaydedildi')
      sohbetListeCiz()
    }
    await calistir('urun-bul.yml', { sohbet: id })
    bekle(id, 0)
  } catch (err) { toast(err.message, true); $('#gonder').disabled = false }
})

async function takibeAl (u) {
  const sorgu = guvenliLink(u.akakce) || u.ad
  try {
    takip = await guncelle('takip.json', { urunler: [] }, d => { d.urunler.push({ id: 't' + Date.now().toString(36), sorgu, hedef: null, eklendi: new Date().toISOString() }); return d }, 'Takibe eklendi: ' + u.ad.slice(0, 60))
    fiyatlar.urunler = fiyatlar.urunler || {}
    takipCiz(); toast('Takip listesine eklendi')
    calistir('indirim.yml', { mod: 'takip' }).then(fiyatiBekle).catch(() => {})
  } catch (err) { toast(err.message, true) }
}

// Bot çalışırken fiyatı henüz gelmeyen ürünler için listeyi kendiliğinden yeniler.
let fiyatT
function fiyatiBekle (n = 0) {
  clearTimeout(fiyatT)
  if (n > 30) return
  fiyatT = setTimeout(async () => {
    try { fiyatlar = (await oku('fiyatlar.json', { urunler: {} })).veri; takipCiz() } catch (_) {}
    if (takip.urunler.some(t => !fiyatlar.urunler?.[t.id])) fiyatiBekle(n + 1)
  }, 15000)
}

// ── Başlangıç ────────────────────────────────────────────────
async function yukle () {
  try {
    const [t, f, fr, s] = await Promise.all([
      oku('takip.json', { urunler: [] }), oku('fiyatlar.json', { urunler: {} }),
      oku('firsatlar.json', { urunler: [] }), oku('sohbetler/index.json', { sohbetler: [] })])
    takip = t.veri; fiyatlar = f.veri; firsatlar = fr.veri; sohbetler = s.veri
  } catch (err) { toast(err.message, true) }
  takipCiz(); firsatCiz(); sohbetListeCiz(); mesajCiz()
}

yukle().then(() => { if (takip.urunler.some(t => !fiyatlar.urunler?.[t.id])) fiyatiBekle() })
ekranAc(['takip', 'firsat', 'bul'].includes(location.hash.slice(1)) ? location.hash.slice(1) : ayar.acilis)
otomatikYenile()
// Masaüstü uygulamasının içindeyken indirme bölümünü gizle
// Uygulamanın içindeyken indirme bölümünü gösterme; telefonda Android'i öne al
if (/IndirimBotu(Masaustu|Mobil)/.test(navigator.userAgent)) $('#masaustuBolum').hidden = true
else if (/Android/.test(navigator.userAgent)) $('#indirAndroid').after($('#indirWindows'))
baglantiKontrol()
