// Backend o‘chganda eski javob berish qatlamini sinash: npm run test:last-good (Node 22.6+)
import { createLastGood, isBackendDown, isBackendFailure } from '../server/utils/last-good.ts'
import assert from 'node:assert/strict'
let t = 0
const mk = (o = {}) => createLastGood({ maxStaleMs: 3 * 3600e3, cooldownMs: 15e3, maxEntries: 3, now: () => t, ...o })
const err = (status?: number) => Object.assign(new Error('x'), status === undefined ? {} : { status })
let calls = 0
const ok = (v: string) => async () => { calls++; return v }
const bad = (s?: number) => async () => { calls++; throw err(s) }

// 1. oddiy: muvaffaqiyat saqlanadi, backend yiqilsa eskisi qaytadi
let lg = mk()
assert.deepEqual(await lg.run('a', ok('v1')), { value: 'v1' })
t += 60e3
let r = await lg.run('a', bad(503))
assert.equal(r.value, 'v1'); assert.equal(r.staleAgeMs, 60e3)

// 2. cooldown: backendga bormaydi
calls = 0; t += 5e3
r = await lg.run('a', bad(503)); assert.equal(calls, 0); assert.equal(r.value, 'v1')
// cooldown tugagach — bitta tekshiruv, yana yiqilsa eskisi
t += 20e3; r = await lg.run('a', bad()); assert.equal(calls, 1); assert.equal(r.value, 'v1')
await new Promise(res => setTimeout(res, 0))   // fon tekshiruvi tugasin

// 3. backend tiklandi — birinchi so'rov kutmaydi (eski nusxa darhol, tekshiruv fonda), keyingisi yangi javob
t += 20e3; r = await lg.run('a', ok('v2')); assert.equal(r.value, 'v1')
await new Promise(res => setTimeout(res, 0))
r = await lg.run('a', ok('v3')); assert.deepEqual(r, { value: 'v3' })
r = await lg.run('a', bad(500)); assert.equal(r.value, 'v3')

// 4. 3 soatdan keyin eski javob yaroqsiz — xato uzatiladi
t += 3 * 3600e3 + 1
await assert.rejects(lg.run('a', bad(502)), (e: any) => e.status === 502)

// 5. 3 soat ichida hali yaroqli
lg = mk(); await lg.run('b', ok('x')); t += 3 * 3600e3 - 1
assert.equal((await lg.run('b', bad(504))).value, 'x')

// 6. 4xx haqiqiy javob: eski nusxa berilmaydi, cooldown ham boshlanmaydi
lg = mk(); await lg.run('c', ok('x'))
await assert.rejects(lg.run('c', bad(404)), (e: any) => e.status === 404)
calls = 0; assert.deepEqual(await lg.run('c', ok('y')), { value: 'y' }); assert.equal(calls, 1)

// 7. keep=false: saqlanmaydi, eskisi ishlatilmaydi
lg = mk(); await lg.run('s', ok('x'), false); assert.equal(lg.size, 0)
await assert.rejects(lg.run('s', bad(503), false))

// 8. eski nusxa yo'q kalit — xato o'tadi
lg = mk(); await assert.rejects(lg.run('new', bad(503)))

// 9. LRU chegarasi
lg = mk({ maxEntries: 3 }); for (const k of ['1', '2', '3', '4']) await lg.run(k, ok(k))
assert.equal(lg.size, 3)
await assert.rejects(lg.run('1', bad(503)))      // eng eskisi chiqarilgan
assert.equal((await lg.run('4', bad(503))).value, '4')

// 10. onWarn cooldown ichida bir marta
lg = mk(); await lg.run('w', ok('x')); let warns = 0
await lg.run('w', bad(503), true, () => warns++); await lg.run('w', bad(503), true, () => warns++)
assert.equal(warns, 1)

// 11. xato turlari
assert.equal(isBackendFailure(err()), true)
assert.equal(isBackendFailure(err(0)), true)
assert.equal(isBackendFailure(err(500)), true)
assert.equal(isBackendFailure(err(429)), true)
assert.equal(isBackendFailure(err(404)), false)
assert.equal(isBackendFailure(err(401)), false)
assert.equal(isBackendFailure({ response: { status: 503 } }), true)
// 12. backend o'chiq (tarmoq xatosi) — eski nusxasi yo'q kalit cooldown ichida kutmay darhol 503
lg = mk(); t = 0
await assert.rejects(lg.run('x1', bad()))                   // birinchi xato — cooldown boshlanadi
calls = 0
await assert.rejects(lg.run('x2', bad()), (e: any) => e.statusCode === 503)
assert.equal(calls, 0)                                       // backendga bormadi
t += 16e3; calls = 0                                         // cooldown tugadi — tekshiruv so'rovi boradi
assert.deepEqual(await lg.run('x2', ok('ok')), { value: 'ok' }); assert.equal(calls, 1)
calls = 0; assert.deepEqual(await lg.run('x3', ok('y')), { value: 'y' }); assert.equal(calls, 1)  // tiklangach odatdagidek

