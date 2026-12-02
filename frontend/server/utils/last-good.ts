/**
 * «Oxirgi yaxshi javob» keshi (stale-if-error).
 *
 * Backend o'chib qolsa yoki javob bermasa, sayt oxirgi muvaffaqiyatli javobni (ko'pi bilan
 * `maxStaleMs` — odatda 3 soat) ko'rsatib turadi. Backend qaytganda yangi javoblar o'zi olinadi.
 *
 * Qoidalar:
 *  - Faqat «backend ishlamayapti» xatolari (tarmoq, timeout, 5xx, 429) eskisini qaytaradi.
 *    404/422 kabi 4xx — haqiqiy javob, shuning uchun o'z holicha yuqoriga uzatiladi.
 *  - Xato bo'lgach `cooldownMs` davomida backendga bormaydi: har so'rov 8 soniya kutib qotmaydi
 *    va o'lik backend ortiqcha yuk olmaydi. Keyin bitta so'rov «tekshiruv» sifatida boradi.
 *    429 (bitta tashrifchining so'rov chegarasi, masalan qidiruv) cooldown BOSHLAMAYDI: backend sog', aks holda
 *    bitta odamning ko'p qidiruvi butun saytni 15 soniya eski nusxaga o'tkazardi (sinov 2026-12-02).
 *  - Backendga umuman yetib bo'lmasa (tarmoq/DNS/timeout yoki 502/503/504) va so'ralgan ma'lumotning
 *    eski nusxasi yo'q bo'lsa — cooldown ichida kutmay darhol 503 xato qaytadi (oldin keshda yo'q har
 *    ma'lumot 8 s kutardi, sahifa 16–32 s qotib, baribir chala chiqardi). Bitta endpoint'ning 500/429 xatosi
 *    esa boshqa so'rovlarni to'smaydi — ular backendga odatdagidek boradi.
 *  - Xotira cheklangan (`maxEntries`, eng eskisi chiqariladi).
 *  - `shared` berilsa (Redis) — nusxa barcha Node jarayonlari uchun umumiy: o'z xotirasida yo'q bo'lsa o'sha yerdan olinadi.
 *
 * Bu fayl Nuxt/Nitro'ga bog'liq emas — alohida sinash mumkin.
 */

export interface LastGoodOptions {
  /** Eski javob qancha vaqtgacha yaroqli (ms) */
  maxStaleMs: number
  /** Xatodan keyin backendga necha ms bormaslik */
  cooldownMs: number
  /** Eng ko'p saqlanadigan javoblar soni */
  maxEntries: number
  /** Sinov uchun vaqt manbai */
  now?: () => number
  /**
   * Jarayonlar uchun umumiy zaxira (Redis). Har muvaffaqiyatli javob unga ham yoziladi (kutilmaydi); backend o'chganda
   * jarayonning o'z xotirasida nusxa bo'lmasa — shu yerdan olinadi (sahifani boshqa jarayon ochgan bo'lsa ham).
   */
  shared?: SharedStore
}

export interface Entry { value: unknown, at: number }

export interface SharedStore {
  get: (key: string) => Promise<Entry | null | undefined>
  set: (key: string, entry: Entry) => Promise<unknown>
}

export interface LastGoodResult<T> {
  value: T
  /** Eski javob bo'lsa — uning yoshi (ms) */
  staleAgeMs?: number
}

function statusOf(error: unknown): number | undefined {
  const e = error as { status?: number, statusCode?: number, response?: { status?: number } } | null
  return e?.status ?? e?.statusCode ?? e?.response?.status
}

/** Backend ishlamayotganini bildiruvchi xato: tarmoq/timeout (status yo'q), 5xx yoki 429 */
export function isBackendFailure(error: unknown): boolean {
  const e = error as { status?: number, statusCode?: number, response?: { status?: number } } | null
  const status = e?.status ?? e?.statusCode ?? e?.response?.status
  if (typeof status !== 'number' || status === 0) return true
  return status >= 500 || status === 429
}

/** Backendga umuman yetib bo'lmayapti: tarmoq/DNS/timeout (status yo'q) yoki shlyuz xatolari (502/503/504) */
export function isBackendDown(error: unknown): boolean {
  const e = error as { status?: number, statusCode?: number, response?: { status?: number } } | null
  const status = e?.status ?? e?.statusCode ?? e?.response?.status
  return typeof status !== 'number' || status === 0 || status === 502 || status === 503 || status === 504
}

