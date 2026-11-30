// Tashqi sayt havolasini bosish (yoki yangi oynada ochish / nusxa olish) oldidan uni sayt tiliga moslaydi (utils/externalLang.ts).
// Havolalar turli joydan keladi (sahifa matni, tezkor xizmatlar, menyu, hujjatlar) — hammasi uchun bitta joyda.
import { localizeExternalUrl } from '~/utils/externalLang'

export default defineNuxtPlugin((nuxtApp) => {
  const i18n = nuxtApp.$i18n as { locale: { value: string } }
  const fix = (e: Event) => {
    const a = (e.target as Element | null)?.closest?.('a[href^="http"]') as HTMLAnchorElement | null
    if (!a || a.host === location.host) return
    const next = localizeExternalUrl(a.href, i18n.locale.value)
    if (next !== a.href) a.href = next
  }
  // pointerdown — sichqoncha (chap/o'rta/o'ng tugma) va sensor; focusin — klaviatura (Tab → Enter)
  document.addEventListener('pointerdown', fix, true)
  document.addEventListener('focusin', fix, true)
})
