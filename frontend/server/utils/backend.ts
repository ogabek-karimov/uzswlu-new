import type { H3Event } from 'h3'
import { createLastGood, isBackendDown, type Entry } from './last-good'
import { rewriteMediaUrls } from './media-cache'

/**
 * Backend API'ga server tomondan so'rov. Token faqat shu yerda ishlatiladi
 * va brauzerga hech qachon chiqmaydi.
 *
 * Ommaviy (GET) so'rovlar «oxirgi yaxshi javob» qatlamidan o'tadi: backend o'chib qolsa, sayt
 * oxirgi muvaffaqiyatli javobni `staleIfErrorSeconds` (standart 3 soat) davomida ko'rsatadi.
 */

type LastGood = ReturnType<typeof createLastGood>
let lastGood: LastGood | undefined

function store(event: H3Event): LastGood {
  if (!lastGood) {
    const config = useRuntimeConfig(event)
    lastGood = createLastGood({
      maxStaleMs: Math.max(0, Number(config.staleIfErrorSeconds) || 0) * 1000,
      cooldownMs: Math.max(1, Number(config.backendCooldownSeconds) || 15) * 1000,
      maxEntries: 600,
      // Ko'p jarayonli rejimda (Redis bor) eski nusxa jarayonlar uchun umumiy — server/plugins/cache-redis.ts (`lastgood`)
      shared: config.redisUrl
        ? {
            get: key => useStorage('lastgood').getItem<Entry>(key),
            set: (key, entry) => useStorage('lastgood').setItem(key, entry),
          }
        : undefined,
    })
  }
  return lastGood
}

/** Javobdagi backend rasm havolalarini saytning o'z `/media/...` manziliga buramiz (media keshi shu yerdan o'tadi) */
function mediaOrigins(event: H3Event): string[] {
  const { mediaPublicOrigin, mediaUpstream, apiBase, cmsBase } = useRuntimeConfig(event)
  const origins = new Set<string>()
  for (const raw of [mediaPublicOrigin, mediaUpstream, apiBase, cmsBase]) {
    try { if (raw) origins.add(new URL(String(raw)).origin) }
    catch { /* noto'g'ri manzil — o'tkazib yuboramiz */ }
  }
  return [...origins]
}

function stableQuery(query?: Record<string, unknown>): string {
  if (!query) return ''
  return Object.keys(query).sort()
    .filter(k => query[k] !== undefined && query[k] !== null && query[k] !== '')
    .map(k => `${k}=${String(query[k])}`)
    .join('&')
}

/** Cheksiz xilma-xil kalitlar (qidiruv) saqlanmaydi — xotira to'lib ketmasligi uchun */
function worthKeeping(path: string, query?: Record<string, unknown>): boolean {
  return !path.startsWith('/search') && !(query && query.q)
}

async function withLastGood<T>(
  event: H3Event,
  scope: string,
  path: string,
  query: Record<string, unknown> | undefined,
  fetcher: () => Promise<T>,
): Promise<T> {
  let result: Awaited<ReturnType<LastGood['run']>>
  try {
    result = await store(event).run(
      `${scope}:${path}?${stableQuery(query)}`,
      fetcher,
      worthKeeping(path, query),
      error => console.error(`[backend] javob bermayapti, saqlangan nusxa ishlatiladi: ${(error as Error).message}`),
    )
  }
  catch (error) {
    // Backend o'chiq va saqlangan nusxa yo'q — sahifa buni aniq 503 sifatida bilsin
    // («Sayt vaqtinça yangilanmoqda» xabari: components/MaintenanceNotice.vue, plugins/maintenance.server.ts)
    if (isBackendDown(error)) throw createError({ statusCode: 503, statusMessage: 'Backend unavailable' })
    throw error
  }
  const { value, staleAgeMs } = result as { value: T, staleAgeMs?: number }
  if (staleAgeMs !== undefined) {
    // Kuzatish uchun: javob eski nusxadan berilgan (soniyada yoshi)
    setResponseHeader(event, 'x-stale-age', Math.round(staleAgeMs / 1000))
  }
  return value
}

