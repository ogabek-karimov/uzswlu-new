import { timingSafeEqual } from 'node:crypto'

/**
 * Sayt (Nuxt) ichki keshini tozalash. Backend admin kontentni saqlaganda chaqiradi (backend/apps/api/edge.py),
 * shunda bosh sahifa va ro'yxatlar kutmay yangilanadi (tozalash o'tmay qolsa ham — keshlar 1 daqiqada o'zi eskiradi).
 * Himoya: `Authorization: Bearer <NUXT_API_TOKEN>` (backenddagi API_TOKEN bilan bir xil). Token bo'sh bo'lsa endpoint o'chiq (404).
 */
function sameToken(given: string, expected: string): boolean {
  const a = Buffer.from(given)
  const b = Buffer.from(expected)
  return a.length === b.length && timingSafeEqual(a, b)
}

export default defineEventHandler(async (event) => {
  const { apiToken } = useRuntimeConfig(event)
  const tokens = String(apiToken || '').split(',').map(t => t.trim()).filter(Boolean)
  if (!tokens.length) throw createError({ statusCode: 404, statusMessage: 'Not Found' })

  const given = (getHeader(event, 'authorization') || '').replace(/^Bearer\s+/i, '')
  if (!tokens.some(t => sameToken(given, t))) throw createError({ statusCode: 401, statusMessage: 'Unauthorized' })

  await useStorage('cache').clear()
  // Backend shu sahifalarni nginx'da ham yangilaydi (faqat bosh sahifani emas) — server/utils/hot-pages.ts
  return { ok: true, paths: await recentPages() }
})
