/**
 * Tashqi saytga havola sayt tilida ochilsin: til prefiksini (yoki parametrini) qo'llaydigan ma'lum saytlar uchun
 * havola bosilish paytida joriy tilga moslanadi (plugins/external-lang.client.ts).
 *
 * Qoidalar (2026-11-30 da tekshirilgan):
 *  - lex.uz         — prefikssiz /docs/… kirillcha ochiladi; /uz/ — lotin, /ru/, /en/
 *  - hemis.uzswlu.uz, student.uzswlu.uz (HEMIS) — /uz/ (lotin, tanlov eslab qolinadi), /ru/, /en/; /oz/ — kirill
 *  - studyin-uzbekistan.uz — /uz/, /ru/, /en/
 * Xitoycha versiyasi yo'q saytlarga — inglizchasi.
 *
 * philmatt.uzswlu.uz kabi tilni faqat brauzer sozlamasidan (Accept-Language) yoki POST orqali tanlaydigan saytlarni
 * havola bilan majburlab bo'lmaydi — ular o'z tomonida standart tilni o'zbekcha qilishi kerak.
 */
type Lang = 'uz' | 'ru' | 'en' | 'zh'

const PREFIX_SITES: Record<string, { langs: string[], fallback: string, strip?: string[] }> = {
  'lex.uz': { langs: ['uz', 'ru', 'en'], fallback: 'en', strip: ['oz'] },
  'www.lex.uz': { langs: ['uz', 'ru', 'en'], fallback: 'en', strip: ['oz'] },
  'hemis.uzswlu.uz': { langs: ['uz', 'ru', 'en'], fallback: 'en', strip: ['oz'] },
  'student.uzswlu.uz': { langs: ['uz', 'ru', 'en'], fallback: 'en', strip: ['oz'] },
  'studyin-uzbekistan.uz': { langs: ['uz', 'ru', 'en'], fallback: 'en' },
}

export function localizeExternalUrl(href: string, lang: Lang | string): string {
  let url: URL
  try {
    url = new URL(href)
  }
  catch {
    return href
  }
  if (url.protocol !== 'https:' && url.protocol !== 'http:') return href
  const site = PREFIX_SITES[url.hostname.toLowerCase()]
  if (!site) return href
  const want = site.langs.includes(lang) ? lang : site.fallback
  const parts = url.pathname.split('/')            // ['', 'docs', '123']
  const first = (parts[1] ?? '').toLowerCase()
  // Muallif aniq tilni tanlagan bo'lsa (masalan, /ru/docs/… ni o'zbekcha sahifaga ataylab qo'ygan) — o'zgartirmaymiz;
  // faqat prefikssiz yoki «standart» (lotin/kirill) havolalar sayt tiliga moslanadi
  if (site.langs.includes(first) && first !== 'uz') return href
  if (first === 'uz' || (site.strip ?? []).includes(first)) parts.splice(1, 1)
  const rest = parts.join('/').replace(/^\/+/, '')
  url.pathname = `/${want}/${rest}`
  return url.toString()
}