export function backendFetch<T>(event: H3Event, path: string, query?: Record<string, unknown>): Promise<T> {
  const { apiBase, apiToken } = useRuntimeConfig(event)

  return withLastGood<T>(event, `api:${apiBase}`, path, query, async () => rewriteMediaUrls(await $fetch<T>(path, {
    baseURL: apiBase,
    query,
    timeout: 8000,
    headers: backendHeaders(event, apiToken),
  }), mediaOrigins(event)))
}

/**
 * Token + tashrifchining IP'si. Backend so'rov chegaralarini (masalan qidiruv — `THROTTLE_SEARCH`, 20/min) IP bo'yicha
 * sanaydi; IP uzatilmasa barcha tashrifchilar sayt serveri IP'sidan bitta odam bo'lib ko'rinardi va chegara butun saytga
 * qo'llanardi (daqiqada 41-qidiruvdan keyin hamma uchun xato). nginx `X-Forwarded-For` ni o'zi qo'yadi (soxtalashtirib bo'lmaydi),
 * backend uni `NUM_PROXIES` bo'yicha o'qiydi. Backendga boradigan HAR BIR so'rov shu sarlavhalar bilan yuborilsin
 * (`cmsFetch`, murojaat/ariza): avval ular IP'siz ketardi — murojaat chegarasi (20/soat) butun saytga bitta edi.
 * Eslatma: `defineCachedEventHandler` ichida asl sarlavhalar yo'q (IP uzatilmaydi) — shuning uchun backend token bilan
 * kelgan sayt serveriga `open`/`public` chegarasini qo'llamaydi (apps/core/throttles.py).
 */
export function backendHeaders(event: H3Event, apiToken?: string): Record<string, string> | undefined {
  const headers: Record<string, string> = {}
  if (apiToken) headers.Authorization = `Bearer ${apiToken}`
  const ip = getRequestIP(event, { xForwardedFor: true })
  if (ip) headers['X-Forwarded-For'] = ip
  return Object.keys(headers).length ? headers : undefined
}

/** O'zimizning CMS (Payload) ochiq API'si: yangiliklar, e'lonlar, tadbirlar */
export function cmsFetch<T>(event: H3Event, path: string, query?: Record<string, unknown>): Promise<T> {
  const { cmsBase, apiToken } = useRuntimeConfig(event)
  return withLastGood<T>(event, `cms:${cmsBase}`, path, query, async () => rewriteMediaUrls(await $fetch<T>(path, { baseURL: cmsBase, query, timeout: 8000, headers: backendHeaders(event, apiToken) }), mediaOrigins(event)))
}

/**
 * Kirgan xodim nomidan so'rov (kabinet): brauzerdan kelgan sessiya cookie'si yoki
 * Authorization sarlavhasi backend'ga uzatiladi. Kirmagan bo'lsa backend 401 qaytaradi.
 * Shaxsiy ma'lumot — hech qachon eski nusxadan berilmaydi.
 */
export function backendUserFetch<T>(event: H3Event, path: string, options: { method?: 'GET' | 'PATCH' | 'POST' | 'DELETE'; query?: Record<string, unknown>; body?: BodyInit | Record<string, unknown> } = {}) {
  const { apiBase } = useRuntimeConfig(event)
  const headers: Record<string, string> = {}
  const cookie = getHeader(event, 'cookie')
  const authorization = getHeader(event, 'authorization')
  if (cookie) headers.cookie = cookie
  if (authorization) headers.authorization = authorization

  return $fetch<T>(path, {
    baseURL: apiBase,
    method: options.method ?? 'GET',
    query: options.query,
    body: options.body,
    timeout: 20000,
    headers,
  })
}
