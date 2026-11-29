import { setResponseHeader, setResponseStatus } from 'h3'

// Backend o'chiq va sahifaning ayrim ma'lumotlari yo'q (503) — sahifa ham 503 bilan qaytadi:
// nginx shu sahifaning keshdagi to'liq nusxasi bo'lsa o'shani beradi (proxy_cache_use_stale http_503),
// chala sahifa keshlanmaydi, qidiruv tizimlari esa «vaqtinça» deb tushunadi (Retry-After).
export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.hook('app:rendered', () => {
    const event = nuxtApp.ssrContext?.event
    if (!event || !hasBackendDown(nuxtApp)) return
    setResponseStatus(event, 503)
    setResponseHeader(event, 'cache-control', 'no-store')
    setResponseHeader(event, 'retry-after', '60')
  })
})
