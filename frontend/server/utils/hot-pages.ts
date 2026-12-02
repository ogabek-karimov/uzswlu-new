/**
 * «Issiq» sahifalar: so'nggi daqiqalarda ochilgan (demak nginx keshida turgan) sahifalar ro'yxati.
 *
 * Admin kontentni saqlaganda backend /api/_purge ni chaqiradi va shu ro'yxatni oladi, so'ng har bir sahifani nginx'da
 * darhol yangilaydi (backend/apps/api/edge.py). Avval faqat bosh sahifalar (/, /ru, /en, /zh) yangilanardi, qolganlari
 * (yangilik, tadbir, hujjatlar, aloqa...) nginx keshi muddati tugaguncha ~30 s eski ko'rinardi
 * (o'lchangan 2026-12-02: bosh sahifa 2–3 s, boshqalari 31–32 s).
 *
 * nginx keshidagi yozuv 10 daqiqa so'ralmasa o'chadi (`inactive=10m`), shuning uchun 11 daqiqalik ro'yxat yetarli.
 * Redis bo'lsa (`hot` xotirasi, server/plugins/cache-redis.ts) — barcha Node jarayonlari uchun umumiy.
 */
export const HOT_TTL_MS = 11 * 60_000
const WRITE_EVERY_MS = 60_000      // bir sahifa uchun Redis'ga daqiqada ko'pi bilan bir yozuv
export const MAX_PAGES = 400       // bitta yangilashda eng ko'pi (nginx/Node yuklanmasin)
export const MAX_QUERY_PAGES = 50  // query-string'li sahifalar (?page=2) — tasodifiy so'rovlar ro'yxatni to'ldirmasin
const MAX_PATH = 300

export function shouldTrack(path: string, status: number, cacheControl: string): boolean {
  if (status !== 200) return false
  if (!path.startsWith('/') || path.startsWith('//') || path.length > MAX_PATH) return false
  if (path.startsWith('/api/') || path.startsWith('/_')) return false
  if (/[\s\\]/.test(path)) return false
  return !/private|no-store|no-cache/i.test(cacheControl)   // kabinet, qidiruv — nginx keshlamaydi
}

interface Entry { p: string, t: number }

/** Eng yangilari oldin; avval oddiy sahifalar, keyin cheklangan sonda query-string'lilar. */
export function pickRecent(entries: Entry[], now: number): string[] {
  const fresh = entries.filter(e => e && typeof e.p === 'string' && now - e.t < HOT_TTL_MS).sort((a, b) => b.t - a.t)
  const plain = fresh.filter(e => !e.p.includes('?')).map(e => e.p)
  const query = fresh.filter(e => e.p.includes('?')).map(e => e.p).slice(0, MAX_QUERY_PAGES)
  return [...new Set([...plain, ...query])].slice(0, MAX_PAGES)
}

const lastWrite = new Map<string, number>()
const keyOf = (path: string) => Buffer.from(path).toString('base64url')   // unstorage `/` va `:` ni almashtiradi — kodlab saqlaymiz

export async function rememberPage(path: string): Promise<void> {
  const now = Date.now()
  const last = lastWrite.get(path)
  if (last && now - last < WRITE_EVERY_MS) return
  if (lastWrite.size > 5000) lastWrite.clear()
  lastWrite.set(path, now)
  await useStorage('hot').setItem(keyOf(path), { p: path, t: now }).catch(() => {})
}

export async function recentPages(): Promise<string[]> {
  const storage = useStorage('hot')
  const now = Date.now()
  try {
    const keys = await storage.getKeys()
    const entries = await Promise.all(keys.map(k => storage.getItem<Entry>(k).catch(() => null)))
    // Xotirada (Redis'siz) muddat o'zi tugamaydi — eskilarini tozalaymiz
    await Promise.all(keys.filter((_, i) => !entries[i] || now - entries[i]!.t >= HOT_TTL_MS).map(k => storage.removeItem(k).catch(() => {})))
    return pickRecent(entries.filter(Boolean) as Entry[], now)
  }
  catch {
    return []
  }
}
