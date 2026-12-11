/* Kloro — davranış katmanı · v1
   Sayfanın sonunda yükle. Kırılma filtresini ekler, cam parıltısını imlece bağlar,
   akan seçimleri ve kaydırıcıları kurar. window.Kloro ile yeni eklenen öğeler için init(). */
(function () {
  const root = document.documentElement
  const still = matchMedia('(prefers-reduced-motion: reduce)')

  // 1) Sıvı kırılma filtresi (yalnızca Chromium, diğerlerinde düz bulanık cam)
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('width', '0'); svg.setAttribute('height', '0'); svg.setAttribute('aria-hidden', 'true')
  svg.style.position = 'absolute'
  svg.innerHTML = '<filter id="kloro-refract" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">' +
    '<feTurbulence type="fractalNoise" baseFrequency="0.006 0.011" numOctaves="2" seed="7" result="n"/>' +
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="34" xChannelSelector="R" yChannelSelector="G"/></filter>'
  document.body.prepend(svg)
  if (window.chrome && CSS.supports('backdrop-filter', 'url(#kloro-refract)')) root.classList.add('kloro-refract-ok')

  // 2) Işık: cam parıltısı imleci takip eder
  let raf = 0, px = -999, py = -999
  addEventListener('pointermove', e => { px = e.clientX; py = e.clientY; if (!raf) raf = requestAnimationFrame(light) }, { passive: true })
  function light () {
    raf = 0
    document.querySelectorAll('.glass,.glass-thick').forEach(el => {
      const r = el.getBoundingClientRect()
      if (r.bottom < 0 || r.top > innerHeight) return
      el.style.setProperty('--mx', (px - r.left) + 'px')
      el.style.setProperty('--my', (py - r.top) + 'px')
    })
  }

  // 3) Akan seçim: damla önce uzar, sonra yeni yerine akar
  function segment (el) {
    if (el._kloro) return el._kloro.place()
    let thumb = el.querySelector('.seg-thumb')
    if (!thumb) { thumb = document.createElement('span'); thumb.className = 'seg-thumb'; el.prepend(thumb) }
    const opts = [...el.querySelectorAll('button')]
    let cur = Math.max(0, opts.findIndex(b => b.getAttribute('aria-selected') === 'true'))
    const put = b => { thumb.style.left = b.offsetLeft + 'px'; thumb.style.width = b.offsetWidth + 'px' }
    function set (i, animate) {
      const a = opts[cur], b = opts[i]
      opts.forEach((o, j) => o.setAttribute('aria-selected', String(j === i)))
      if (animate && !still.matches && a !== b) {
        const l = Math.min(a.offsetLeft, b.offsetLeft)
        const r = Math.max(a.offsetLeft + a.offsetWidth, b.offsetLeft + b.offsetWidth)
        thumb.style.left = l + 'px'; thumb.style.width = (r - l) + 'px'
        setTimeout(() => put(b), 150)
      } else put(b)
      if (animate && cur !== i) el.dispatchEvent(new CustomEvent('kloro:change', { detail: { index: i, value: b.dataset.value ?? b.textContent.trim() } }))
      cur = i
    }
    opts.forEach((b, i) => { b.setAttribute('role', 'tab'); b.addEventListener('click', () => set(i, true)) })
    el.setAttribute('role', 'tablist')
    el._kloro = { place: () => set(cur, false), set }
    set(cur, false)
  }

  // 4) Kaydırıcı dolgusu
  function range (input) {
    if (input._kloro) return
    input._kloro = true
    const upd = () => input.style.setProperty('--v', ((input.value - input.min) / (input.max - input.min) * 100) + '%')
    input.addEventListener('input', upd); upd()
  }

  // 5) İlerleme: Kloro.progress(tüp, 40, etiket?) → "%40"
  function progress (tube, pct, label) {
    pct = Math.max(0, Math.min(100, Math.round(pct)))
    tube.style.setProperty('--p', pct + '%')
    tube.setAttribute('role', 'progressbar'); tube.setAttribute('aria-valuemin', '0'); tube.setAttribute('aria-valuemax', '100')
    tube.setAttribute('aria-valuenow', String(pct))
    if (label) label.textContent = '%' + pct
  }

  // 6) Menülerde akan cam vurgu: imleç öğeden öğeye geçerken vurgu önce iki
  //    öğeyi kaplayacak kadar uzar, sonra yeni öğeye toplanır; çıkınca söner.
  const MENUS = '.dock,.nav-bar,.nav-rail,.menu'
  const ITEMS = '.menu-item,.dock > button'
  function hover (box) {
    if (box._kloroHover) return
    box._kloroHover = true
    const blob = document.createElement('span')
    blob.className = 'hover-blob'; blob.setAttribute('aria-hidden', 'true')
    box.prepend(blob)
    let last = null
    const rect = el => ({ l: el.offsetLeft, t: el.offsetTop, w: el.offsetWidth, h: el.offsetHeight })
    const put = r => { blob.style.left = r.l + 'px'; blob.style.top = r.t + 'px'; blob.style.width = r.w + 'px'; blob.style.height = r.h + 'px' }
    function go (item) {
      if (item === last) return
      const b = rect(item)
      if (!last || still.matches) {
        blob.style.transition = 'none'; put(b); blob.offsetWidth; blob.style.transition = ''
      } else {
        const a = rect(last)
        const l = Math.min(a.l, b.l), t = Math.min(a.t, b.t)
        put({ l, t, w: Math.max(a.l + a.w, b.l + b.w) - l, h: Math.max(a.t + a.h, b.t + b.h) - t })
        clearTimeout(blob._t); blob._t = setTimeout(() => put(b), 120)
      }
      last = item
      box.classList.add('is-hovering')
    }
    box.addEventListener('pointerover', e => {
      const item = e.target.closest(ITEMS)
      if (item && box.contains(item) && item.closest(MENUS) === box) go(item)
    })
    box.addEventListener('pointerleave', () => { box.classList.remove('is-hovering'); last = null })
    box.addEventListener('focusin', e => { const item = e.target.closest(ITEMS); if (item && item.closest(MENUS) === box) go(item) })
    box.addEventListener('focusout', e => { if (!box.contains(e.relatedTarget)) { box.classList.remove('is-hovering'); last = null } })
  }

  function init (scope = document) {
    scope.querySelectorAll('.seg').forEach(segment)
    scope.querySelectorAll('input[type=range].kloro-range').forEach(range)
    scope.querySelectorAll(MENUS).forEach(hover)
  }
  window.Kloro = { init, segment, range, progress, hover }
  init()
  addEventListener('resize', () => document.querySelectorAll('.seg').forEach(s => s._kloro && s._kloro.place()))
  if (document.fonts) document.fonts.ready.then(() => document.querySelectorAll('.seg').forEach(s => s._kloro && s._kloro.place()))
})()
