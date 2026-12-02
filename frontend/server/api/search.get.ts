import type { SearchKind, SearchResults } from '#shared/types/api'
import type { PostIndexItem } from '../utils/mock-search'

const KINDS: SearchKind[] = ['pages', 'news', 'documents', 'people']

// Sayt bo'yicha qidiruv. Natijalar keshlanmaydi (so'rovlar har xil).
export default defineEventHandler(async (event): Promise<SearchResults> => {
  const raw = getQuery(event)
  const lang = normalizeLocale(raw.lang)
  const q = typeof raw.q === 'string' ? raw.q.trim().slice(0, 100) : ''
  const type = KINDS.includes(raw.type as SearchKind) ? (raw.type as SearchKind) : undefined
  const page = Math.min(500, Math.max(1, Number.parseInt(String(raw.page), 10) || 1))
  const perPage = 10

  if (!q) return { q, counts: { pages: 0, news: 0, documents: 0, people: 0 }, quick: null, items: [], total: 0, page, perPage }

  const { apiBase, cmsBase } = useRuntimeConfig(event)
  if (!apiBase) {
    // Postlar CMS'dan (berilgan bo'lsa), sahifa va hujjatlar hozircha mock'dan
    const posts = cmsBase ? await cmsFetch<PostIndexItem[]>(event, '/index', { lang }) : undefined
    return getMockSearch(lang, { q, type, page, perPage }, posts)
  }

  try {
    return await backendFetch<SearchResults>(event, '/search', { lang, q, type, page, perPage })
  }
  catch (error) {
    // Tashrifchi daqiqada juda ko'p qidirdi (backend THROTTLE_SEARCH) — kutilgan holat, xato emas: toza 429 qaytaramiz.
    // Aks holda Nitro uni «[request error] [unhandled]» deb to'liq xato izi bilan logga yozardi (yuklama sinovi 2026-12-02:
    // 943 ta 429 → ~2800 qator log, haqiqiy xatolar ko'rinmay qolardi).
    const e = error as { status?: number, statusCode?: number, response?: { status?: number, headers?: Headers } }
    if ((e?.status ?? e?.statusCode ?? e?.response?.status) === 429) {
      const retry = e.response?.headers?.get('retry-after')
      if (retry) setResponseHeader(event, 'retry-after', retry)
      throw createError({ statusCode: 429, statusMessage: 'Too many searches' })
    }
    throw error
  }
})
