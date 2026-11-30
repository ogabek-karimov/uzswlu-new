<script setup lang="ts">
// Ma'lumot bo'limlari (qolib: backend `apps/structure/info.py`) — fakultet va kafedra sahifasida. HEMIS'da yo'q ma'lumot
// (tarix, faoliyat, hamkorlik, yutuqlar…), admin → Fakultetlar / Kafedralar. Ixcham: yig'iladigan bloklar, 2 ustun;
// bo'limlar ko'p bo'lsa hammasi yopiq, 1–2 ta bo'lsa birinchisi ochiq.
import type { InfoSection } from '#shared/types/api'

const props = defineProps<{ sections: InfoSection[] }>()
const { t } = useI18n()

const ICONS: Record<string, string> = {
  history: 'lucide:landmark', activity: 'lucide:graduation-cap', international: 'lucide:globe-2', achievements: 'lucide:trophy',
  internship: 'lucide:plane', facilities: 'lucide:building-2', admission: 'lucide:door-open', goals: 'lucide:target',
  research: 'lucide:flask-conical', publications: 'lucide:book-open-text', partners: 'lucide:handshake', events: 'lucide:calendar-heart',
}

const open = ref<boolean[]>([])
watch(() => props.sections, list => { open.value = list.map((_, i) => list.length <= 2 && i === 0) }, { immediate: true })
const allOpen = computed(() => open.value.length > 0 && open.value.every(Boolean))
function toggleAll() {
  const next = !allOpen.value
  open.value = open.value.map(() => next)
}
function onToggle(i: number, event: Event) {
  open.value[i] = (event.target as HTMLDetailsElement).open
}
</script>

<template>
  <div v-if="sections.length">
    <div v-if="sections.length > 2" class="mb-3 flex justify-end">
      <button type="button" class="inline-flex h-9 items-center gap-1.5 rounded-full border border-line bg-white px-4 text-sm font-semibold text-ink transition-colors hover:border-accent-500" @click="toggleAll">
        <Icon :name="allOpen ? 'lucide:chevrons-down-up' : 'lucide:chevrons-up-down'" class="size-4" />
        {{ allOpen ? t('faculty.info.collapse') : t('faculty.info.expand') }}
      </button>
    </div>
    <div class="grid grid-cols-1 items-start gap-3 lg:grid-cols-2">
      <details v-for="(s, i) in sections" :key="s.key" :open="open[i]" class="group rounded-2xl border border-line bg-white transition-colors open:border-accent-500/60" @toggle="onToggle(i, $event)">
        <summary class="flex cursor-pointer list-none items-center gap-3 px-5 py-3.5 text-[15px] font-semibold [&::-webkit-details-marker]:hidden">
          <span class="grid size-8 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700"><Icon :name="ICONS[s.key] ?? 'lucide:file-text'" class="size-4" /></span>
          <span class="min-w-0 flex-1">{{ s.title }}</span>
          <Icon name="lucide:chevron-down" class="size-4 shrink-0 text-muted transition-transform group-open:rotate-180" />
        </summary>
        <ProseHtml :html="s.html" class="info-section border-t border-line px-5 pt-3 pb-4" />
      </details>
    </div>
  </div>
</template>

<style scoped>
/* Ixcham matn: kichikroq shrift va oraliqlar (prose-page asosida); keng jadval — o'z ichida suriladi */
.info-section :deep(p), .info-section :deep(li) { font-size: 14.5px; line-height: 1.6; }
.info-section :deep(p) { margin: 0 0 0.6em; }
.info-section :deep(ul), .info-section :deep(ol) { margin: 0.2em 0 0.7em; padding-left: 1.15em; }
.info-section :deep(ul) { list-style: disc; }
.info-section :deep(ol) { list-style: decimal; }
.info-section :deep(li) { margin: 0.15em 0; }
.info-section :deep(h4) { margin: 0.9em 0 0.35em; font-size: 14px; font-weight: 700; color: var(--color-brand-800); }
.info-section :deep(table) { display: block; max-width: 100%; overflow-x: auto; font-size: 13.5px; }
.info-section :deep(*:last-child) { margin-bottom: 0; }
</style>
