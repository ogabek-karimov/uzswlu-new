<script setup lang="ts">
import type { FacultyDetail, FacultyPerson } from '#shared/types/api'

// Fakultet dekanati — ichki sahifa qolipi. Ma'lumot saytda kiritilmaydi: dekan va dekanat xodimlari HEMIS'dan
// (fakultetning o'ziga biriktirilgan xodimlar, backend: apps/hemis/sync.py → deanery), qabul kunlari va aloqa — fakultet sozlamasidan.
const { t, locale } = useI18n()
const route = useRoute()
const localePath = useLocalePath()
const NuxtLink = resolveComponent('NuxtLink')

const slug = computed(() => String(route.params.slug ?? ''))
const { data: faculty, error } = await useFetch<FacultyDetail>(() => `/api/faculties/${slug.value}`, { query: { lang: locale } })
if (error.value || !faculty.value) {
  throw createError({ statusCode: error.value?.statusCode ?? 404, statusMessage: 'Faculty not found', fatal: true })
}

const isDeputy = (p: FacultyPerson) => /rinbosar|заместител|deputy/i.test(p.role)
const deputies = computed(() => (faculty.value?.deanery ?? []).filter(isDeputy))
const staff = computed(() => (faculty.value?.deanery ?? []).filter(p => !isDeputy(p)))
const dean = computed(() => faculty.value?.dean)
const hasDean = computed(() => !!dean.value?.name && !/^\[.*\]$/.test(dean.value.name))

const tel = (phone: string) => `tel:${phone.replace(/[^\d+]/g, '')}`
const profile = (p: FacultyPerson) => (p.staffId ? localePath(`/teacher/${p.staffId}`) : undefined)

useSeo({
  title: () => `${t('faculty.tabs.deanery')} — ${faculty.value?.name ?? ''}`,
  description: () => t('faculty.deaneryPage.lead', { name: faculty.value?.name ?? '' }),
})
</script>

