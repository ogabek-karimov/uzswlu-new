import tailwindcss from '@tailwindcss/vite'

// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  devtools: { enabled: true },

  // Production: sayt serveri bir nechta Node jarayonida ishlaydi (har biri alohida CPU yadrosida) — sahifani serverda
  // chizish (SSR) bitta jarayonda ~13 sahifa/s edi. Jarayonlar soni: NITRO_CLUSTER_WORKERS (docker-compose.prod.yml,
  // ildiz .env: FRONTEND_WORKERS; bo'sh bo'lsa — CPU yadrolari soni). Ichki kesh jarayonlar uchun umumiy — Redis
  // (server/plugins/cache-redis.ts). `npm run dev` ga ta'sir qilmaydi.
  nitro: { preset: 'node-cluster' },

  modules: ['@nuxtjs/i18n', '@nuxt/icon', '@nuxt/fonts'],

  css: ['~/assets/css/main.css'],

  vite: {
    plugins: [tailwindcss()],
  },

  runtimeConfig: {
    // Backend API manzili va kaliti (.env: NUXT_API_BASE, NUXT_API_TOKEN).
    // Faqat serverda qoladi, brauzerga chiqmaydi. Bo'sh bo'lsa — mock ma'lumot.
    apiBase: '',
    apiToken: '',
    // Faqat lokal sinov: backend «rol tanlab kirish» sahifasidan keladigan tokenni cookie'ga yozadi (.env: NUXT_DEV_LOGIN=true)
    devLogin: false,
    // O'zimizning CMS (Payload) — yangiliklar, e'lonlar, tadbirlar (.env: NUXT_CMS_BASE=http://localhost:3001/api/site).
    // Berilsa postlar shu yerdan olinadi; qolgan bo'limlar hozircha apiBase/mock'dan.
    cmsBase: '',
    // Backend o'chib qolsa, oxirgi muvaffaqiyatli javob shuncha soniya ko'rsatib turiladi (.env: NUXT_STALE_IF_ERROR_SECONDS). 0 — o'chirilgan.
    staleIfErrorSeconds: 3 * 60 * 60,
    // Backend yiqilgandan keyin shuncha soniya unga bormasdan saqlangan nusxa beriladi (NUXT_BACKEND_COOLDOWN_SECONDS)
    backendCooldownSeconds: 15,
    // Sayt ichki keshi (defineCachedEventHandler) uchun Redis (NUXT_REDIS_URL, masalan redis://redis:6379/2). Bo'sh — har
    // jarayonning o'z xotirasi (lokal dev). Ko'p jarayonli rejimda shart: aks holda admin saqlagach /api/_purge faqat bitta
    // jarayon keshini tozalardi.
    redisUrl: '',
    // Rasm/fayllar sayt orqali beriladi va vaqtincha keshlanadi (/media/...). Backendning brauzerga ko'rinadigan
    // manzili (PUBLIC_SERVER_URL) — javobdagi havolalarni almashtirish uchun (NUXT_MEDIA_PUBLIC_ORIGIN).
    mediaPublicOrigin: 'http://localhost:8000',
    // Sayt serveridan backend fayllariga yo'l; bo'sh bo'lsa NUXT_API_BASE manzilidan olinadi (NUXT_MEDIA_UPSTREAM).
    mediaUpstream: '',
    public: {
      // Saytning ochiq manzili: canonical, hreflang, sitemap.xml, robots.txt, og:url (.env: NUXT_PUBLIC_SITE_URL=https://uzswlu.uz).
      // Bo'sh bo'lsa — so'rov kelgan manzil olinadi (nginx Host/X-Forwarded-* ni uzatishi shart).
      siteUrl: '',
    },
  },

  // Yuklama (ko'p tashrifchi): sahifalar CDN/nginx keshida 60 soniya turishi uchun javob sarlavhalari beriladi;
  // bosh sahifalar (4 til) Node'ning o'zida ham stale-while-revalidate bilan keshlanadi — SSR har so'rovda qayta ishlamaydi.
  // Shaxsiy yoki cheksiz xilma-xil sahifalar (kabinet, qidiruv) keshlanmaydi. Nginx namunasi: docs/10-server.md
  routeRules: {
    // Sahifani nginx keshlaydi (kalit: domen + manzil). Muddatlar QISQA: nginx ham, Nitro ham «eskisini berib, fonda yangilash»ni
    // ketma-ket qilsa, admin o'zgartirgan kontent 2 daqiqagacha ko'rinmay qolardi (o'lchangan: 114 s). Shuning uchun Nitro'da `swr` yo'q —
    // keshlash faqat nginx'da (`proxy_cache_lock`: Node'ga har sahifa uchun 30 sekundda bitta so'rov).
    '/**': { headers: { 'cache-control': 'public, s-maxage=30, stale-while-revalidate=30' } },
    '/_nuxt/**': { headers: { 'cache-control': 'public, max-age=31536000, immutable' } },
    '/dashboard': { headers: { 'cache-control': 'private, no-store' } },
    '/ru/dashboard': { headers: { 'cache-control': 'private, no-store' } },
    '/en/dashboard': { headers: { 'cache-control': 'private, no-store' } },
    '/zh/dashboard': { headers: { 'cache-control': 'private, no-store' } },
    '/search': { headers: { 'cache-control': 'private, no-store' } },
    '/ru/search': { headers: { 'cache-control': 'private, no-store' } },
    '/en/search': { headers: { 'cache-control': 'private, no-store' } },
    '/zh/search': { headers: { 'cache-control': 'private, no-store' } },
    '/api/**': { headers: { 'cache-control': 'private, no-store' } },
  },

  i18n: {
    defaultLocale: 'uz',
    strategy: 'prefix_except_default',
    detectBrowserLanguage: false,
    // Faqat modulning ichki hisob-kitobi uchun; canonical/hreflang'ni app/composables/useSeo.ts muhitdagi domen bilan yasaydi
    baseUrl: process.env.NUXT_PUBLIC_SITE_URL || 'http://localhost:3000',
    locales: [
      { code: 'uz', language: 'uz-Latn-UZ', name: 'O‘zbekcha', file: 'uz.json' },
      { code: 'ru', language: 'ru-RU', name: 'Русский', file: 'ru.json' },
      { code: 'en', language: 'en-US', name: 'English', file: 'en.json' },
      { code: 'zh', language: 'zh-CN', name: '中文', file: 'zh.json' },
    ],
  },

  fonts: {
    // Shriftlar faqat Google'dan: bunny.net ga ulanish serverda uzilsa, build yiqilmasin (fonts.bunny.net/list — TLS xatosi)
    providers: { bunny: false },
    families: [
      { name: 'Onest', provider: 'google', weights: [400, 500, 600, 700], global: true },
      { name: 'Playfair Display', provider: 'google', weights: [500, 600, 700], styles: ['normal', 'italic'], global: true },
    ],
  },

  icon: {
    clientBundle: { scan: true },
  },
})
