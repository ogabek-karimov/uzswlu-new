<script setup lang="ts">
import type { DepartmentDetail, PageStaff } from '#shared/types/api'

// Kafedra sahifasi (fakultet ichki sahifasi, dekanat qolipida). Nomi, mudiri va xodimlari — HEMIS'dan; rasm, qisqa ta'rif,
// aloqa va ma'lumot bo'limlari (qolib: kafedra haqida, maqsad, ilmiy faoliyat…) — admin → Kafedralar.
// Ixcham: bo'limlar — yig'iladigan bloklar, xodimlar — kichik qatorlar (9 ta, qolgani «Hammasini ko'rsatish»), qidiruv.
const { t, locale } = useI18n()
const route = useRoute()
const localePath = useLocalePath()

const slug = computed(() => String(route.params.slug ?? ''))
const id = computed(() => String(route.params.id ?? ''))
const { data: dep, error } = await useFetch<DepartmentDetail>(() => `/api/faculties/${slug.value}/departments/${encodeURIComponent(id.value)}`, { query: { lang: locale } })
if (error.value || !dep.value) {
  throw createError({ statusCode: error.value?.statusCode ?? 404, statusMessage: 'Department not found', fatal: true })
}

const FIRST = 9
const q = ref('')
const showAll = ref(false)
const fold = (s: string) => s.toLowerCase().replace(/[‘’ʻʼ'`]/g, '').replace(/ö/g, 'o').replace(/ğ/g, 'g').replace(/ş/g, 'sh').replace(/ç/g, 'ch')
const fullName = (p: PageStaff) => staffName(p.name, p.patronymic).full
const found = computed(() => {
  const needle = fold(q.value.trim())
  return (dep.value?.staff ?? []).filter(p => !needle || fold(`${fullName(p)} ${p.position ?? ''}`).includes(needle))
})
const shown = computed(() => (showAll.value || q.value.trim() ? found.value : found.value.slice(0, FIRST)))
const tel = (phone: string) => `tel:${phone.replace(/[^\d+]/g, '')}`
const hasContact = computed(() => !!(dep.value?.contact.room || dep.value?.contact.ext || dep.value?.contact.email))

useSeo({
  title: () => `${dep.value?.name ?? ''} — ${dep.value?.faculty.name ?? ''}`,
  description: () => dep.value?.about || `${dep.value?.name ?? ''}: ${t('faculty.chair.info')}, ${t('faculty.chair.staff').toLowerCase()}`,
  image: () => dep.value?.image ?? undefined,
})
</script>

<template>
  <div v-if="dep" class="theme-green pb-24">
    <section class="mx-auto max-w-7xl px-4 pt-7 sm:px-6 lg:px-8">
      <PageBreadcrumbs
        :items="[
          { label: t('facultyList.title'), to: '/fakultetlar-va-kafedralar' },
          { label: dep.faculty.name, to: `/faculty/${dep.faculty.slug}` },
          { label: dep.name },
        ]"
      />

      <!-- Sarlavha: nomi, mudiri, qisqa ta'rif; rasm bo'lsa — o'ngda -->
      <div class="relative mt-7 grid overflow-hidden rounded-[32px] live-blue text-white lg:grid-cols-[1.5fr_1fr]">
        <span class="decor pointer-events-none absolute -right-24 -bottom-40 size-[420px] rounded-full border-[44px] border-white/5" aria-hidden="true" />
        <div class="relative p-6 sm:p-10">
          <p class="text-xs font-semibold tracking-[0.2em] text-accent-400 uppercase">{{ t('faculty.chair.eyebrow') }} · {{ dep.faculty.name }}</p>
          <h1 class="mt-2.5 font-display text-3xl leading-[1.08] font-semibold [overflow-wrap:anywhere] sm:text-[44px]">{{ dep.name }}</h1>
          <p v-if="dep.about" class="mt-4 max-w-2xl leading-relaxed whitespace-pre-line text-white/75">{{ dep.about }}</p>
          <dl class="mt-7 grid max-w-xl grid-cols-2 gap-4">
            <div v-if="dep.head" class="col-span-2 flex flex-col-reverse gap-1 border-t border-white/15 pt-3.5 sm:col-span-1">
              <dt class="text-[13px] text-white/60">{{ t('faculty.chair.head') }}</dt>
              <dd class="text-[17px] font-semibold text-white/90">{{ dep.head }}</dd>
            </div>
            <div class="flex flex-col-reverse gap-1 border-t border-white/15 pt-3.5">
              <dt class="text-[13px] text-white/60">{{ t('faculty.chair.staffCount') }}</dt>
              <dd class="font-display text-[30px] leading-none font-semibold text-white/85">{{ dep.staff.length }}</dd>
            </div>
          </dl>
          <p class="mt-4 flex items-center gap-2 text-xs text-white/50"><span class="size-2 rounded-full bg-emerald-400" />{{ t('faculty.chair.source') }}</p>
        </div>
        <div v-if="dep.image" class="relative min-h-56 lg:min-h-full">
          <img :src="dep.image" :alt="dep.name" class="absolute inset-0 size-full object-cover" loading="eager">
        </div>
      </div>
    </section>

    <!-- Kafedra haqida (qolib bo'limlari) -->
    <section id="info" class="mx-auto max-w-7xl scroll-mt-40 px-4 pt-12 sm:px-6 lg:px-8">
      <SectionHeading :eyebrow="t('faculty.chair.eyebrow')" :title="t('faculty.chair.info')" />
      <InfoSections v-if="dep.sections.length" :sections="dep.sections" class="mt-6" />
      <p v-else class="mt-6 rounded-2xl border border-dashed border-line bg-white p-5 text-sm text-muted">{{ t('faculty.chair.emptyInfo') }}</p>
    </section>

    <!-- Professor-o'qituvchilar (HEMIS) -->
    <section id="staff" class="mx-auto max-w-7xl scroll-mt-40 px-4 pt-12 sm:px-6 lg:px-8">
      <div class="flex flex-wrap items-end justify-between gap-4">
        <SectionHeading :eyebrow="t('faculty.chair.eyebrow')" :title="t('faculty.chair.staff')" />
        <label v-if="dep.staff.length > FIRST" class="relative w-full sm:w-72">
          <span class="sr-only">{{ t('faculty.chair.search') }}</span>
          <Icon name="lucide:search" class="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-muted" />
          <input v-model="q" type="search" :placeholder="t('faculty.chair.search')" class="h-10 w-full rounded-full border border-line bg-white pr-4 pl-10 text-sm outline-none focus:border-accent-500">
        </label>
      </div>
      <p v-if="!dep.staff.length" class="mt-6 rounded-2xl border border-dashed border-line bg-white p-5 text-sm text-muted">{{ t('faculty.chair.noStaff') }}</p>
      <template v-else>
        <ul v-if="shown.length" class="mt-6 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          <li v-for="p in shown" :key="p.id">
            <NuxtLink :to="localePath(`/teacher/${p.id}`)" class="group flex h-full items-center gap-3 rounded-2xl border border-line bg-white px-3.5 py-3 transition-colors hover:border-accent-500">
              <StaffAvatar :id="p.id" :name="fullName(p)" :photo="p.photo" :fallback="p.photoFallback" decorative class="size-12 shrink-0 rounded-full text-base" />
              <span class="min-w-0 flex-1">
                <span class="block text-[14.5px] leading-snug font-semibold group-hover:text-brand-700">{{ fullName(p) }}</span>
                <span v-if="p.position" class="mt-0.5 block truncate text-[12.5px] text-muted">{{ p.position }}</span>
              </span>
            </NuxtLink>
          </li>
        </ul>
        <p v-else class="mt-6 rounded-2xl border border-dashed border-line bg-white p-5 text-sm text-muted">{{ t('faculty.chair.notFound') }}</p>
        <div v-if="!q.trim() && found.length > FIRST" class="mt-4 flex justify-center">
          <button type="button" class="inline-flex h-10 items-center gap-1.5 rounded-full border border-line bg-white px-5 text-sm font-semibold transition-colors hover:border-accent-500" :aria-expanded="showAll" @click="showAll = !showAll">
            {{ showAll ? t('faculty.chair.showLess') : t('faculty.chair.showAll', { n: found.length }) }}
            <Icon name="lucide:chevron-down" class="size-4 transition-transform" :class="showAll && 'rotate-180'" />
          </button>
        </div>
      </template>
    </section>

    <!-- Aloqa va boshqa kafedralar -->
    <section class="mx-auto max-w-7xl px-4 pt-12 sm:px-6 lg:px-8">
      <div class="grid gap-6 rounded-[28px] bg-brand-50 p-6 sm:p-8 lg:grid-cols-[1fr_1.6fr]">
        <div>
          <h2 class="text-xl font-semibold">{{ t('faculty.chair.contact') }}</h2>
          <ul v-if="hasContact" class="mt-4 flex flex-col gap-3 text-[15px]">
            <li v-if="dep.contact.room" class="flex gap-3"><Icon name="lucide:map-pin" class="mt-0.5 size-5 shrink-0 text-brand-700" /><span><span class="text-muted">{{ t('faculty.chair.room') }}:</span> {{ dep.contact.room }}</span></li>
            <li v-if="dep.contact.ext" class="flex gap-3"><Icon name="lucide:phone" class="mt-0.5 size-5 shrink-0 text-brand-700" /><span><span class="text-muted">{{ t('faculty.chair.ext') }}:</span> {{ dep.contact.ext }}</span></li>
            <li v-if="dep.contact.email" class="flex gap-3"><Icon name="lucide:mail" class="mt-0.5 size-5 shrink-0 text-brand-700" /><a :href="`mailto:${dep.contact.email}`" class="break-all hover:text-brand-700">{{ dep.contact.email }}</a></li>
          </ul>
          <NuxtLink :to="localePath(`/faculty/${dep.faculty.slug}`)" class="mt-6 inline-flex h-11 items-center gap-2 rounded-full border border-line bg-white px-5 text-sm font-semibold transition-colors hover:border-accent-500">
            <Icon name="lucide:arrow-left" class="size-4" />
            {{ t('faculty.chair.back') }}
          </NuxtLink>
        </div>
        <nav v-if="dep.others.length" :aria-label="t('faculty.chair.others')">
          <h2 class="text-xl font-semibold">{{ t('faculty.chair.others') }}</h2>
          <ul class="mt-4 flex flex-wrap gap-2">
            <li v-for="o in dep.others" :key="o.id">
              <NuxtLink :to="localePath(`/faculty/${dep.faculty.slug}/kafedra/${o.id}`)" class="inline-flex min-h-9 items-center rounded-full border border-line bg-white px-3.5 py-1.5 text-[13.5px] font-medium transition-colors hover:border-accent-500 hover:text-brand-700">{{ o.name }}</NuxtLink>
            </li>
          </ul>
        </nav>
      </div>
    </section>
  </div>
</template>
