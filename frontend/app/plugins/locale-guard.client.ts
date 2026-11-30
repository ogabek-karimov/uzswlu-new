// Himoya: manzildagi til (/ru, /en, /zh yoki prefikssiz — uz) bilan sahifa tili mos kelmasa (masalan, eski versiyadagi SPA
// almashtirish, brauzerning «orqaga» keshi yoki oraliq proksi keshi eski tildagi sahifani bergan bo'lsa) — sahifa bir marta
// qayta yuklanadi. Oldin bunday holatda sayt yangilanmaguncha avvalgi tilda (masalan, xitoychada) qolib ketardi.
export default defineNuxtPlugin((nuxtApp) => {
  const codes = ['ru', 'en', 'zh']
  const fromPath = () => {
    const first = location.pathname.split('/')[1] ?? ''
    return codes.includes(first) ? first : 'uz'
  }
  const check = () => {
    const i18n = nuxtApp.$i18n as { locale: { value: string } }
    const key = 'locale-guard'
    if (i18n.locale.value === fromPath()) {
      try { sessionStorage.removeItem(key) } catch {}
      return
    }
    try {
      if (sessionStorage.getItem(key) === location.href) return   // takroriy yuklash halqasi bo'lmasin
      sessionStorage.setItem(key, location.href)
    }
    catch { return }
    location.reload()
  }
  nuxtApp.hook('app:mounted', check)
  // «Orqaga/oldinga» brauzer keshidan tiklangan sahifa
  window.addEventListener('pageshow', (e) => { if (e.persisted) check() })
})
