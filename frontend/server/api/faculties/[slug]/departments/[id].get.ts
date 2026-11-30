import type { DepartmentDetail } from '#shared/types/api'

// Kafedra sahifasi: nomi, mudiri, xodimlari (HEMIS) + rasm, ta'rif, aloqa, ma'lumot bo'limlari (admin → Kafedralar).
export default defineCachedEventHandler(
  async (event): Promise<DepartmentDetail> => {
    const slug = getRouterParam(event, 'slug') ?? ''
    const id = decodeURIComponent(getRouterParam(event, 'id') ?? '')
    if (!/^[a-z0-9-]{1,80}$/.test(slug) || !/^[\w.-]{1,120}$/.test(id)) throw createError({ statusCode: 404, statusMessage: 'Department not found' })

    const lang = normalizeLocale(getQuery(event).lang)
    const { apiBase, cmsBase } = useRuntimeConfig(event)
    const path = `/faculties/${slug}/departments/${encodeURIComponent(id)}`

    if (cmsBase) {
      return cmsFetch<DepartmentDetail>(event, path, { lang }).catch((error) => {
        if ((error as { statusCode?: number }).statusCode === 404) throw createError({ statusCode: 404, statusMessage: 'Department not found' })
        throw error
      })
    }

    if (!apiBase) {
      const dep = getMockDepartment(lang, slug, id)
      if (!dep) throw createError({ statusCode: 404, statusMessage: 'Department not found' })
      return dep
    }

    return backendFetch<DepartmentDetail>(event, path, { lang })
  },
  {
    maxAge: 5,
    swr: false,   // fakultet sahifasidagidek: admin saqlagach eng ko'pi 5 soniya
    getKey: event => `department:${getRouterParam(event, 'slug')}:${getRouterParam(event, 'id')}:${normalizeLocale(getQuery(event).lang)}`,
    shouldBypassCache: () => import.meta.dev,
  },
)