// 13. bitta endpoint'ning 500 xatosi boshqa (keshda yo'q) so'rovlarni to'smaydi
lg = mk(); t = 0
await assert.rejects(lg.run('e1', bad(500)))
calls = 0; assert.deepEqual(await lg.run('e2', ok('z')), { value: 'z' }); assert.equal(calls, 1)
lg = mk(); await assert.rejects(lg.run('e1', bad(429)))
calls = 0; assert.deepEqual(await lg.run('e3', ok('z')), { value: 'z' }); assert.equal(calls, 1)
// 13b. 429 (bitta tashrifchining chegarasi) cooldown boshlamaydi: keshdagi boshqa kalit ham backenddan YANGI olinadi
lg = mk(); t = 0
await lg.run('e4', ok('eski')); t += 1e3
await assert.rejects(lg.run('qidiruv', bad(429)))
calls = 0; assert.deepEqual(await lg.run('e4', ok('yangi')), { value: 'yangi' }); assert.equal(calls, 1)

// 14. isBackendDown
assert.equal(isBackendDown(err()), true)
assert.equal(isBackendDown(err(503)), true)
assert.equal(isBackendDown(err(504)), true)
assert.equal(isBackendDown(err(500)), false)
assert.equal(isBackendDown(err(429)), false)
// 15. umumiy zaxira (Redis, boshqa jarayonlar): muvaffaqiyat unga yoziladi; o'z xotirasida yo'q bo'lsa — o'sha yerdan
const shared = new Map<string, any>()
const sharedStore = { get: async (k: string) => shared.get(k), set: async (k: string, e: any) => { shared.set(k, e) } }
t = 0
const w1 = mk({ shared: sharedStore }); const w2 = mk({ shared: sharedStore })   // ikki jarayon
assert.deepEqual(await w1.run('p', ok('v1')), { value: 'v1' })
await new Promise(r => setTimeout(r, 0))
assert.equal(shared.get('p').value, 'v1')
t += 60e3
r = await w2.run('p', bad())                                  // w2 da yo'q, backend o'chiq — umumiydan
assert.equal(r.value, 'v1'); assert.equal(r.staleAgeMs, 60e3)
calls = 0; r = await w2.run('p', bad()); assert.equal(calls, 0); assert.equal(r.value, 'v1')  // endi o'z xotirasida
// cooldown ichida, o'z xotirasida yo'q kalit — umumiydan, backendga bormay
const w3 = mk({ shared: sharedStore }); await assert.rejects(w3.run('zz', bad()))
calls = 0; r = await w3.run('p', bad()); assert.equal(calls, 0); assert.equal(r.value, 'v1')
// umumiyda ham yo'q — 503
await assert.rejects(w3.run('none', bad()), (e: any) => e.statusCode === 503)
// umumiydagi nusxa ham 3 soatdan eski — yaroqsiz
t += 3 * 3600e3
const w4 = mk({ shared: sharedStore }); await assert.rejects(w4.run('p', bad()))
// keep=false — umumiyga yozilmaydi va undan o'qilmaydi
shared.clear(); const w5 = mk({ shared: sharedStore }); await w5.run('s', ok('x'), false)
await new Promise(r => setTimeout(r, 0)); assert.equal(shared.size, 0)
// Redis xatosi — «topilmadi», asl xato uzatiladi; yozish xatosi javobni buzmaydi
const broken = { get: async () => { throw new Error('redis') }, set: async () => { throw new Error('redis') } }
const w6 = mk({ shared: broken })
assert.deepEqual(await w6.run('b', ok('y')), { value: 'y' })
await assert.rejects(w6.run('c', bad(503)), (e: any) => e.status === 503)
// 16. cooldown tugagach backend hali o'chiq: so'rov KUTMAYDI (fetcher tugamasa ham), fonda faqat bitta tekshiruv
lg = mk(); t = 0
await lg.run('h', ok('old')); t += 1e3
await lg.run('h', bad())                                   // backend o'chdi — cooldown
t += 20e3; calls = 0
let hang = 0; const never = () => { hang++; return new Promise<string>(() => {}) }
const started = Date.now()
r = await lg.run('h', never); assert.equal(r.value, 'old')  // kutmay eski nusxa
r = await lg.run('h', never); assert.equal(r.value, 'old')
assert.equal(hang, 1)                                       // bitta fon tekshiruvi
assert.ok(Date.now() - started < 200)
console.log('HAMMASI O‘TDI')