export function createLastGood(options: LastGoodOptions) {
  const now = options.now ?? Date.now
  const store = new Map<string, Entry>()
  let downUntil = 0
  let unreachable = false // cooldown sababi — backend umuman javob bermayapti (bitta endpoint xatosi emas)
  let lastWarn = 0
  let probing = false     // backend qaytdimi — fonda tekshirilmoqda

  function usable(entry: Entry | undefined): entry is Entry {
    return !!entry && now() - entry.at <= options.maxStaleMs
  }

  function remember(key: string, value: unknown, at = now()) {
    store.delete(key) // tartibni yangilash (eng yangisi oxirida)
    store.set(key, { value, at })
    while (store.size > options.maxEntries) {
      const oldest = store.keys().next().value
      if (oldest === undefined) break
      store.delete(oldest)
    }
  }

  /**
   * @param key      so'rovning barqaror kaliti
   * @param fetcher  haqiqiy backend so'rovi
   * @param keep     false bo'lsa natija saqlanmaydi va eskisi ham ishlatilmaydi (qidiruv kabi cheksiz kalitlar uchun)
   * @param onWarn   backend yiqilganda (cooldown ichida bir marta) chaqiriladi
   */
  async function run<T>(
    key: string,
    fetcher: () => Promise<T>,
    keep = true,
    onWarn?: (error: unknown) => void,
  ): Promise<LastGoodResult<T>> {
    const entry = keep ? store.get(key) : undefined

    // Jarayon xotirasida yo'q — umumiy zaxiradan (Redis) qidiramiz; Redis xatosi — shunchaki «topilmadi»
    const fromShared = async (): Promise<Entry | undefined> => {
      if (!keep || !options.shared) return undefined
      try {
        const found = await options.shared.get(key)
        if (found && typeof found.at === 'number' && usable(found)) {
          remember(key, found.value, found.at)
          return found
        }
      }
      catch { /* Redis yo'q */ }
      return undefined
    }

    // Backend yaqinda yiqilgan va eski javob bor — tarmoqqa bormay, darhol eskisini beramiz
    if (now() < downUntil) {
      if (usable(entry)) return { value: entry.value as T, staleAgeMs: now() - entry.at }
      // Eski nusxa yo'q va backend o'chiq — 8 s kutmay: umumiy zaxirada bo'lsa o'sha, bo'lmasa darhol xato (sahifa qotmasin)
      if (unreachable) {
        const found = await fromShared()
        if (found) return { value: found.value as T, staleAgeMs: now() - found.at }
        throw Object.assign(new Error('Backend javob bermayapti (cooldown), saqlangan nusxa yo‘q'), { statusCode: 503 })
      }
    }

    const attempt = async (): Promise<T> => {
      try {
        const value = await fetcher()
        downUntil = 0
        unreachable = false
        if (keep) {
          remember(key, value)
          options.shared?.set(key, { value, at: now() }).catch(() => {})
        }
        return value
      }
      catch (error) {
        if (isBackendFailure(error) && statusOf(error) !== 429) {
          downUntil = now() + options.cooldownMs
          unreachable = isBackendDown(error)
          if (onWarn && now() - lastWarn > options.cooldownMs) {
            lastWarn = now()
            onWarn(error)
          }
        }
        throw error
      }
    }

    // Cooldown tugadi, lekin backend oxirgi marta o'chiq edi va eski nusxa bor — qaytdimi, FONDA tekshiramiz (bitta so'rov),
    // foydalanuvchi esa kutmaydi (aks holda har cooldown'dan keyin bitta so'rov backend timeout'ini — 8 s — kutardi)
    if (unreachable && keep) {
      const stale = usable(entry) ? entry : await fromShared()
      if (stale) {
        if (!probing) {
          probing = true
          downUntil = now() + options.cooldownMs
          attempt().catch(() => {}).finally(() => { probing = false })
        }
        return { value: stale.value as T, staleAgeMs: now() - stale.at }
      }
    }

    try {
      return { value: await attempt() }
    }
    catch (error) {
      if (!isBackendFailure(error)) throw error
      if (usable(entry)) return { value: entry.value as T, staleAgeMs: now() - entry.at }
      const found = await fromShared()
      if (found) return { value: found.value as T, staleAgeMs: now() - found.at }
      throw error
    }
  }

  return {
    run,
    /** Sinov va diagnostika uchun */
    get size() { return store.size },
    clear() { store.clear(); downUntil = 0; unreachable = false; probing = false },
  }
}