<template>
  <div v-if="faculty" class="theme-green pb-24">
    <section class="mx-auto max-w-7xl px-4 pt-7 sm:px-6 lg:px-8">
      <PageBreadcrumbs
        :items="[
          { label: t('facultyList.title'), to: '/fakultetlar-va-kafedralar' },
          { label: faculty.name, to: `/faculty/${faculty.slug}` },
          { label: t('faculty.tabs.deanery') },
        ]"
      />

      <!-- Sarlavha -->
      <div class="relative mt-7 overflow-hidden rounded-[32px] live-blue p-6 text-white sm:p-12">
        <span class="decor pointer-events-none absolute -right-24 -bottom-40 size-[420px] rounded-full border-[44px] border-white/5" aria-hidden="true" />
        <p class="relative text-xs font-semibold tracking-[0.2em] text-accent-400 uppercase">{{ faculty.name }}</p>
        <h1 class="relative mt-2.5 font-display text-4xl leading-[1.05] font-semibold sm:text-[52px]">{{ t('faculty.tabs.deanery') }}</h1>
        <p class="relative mt-5 max-w-2xl text-lg leading-relaxed text-white/72">{{ t('faculty.deaneryPage.lead', { name: faculty.name }) }}</p>
        <dl class="relative mt-8 grid max-w-xl grid-cols-2 gap-4 sm:grid-cols-3">
          <div class="flex flex-col-reverse gap-1 border-t border-white/15 pt-4">
            <dt class="text-[13px] text-white/60">{{ t('faculty.deaneryPage.deputies') }}</dt>
            <dd class="font-display text-[34px] font-semibold text-white/85">{{ deputies.length }}</dd>
          </div>
          <div class="flex flex-col-reverse gap-1 border-t border-white/15 pt-4">
            <dt class="text-[13px] text-white/60">{{ t('faculty.deaneryPage.staff') }}</dt>
            <dd class="font-display text-[34px] font-semibold text-white/85">{{ staff.length }}</dd>
          </div>
        </dl>
        <p class="relative mt-4 flex items-center gap-2 text-xs text-white/50"><span class="size-2 rounded-full bg-emerald-400" />{{ t('faculty.deaneryPage.source') }}</p>
      </div>
    </section>

    <!-- Dekan -->
    <section class="mx-auto max-w-7xl px-4 pt-14 sm:px-6 lg:px-8">
      <SectionHeading :eyebrow="t('faculty.leadership')" :title="dean?.role || t('faculty.deaneryPage.dean')" />
      <div v-if="dean" class="mt-8 grid gap-6 rounded-[32px] border border-line bg-white p-6 sm:p-8 lg:grid-cols-[auto_1fr_auto] lg:items-center">
        <span class="grid size-32 shrink-0 place-items-center overflow-hidden rounded-full bg-brand-100 text-brand-700 sm:size-40">
          <img v-if="dean.photo" :src="dean.photo" :alt="dean.name" loading="eager" class="size-full object-cover">
          <Icon v-else name="lucide:user-round" class="size-14" />
        </span>
        <div class="min-w-0">
          <p class="font-display text-2xl font-semibold sm:text-3xl">
            <NuxtLink v-if="dean.staffId" :to="profile(dean)" class="hover:text-brand-700">{{ hasDean ? dean.name : t('faculty.deaneryPage.vacant') }}</NuxtLink>
            <template v-else>{{ hasDean ? dean.name : t('faculty.deaneryPage.vacant') }}</template>
          </p>
          <p v-if="dean.degree" class="mt-1 text-muted">{{ dean.degree }}</p>
          <dl class="mt-5 grid gap-4 text-sm sm:grid-cols-3">
            <div v-if="dean.hours"><dt class="text-muted">{{ t('faculty.hours') }}</dt><dd class="mt-0.5 font-medium">{{ dean.hours }}</dd></div>
            <div v-if="dean.phone"><dt class="text-muted">{{ t('leaders.phone') }}</dt><dd class="mt-0.5 font-medium"><a :href="tel(dean.phone)" class="hover:text-brand-700">{{ dean.phone }}</a></dd></div>
            <div v-if="dean.email"><dt class="text-muted">{{ t('leaders.email') }}</dt><dd class="mt-0.5 font-medium break-all"><a :href="`mailto:${dean.email}`" class="hover:text-brand-700">{{ dean.email }}</a></dd></div>
          </dl>
        </div>
        <div class="flex flex-col gap-3 sm:flex-row lg:flex-col">
          <a v-if="dean.email" :href="`mailto:${dean.email}`" class="flex h-[52px] items-center justify-center rounded-full live-btn px-6 font-semibold text-white">{{ t('faculty.contactDean') }}</a>
          <NuxtLink v-if="dean.staffId" :to="profile(dean)" class="flex h-[52px] items-center justify-center gap-2 rounded-full border border-line px-6 font-semibold transition-colors hover:border-accent-500">
            {{ t('faculty.deaneryPage.profile') }}
            <Icon name="lucide:arrow-right" class="size-4" />
          </NuxtLink>
        </div>
      </div>
    </section>

    <!-- O'rinbosarlar va xodimlar -->
    <section v-for="group in ([{ key: 'deputies', people: deputies }, { key: 'staff', people: staff }] as const)" :key="group.key" class="mx-auto max-w-7xl px-4 pt-14 sm:px-6 lg:px-8">
      <template v-if="group.people.length">
        <SectionHeading :eyebrow="t('faculty.tabs.deanery')" :title="t(`faculty.deaneryPage.${group.key}`)" />
        <ul v-reveal class="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          <li v-for="(p, i) in group.people" :key="p.staffId ?? i" data-reveal-item class="flex h-full flex-col rounded-3xl border border-line bg-white p-6 text-center transition-colors" :class="p.staffId && 'hover:border-accent-500'">
            <component :is="p.staffId ? NuxtLink : 'div'" :to="profile(p)" class="group flex flex-col items-center">
              <span class="grid size-[104px] place-items-center overflow-hidden rounded-full bg-brand-100 text-brand-700">
                <img v-if="p.photo" :src="p.photo" :alt="p.name" loading="lazy" decoding="async" class="size-full object-cover">
                <Icon v-else name="lucide:user-round" class="size-10" />
              </span>
              <p class="mt-[18px] text-[17px] font-semibold group-hover:text-brand-700">{{ p.name }}</p>
              <p class="mt-1 text-sm text-muted">{{ p.role }}</p>
            </component>
            <!-- HEMIS bermaydi: e-pochta/ichki telefon — xodim kabinetidan, ish vaqti — fakultet sozlamasidan -->
            <dl v-if="p.email || p.phone || p.hours" class="mt-4 space-y-2.5 border-t border-line pt-4 text-left text-sm">
              <div v-if="p.email"><dt class="sr-only">{{ t('leaders.email') }}</dt><dd class="flex gap-2.5 min-w-0 break-all"><Icon name="lucide:mail" class="mt-0.5 size-4 shrink-0 text-brand-700" /><span class="min-w-0"><a :href="`mailto:${p.email}`" class="hover:text-brand-700">{{ p.email }}</a></span></dd></div>
              <div v-if="p.phone"><dt class="sr-only">{{ t('leaders.phone') }}</dt><dd class="flex gap-2.5"><Icon name="lucide:phone" class="mt-0.5 size-4 shrink-0 text-brand-700" /><span class="min-w-0"><a :href="tel(p.phone)" class="hover:text-brand-700">{{ p.phone }}</a></span></dd></div>
              <div v-if="p.hours"><dt class="sr-only">{{ t('faculty.deaneryPage.workHours') }}</dt><dd class="flex gap-2.5 whitespace-pre-line text-muted"><Icon name="lucide:clock" class="mt-0.5 size-4 shrink-0 text-brand-700" /><span class="min-w-0">{{ p.hours }}</span></dd></div>
            </dl>
          </li>
        </ul>
      </template>
    </section>
    <section v-if="!deputies.length && !staff.length" class="mx-auto max-w-7xl px-4 pt-10 sm:px-6 lg:px-8">
      <p class="rounded-3xl border border-dashed border-line bg-white p-6 text-sm text-muted">{{ t('faculty.deaneryPage.empty') }}</p>
    </section>

    <!-- Aloqa -->
    <section class="mx-auto max-w-7xl px-4 pt-14 sm:px-6 lg:px-8">
      <div class="flex flex-wrap items-center justify-between gap-6 rounded-[28px] bg-brand-50 p-8">
        <div>
          <h2 class="text-xl font-semibold">{{ t('faculty.contact') }}</h2>
          <ul class="mt-4 flex flex-col gap-3 text-[15px]">
            <li v-if="faculty.contact.address" class="flex gap-3"><Icon name="lucide:map-pin" class="mt-0.5 size-5 shrink-0 text-brand-700" />{{ faculty.contact.address }}</li>
            <li v-if="faculty.contact.phone" class="flex gap-3"><Icon name="lucide:phone" class="mt-0.5 size-5 shrink-0 text-brand-700" /><a :href="tel(faculty.contact.phone)" class="hover:text-brand-700">{{ faculty.contact.phone }}</a></li>
            <li v-if="faculty.contact.email" class="flex gap-3"><Icon name="lucide:mail" class="mt-0.5 size-5 shrink-0 text-brand-700" /><a :href="`mailto:${faculty.contact.email}`" class="break-all hover:text-brand-700">{{ faculty.contact.email }}</a></li>
          </ul>
        </div>
        <NuxtLink :to="localePath(`/faculty/${faculty.slug}`)" class="inline-flex h-[52px] items-center gap-2 rounded-full border border-line bg-white px-6 font-semibold transition-colors hover:border-accent-500">
          <Icon name="lucide:arrow-left" class="size-4" />
          {{ t('faculty.deaneryPage.back') }}
        </NuxtLink>
      </div>
    </section>
  </div>
</template>
