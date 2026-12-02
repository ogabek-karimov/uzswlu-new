import redisDriver from 'unstorage/drivers/redis'

/**
 * Barcha Node jarayonlari (node-cluster) uchun umumiy Redis xotirasi:
 *  - `cache`    — sayt ichki keshi (defineCachedEventHandler javoblari): bitta jarayon to'ldirgani boshqasida ham ishlatiladi,
 *                 admin saqlaganda /api/_purge hammasini birdan tozalaydi;
 *  - `lastgood` — «oxirgi yaxshi javob» zaxirasi (server/utils/last-good.ts): backend o'chsa, shu sahifani boshqa jarayon
 *                 ochgan bo'lsa ham eski nusxa topiladi. /api/_purge unga tegmaydi;
 *  - `hot`      — so'nggi 11 daqiqada ochilgan sahifalar: admin saqlaganda backend ularni nginx'da yangilaydi.
 *
 * Redis o'chib qolsa sayt to'xtamaydi: ilk ulanishdan keyin buyruqlar navbatda kutmaydi (darhol xato), kesh chetlab
 * o'tiladi. Ishga tushishda esa ilk ulanish kutiladi (2 s gacha) — birinchi so'rovlar «ulanmagan» xatosiga tushmaydi.
 * NUXT_REDIS_URL bo'sh bo'lsa — har jarayonning o'z xotirasi (lokal dev).
 */
interface RedisClient {
  status: string
  options: { enableOfflineQueue: boolean }
  on: (event: 'ready' | 'error', cb: (error?: Error) => void) => void
}

type Driver = ReturnType<typeof redisDriver>

/**
 * Redis ulanmagan paytda kesh «bo'sh» deb hisoblanadi: o'qish — topilmadi, yozish — o'tkazib yuboriladi. Aks holda Nitro
 * har so'rovda «Cache read/write error» deb jurnalga yozardi (Redis o'chiq paytda daqiqasiga yuzlab qator).
 */
function quietWhenDown(driver: Driver, up: () => boolean): Driver {
  const quiet = <A extends unknown[], R>(fn: ((...a: A) => Promise<R>) | undefined, empty: R) =>
    fn && ((...a: A) => (up() ? fn(...a).catch(() => empty) : Promise.resolve(empty)))
  return {
    ...driver,
    hasItem: quiet(driver.hasItem.bind(driver), false),
    getItem: quiet(driver.getItem.bind(driver), null),
    setItem: quiet(driver.setItem?.bind(driver), undefined),
    removeItem: quiet(driver.removeItem?.bind(driver), undefined),
    getKeys: quiet(driver.getKeys.bind(driver), [] as string[]),
    clear: quiet(driver.clear?.bind(driver), undefined),
  } as Driver
}

function mountRedis(name: string, url: string, base: string, ttl: number) {
  const driver = redisDriver({
    url,
    base,
    ttl,                       // muddatsiz kalit qolmasin (redis: volatile-lru faqat muddatlilarni chiqaradi)
    enableOfflineQueue: true,  // faqat ilk ulanish paytida; keyin pastda o'chiriladi
    maxRetriesPerRequest: 1,
    connectTimeout: 2000,
    commandTimeout: 1000,
  })
  // Mijoz darhol yaratiladi va ulanadi. Ilk ulanish (yoki ilk xato) bo'lgach navbat o'chiriladi: Redis keyin o'chsa
  // buyruqlar kutmay darhol xato beradi. Jurnal to'lib ketmasin — daqiqada bir marta yoziladi.
  const client = driver.getInstance?.() as RedisClient | undefined
  if (!client) {
    useStorage().mount(name, driver)
    return
  }
  let lastLog = 0
  let connected = false
  const noQueue = () => { client.options.enableOfflineQueue = false }
  client.on('ready', () => { connected = true; noQueue() })
  client.on('error', (error) => {
    noQueue()
    if (Date.now() - lastLog < 60_000) return
    lastLog = Date.now()
    console.error(`[${name}] Redis bilan aloqa yo'q, vaqtinça chetlab o'tiladi: ${error?.message}`)
  })
  // Ilk ulanishgacha (navbat yoqiq) buyruqlar ulanishni kutadi; ulangandan keyin Redis yo'q bo'lsa — darhol «bo'sh»
  useStorage().mount(name, quietWhenDown(driver, () => !connected || client.status === 'ready'))
}

export default defineNitroPlugin(async () => {
  const { redisUrl, staleIfErrorSeconds } = useRuntimeConfig()
  if (!redisUrl) return
  await useStorage().unmount('cache', false)
  mountRedis('cache', redisUrl, 'site', 3600)
  mountRedis('lastgood', redisUrl, 'lastgood', Math.max(60, Number(staleIfErrorSeconds) || 0))
  mountRedis('hot', redisUrl, 'hot', 11 * 60)   // «issiq» sahifalar ro'yxati (server/utils/hot-pages.ts)
})
