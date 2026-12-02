// Har ochilgan (keshlanadigan) sahifani «issiq» ro'yxatga yozadi — admin saqlaganda backend ularni nginx'da yangilaydi (server/utils/hot-pages.ts)
export default defineNitroPlugin((nitroApp) => {
  nitroApp.hooks.hook('render:response', (response, { event }) => {
    if (event.method !== 'GET') return
    const status = response.statusCode ?? event.node.res.statusCode ?? 200
    const headers = (response.headers ?? {}) as Record<string, string | undefined>
    const cacheControl = String(headers['cache-control'] ?? getResponseHeader(event, 'cache-control') ?? '')
    if (shouldTrack(event.path, status, cacheControl)) void rememberPage(event.path)
  })
})
