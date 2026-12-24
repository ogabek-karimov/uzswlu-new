<script setup lang="ts">
// Qishki bezak (faqat dekabr–fevral, Toshkent vaqti): header ustida qor parchalari yog'adi — menyu yozuvlari, ikonkalar va tugmalar
// ustiga qo'nib bir necha soniya turadi, so'ng sirg'alib pastga tushadi. Faqat brauzerda; bosishga xalaqit bermaydi (pointer-events: none);
// «harakatni kamaytirish» yoqilgan bo'lsa yoki sahifa ko'rinmasa — to'xtaydi.
const canvas = ref<HTMLCanvasElement>()
const on = ref(false)

type Flake = { x: number, y: number, r: number, vy: number, phase: number, sway: number, rest: number, skip: number, alpha: number }
type Surface = { left: number, right: number, top: number }

const isWinter = () => [11, 0, 1].includes(Number(new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Tashkent', month: 'numeric' }).format(new Date())) - 1)

let raf = 0
let surfTimer: ReturnType<typeof setInterval> | undefined
let ro: ResizeObserver | undefined
let stopMotion: (() => void) | undefined

onMounted(() => {
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)')
  const start = () => {
    on.value = isWinter() && !motion.matches
    if (on.value) nextTick(run)
  }
  const change = () => { cancelAnimationFrame(raf); clearInterval(surfTimer); ro?.disconnect(); start() }
  motion.addEventListener('change', change)
  stopMotion = () => motion.removeEventListener('change', change)
  start()
})

function run() {
  const cv = canvas.value
  const header = cv?.parentElement
  const ctx = cv?.getContext('2d')
  if (!cv || !header || !ctx) return

  let w = 0
  let h = 0
  let dpr = 1
  let surfaces: Surface[] = []
  const resize = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2)
    w = header.clientWidth
    h = header.clientHeight
    cv.width = w * dpr
    cv.height = h * dpr
    measure()
  }
  // Qo'nish joylari: header'dagi ko'rinib turgan havola, tugma va ikonkalar — mazmunining (matn/ikonka) yuqori qirrasi
  const measure = () => {
    const box = header.getBoundingClientRect()
    const range = document.createRange()
    surfaces = []
    for (const el of header.querySelectorAll<HTMLElement>('a, button')) {
      if (el.closest('[data-snow-skip]')) continue
      const r0 = el.getBoundingClientRect()
      if (!r0.width || r0.bottom <= box.top || r0.top >= box.bottom) continue
      if (getComputedStyle(el).visibility === 'hidden') continue
      range.selectNodeContents(el)
      const r = range.getBoundingClientRect()
      const rr = r.width ? r : r0
      if (rr.width < 6) continue
      surfaces.push({ left: rr.left - box.left + 1, right: rr.right - box.left - 1, top: rr.top - box.top + 1 })
    }
  }

  const count = () => Math.round(Math.min(70, Math.max(18, w / 22)))
  const make = (top = false): Flake => ({
    x: Math.random() * w, y: top ? -6 : Math.random() * h, r: 1.2 + Math.random() * 2.4,
    vy: 0.25 + Math.random() * 0.45, phase: Math.random() * 6.28, sway: 0.2 + Math.random() * 0.5, rest: 0, skip: -1, alpha: 0.65 + Math.random() * 0.35,
  })
  let flakes: Flake[] = []
  resize()
  flakes = Array.from({ length: count() }, () => make())

  ro = new ResizeObserver(resize)
  ro.observe(header)
  surfTimer = setInterval(measure, 1000) // menyu o'zgarishi (aylantirish, til) — qo'nish joylari yangilanadi

  const draw = (f: Flake) => {
    ctx.globalAlpha = f.alpha
    if (f.r > 2.6) {
      // katta parcha — olti nurli qor parchasi
      ctx.strokeStyle = '#5aa9e6'
      ctx.lineWidth = 0.9
      ctx.beginPath()
      for (let i = 0; i < 3; i++) {
        const a = f.phase * 0.3 + (i * Math.PI) / 3
        const dx = Math.cos(a) * f.r * 1.5
        const dy = Math.sin(a) * f.r * 1.5
        ctx.moveTo(f.x - dx, f.y - dy)
        ctx.lineTo(f.x + dx, f.y + dy)
      }
      ctx.stroke()
    }
    else {
      ctx.fillStyle = '#8cc8f2'
      ctx.beginPath()
      ctx.arc(f.x, f.y, f.r, 0, 6.283)
      ctx.fill()
    }
  }

  let last = performance.now()
  const tick = (now: number) => {
    raf = requestAnimationFrame(tick)
    if (document.hidden) { last = now; return }
    const dt = Math.min(3, (now - last) / 16.7)
    last = now
    // Masshtab HAR KADRDA o'rnatiladi va canvas to'liq tozalanadi: brauzer canvas'ni tiklasa (kompyuter uyqudan turganda, GPU qayta
    // yuklanganda) masshtab yo'qoladi — 125% ekranda faqat 80% maydon tozalanib, chetlarida ko'k iz to'planib qolardi
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    ctx.clearRect(0, 0, cv.width, cv.height)
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    while (flakes.length < count()) flakes.push(make(true))
    if (flakes.length > count()) flakes.length = count()
    for (const f of flakes) {
      if (f.rest > 0) {
        f.rest -= dt * 16.7
        if (f.rest <= 0) f.vy = 0.3 + Math.random() * 0.3 // sirg'alib tushadi
      }
      else {
        const prev = f.y
        f.phase += 0.02 * dt
        f.x += Math.sin(f.phase) * f.sway * dt
        f.y += f.vy * dt
        // qo'nish: shu kadrda biror yozuv/ikonka yuqori qirrasini kesib o'tdi
        for (let i = 0; i < surfaces.length; i++) {
          const s = surfaces[i]!
          if (i !== f.skip && prev + f.r <= s.top && f.y + f.r >= s.top && f.x >= s.left && f.x <= s.right) {
            f.y = s.top - f.r
            f.rest = 2500 + Math.random() * 5000
            f.skip = i
            break
          }
        }
        if (f.y - f.r > h || f.x < -10 || f.x > w + 10) Object.assign(f, make(true))
      }
      draw(f)
    }
    ctx.globalAlpha = 1
  }
  raf = requestAnimationFrame(tick)
}

onBeforeUnmount(() => {
  cancelAnimationFrame(raf)
  clearInterval(surfTimer)
  ro?.disconnect()
  stopMotion?.()
})
</script>

<template>
  <canvas v-if="on" ref="canvas" aria-hidden="true" class="pointer-events-none absolute inset-0 z-[60] size-full" />
</template>
