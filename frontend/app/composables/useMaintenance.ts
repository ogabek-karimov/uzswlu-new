import type { NuxtApp } from '#app'

/** Biror ma'lumot so'rovi 503 qaytargan: backend o'chiq va bu ma'lumotning saqlangan nusxasi yo'q (server/utils/backend.ts) */
export function hasBackendDown(nuxtApp: NuxtApp): boolean {
  return Object.values(nuxtApp.payload._errors ?? {}).some(e => (e as { statusCode?: number } | null | undefined)?.statusCode === 503)
}

/** «Sayt vaqtinça yangilanmoqda» xabarini ko'rsatish kerakmi (components/MaintenanceNotice.vue) */
export function useMaintenance() {
  const nuxtApp = useNuxtApp()
  return computed(() => hasBackendDown(nuxtApp))
}
