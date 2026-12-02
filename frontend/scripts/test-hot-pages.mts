// «Issiq» sahifalar ro'yxati (server/utils/hot-pages.ts): admin saqlaganda backend shu sahifalarni nginx'da yangilaydi.
import assert from 'node:assert/strict'
import { HOT_TTL_MS, MAX_PAGES, MAX_QUERY_PAGES, pickRecent, shouldTrack } from '../server/utils/hot-pages.ts'

const pub = 'public, s-maxage=30, stale-while-revalidate=30'

// 1. Faqat nginx keshlaydigan oddiy sahifalar
assert.equal(shouldTrack('/', 200, pub), true)
assert.equal(shouldTrack('/news/abc', 200, pub), true)
assert.equal(shouldTrack('/yangiliklar?page=2', 200, pub), true)
assert.equal(shouldTrack('/news/yoq', 404, pub), false, '404 — keshlanmaydi, ro\'yxatga kirmaydi')
assert.equal(shouldTrack('/search', 200, 'private, no-store'), false, 'qidiruv/kabinet — nginx keshlamaydi')
assert.equal(shouldTrack('/api/home', 200, pub), false)
assert.equal(shouldTrack('/_nuxt/a.js', 200, pub), false)
assert.equal(shouldTrack('//evil.com', 200, pub), false)
assert.equal(shouldTrack('/a b', 200, pub), false)
assert.equal(shouldTrack('/' + 'x'.repeat(400), 200, pub), false)
console.log('✓ qaysi sahifalar eslab qolinadi')

// 2. Muddati o'tganlar tashlanadi, yangilari oldin, takrorlar yo'q
const now = 1_000_000_000
const r = pickRecent([
  { p: '/eski', t: now - HOT_TTL_MS - 1 },
  { p: '/a', t: now - 5000 },
  { p: '/b', t: now - 1000 },
  { p: '/a', t: now - 2000 },
], now)
assert.deepEqual(r, ['/b', '/a'])
console.log('✓ muddati o\'tganlar tashlanadi, yangilari oldin')

// 3. Tasodifiy ?query sahifalar ro'yxatni to'ldirib, haqiqiy sahifalarni siqib chiqarmaydi
const spam = Array.from({ length: 1000 }, (_, i) => ({ p: `/?x=${i}`, t: now - 10 }))
const real = Array.from({ length: 30 }, (_, i) => ({ p: `/news/${i}`, t: now - 60_000 }))
const picked = pickRecent([...spam, ...real], now)
assert.equal(picked.filter(p => p.startsWith('/news/')).length, 30)
assert.equal(picked.filter(p => p.includes('?')).length, MAX_QUERY_PAGES)
assert.ok(picked.length <= MAX_PAGES)
const huge = pickRecent(Array.from({ length: 2000 }, (_, i) => ({ p: `/p${i}`, t: now - i })), now)
assert.equal(huge.length, MAX_PAGES)
console.log('✓ ro\'yxat cheklangan (query-spam haqiqiy sahifalarni siqib chiqarmaydi)')

console.log('HOT PAGES O‘TDI')
