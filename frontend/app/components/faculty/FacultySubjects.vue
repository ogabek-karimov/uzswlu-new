<script setup lang="ts">
// O'qitiladigan fanlar (HEMIS o'quv rejalaridan) — ixcham: bosqich filtri, qidiruv, ko'p bo'lsa sahifalab (12 tadan).
import type { FacultySubject } from '#shared/types/api'

const props = defineProps<{ subjects: FacultySubject[] }>()
const { t } = useI18n()

const PER_PAGE = 12
const ORDER = ['bachelor', 'master', 'phd'] as const
const levels = computed(() => ORDER.filter(l => props.subjects.some(s => s.level === l)))
const level = ref<'all' | FacultySubject['level']>('all')
const q = ref('')
const page = ref(1)
const listEl = ref<HTMLElement>()

const fold = (s: string) => s.toLowerCase().replace(/[‘’ʻʼ'`]/g, '').replace(/ö/g, 'o').replace(/ğ/g, 'g').replace(/ş/g, 'sh').replace(/ç/g, 'ch')
const filtered = computed(() => {
  const needle = fold(q.value.trim())
  return props.subjects.filter(s => (level.value === 'all' || s.level === level.value)
    && (!needle || fold(`${s.name} ${s.department ?? ''}`).includes(needle)))
})
const totalPages = computed(() => Math.max(1, Math.ceil(filtered.value.length / PER_PAGE)))
const shown = computed(() => filtered.value.slice((page.value - 1) * PER_PAGE, page.value * PER_PAGE))
watch([level, q], () => { page.value = 1 })

/** 1 … 4 5 6 … 20 */
const pages = computed(() => {
  const n = totalPages.value
  const set = [...new Set([1, n, page.value - 1, page.value, page.value + 1])].filter(x => x >= 1 && x <= n).sort((a, b) => a - b)
  const out: (number | 'gap')[] = []
  set.forEach((x, i) => {
    if (i && x - set[i - 1]! > 1) out.push('gap')
    out.push(x)
  })
  return out
})
function go(n: number) {
  page.value = Math.min(Math.max(1, n), totalPages.value)
  listEl.value?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
}
</script>

<template>
  <div>
    <p v-if="!subjects.length" class="rounded-2xl border border-dashed border-line bg-white p-5 text-sm text-muted">{{ t('faculty.subjects.empty') }}</p>
    <template v-else>
      <div class="flex flex-wrap items-center gap-2">
        <div v-if="levels.length > 1" role="group" :aria-label="t('faculty.table.level')" class="flex flex-wrap gap-1.5">
          <button v-for="l in (['all', ...levels] as const)" :key="l" type="button" :aria-pressed="level === l" class="tab-pill h-9 rounded-full border border-line bg-white px-4 text-sm font-semibold" :class="level === l && 'is-active'" @click="level = l">
            {{ l === 'all' ? t('faculty.subjects.all') : t(`faculty.levels.${l}`) }}
          </button>
        </div>
        <label class="relative ml-auto w-full sm:w-72">
          <span class="sr-only">{{ t('faculty.subjects.search') }}</span>
          <Icon name="lucide:search" class="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-muted" />
          <input v-model="q" type="search" :placeholder="t('faculty.subjects.search')" class="h-10 w-full rounded-full border border-line bg-white pr-4 pl-10 text-sm outline-none focus:border-accent-500">
        </label>
      </div>

      <p class="mt-3 text-[13px] text-muted">{{ t('faculty.subjects.count', { n: filtered.length }) }} · {{ t('faculty.subjects.source') }}</p>
      <ul v-if="shown.length" ref="listEl" class="mt-3 grid scroll-mt-48 grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
        <li v-for="s in shown" :key="`${s.level}-${s.name}`" class="flex items-start gap-3 rounded-xl border border-line bg-white px-4 py-3">
          <Icon name="lucide:book-open" class="mt-0.5 size-4 shrink-0 text-brand-600" />
          <div class="min-w-0 flex-1">
            <p class="text-[14.5px] leading-snug font-semibold">{{ s.name }}</p>
            <p class="mt-0.5 truncate text-[12.5px] text-muted">
              <span v-if="level === 'all' && levels.length > 1">{{ t(`faculty.levels.${s.level}`) }}</span>
              <span v-if="level === 'all' && levels.length > 1 && s.department"> · </span>
              <span v-if="s.department">{{ s.department }}</span>
            </p>
          </div>
          <span v-if="s.credit" class="shrink-0 rounded-full bg-brand-50 px-2 py-0.5 text-[11.5px] font-semibold text-brand-800">{{ t('faculty.subjects.credit', { n: s.credit }) }}</span>
        </li>
      </ul>
      <p v-else class="mt-3 rounded-xl border border-dashed border-line bg-white p-4 text-sm text-muted">{{ t('faculty.subjects.notFound') }}</p>

      <nav v-if="totalPages > 1" :aria-label="t('faculty.tabs.subjects')" class="mt-4 flex flex-wrap items-center justify-between gap-3">
        <span class="text-[13px] text-muted">{{ t('faculty.subjects.pageOf', { page, total: totalPages }) }}</span>
        <ul class="flex flex-wrap items-center gap-1 text-sm font-semibold">
          <li><button type="button" :disabled="page === 1" :aria-label="t('faculty.subjects.prev')" class="grid size-9 place-items-center rounded-xl border border-line bg-white transition-colors enabled:hover:border-accent-500 disabled:opacity-40" @click="go(page - 1)"><Icon name="lucide:chevron-left" class="size-4" /></button></li>
          <li v-for="(x, i) in pages" :key="i">
            <span v-if="x === 'gap'" class="grid size-9 place-items-center text-muted" aria-hidden="true">…</span>
            <button v-else type="button" :aria-current="x === page ? 'page' : undefined" class="grid size-9 place-items-center rounded-xl border transition-colors" :class="x === page ? 'live-active' : 'border-line bg-white hover:border-accent-500'" @click="go(x)">{{ x }}</button>
          </li>
          <li><button type="button" :disabled="page === totalPages" :aria-label="t('faculty.subjects.next')" class="grid size-9 place-items-center rounded-xl border border-line bg-white transition-colors enabled:hover:border-accent-500 disabled:opacity-40" @click="go(page + 1)"><Icon name="lucide:chevron-right" class="size-4" /></button></li>
        </ul>
      </nav>
    </template>
  </div>
</template>
