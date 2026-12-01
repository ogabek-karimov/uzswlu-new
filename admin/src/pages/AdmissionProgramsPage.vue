<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import Icon from '@/components/Icon.vue'
import { api } from '@/lib/api'
import { confirmLeave } from '@/lib/confirm'
import { dateTime } from '@/lib/format'
import { trackUnsaved } from '@/lib/session'

// Qabul sahifasidagi «Özingizga mos yönalişni toping»: yönalişlar HEMIS'dan keladi (fakultet böyiça), admin
// saytda körinadiganlarini belgilaydi va muddatini tögrilaydi (HEMIS'da muddat yöq). Backend: /api/cms/panel/admission-programs
type Level = 'bachelor' | 'master' | 'phd'
type Item = { key: string; facultySlug: string; faculty: string; code: string; title: string; level: Level; formId: string; years: number; show: boolean }
type Extra = { id: number; code: string; title: string; faculty: string; level: Level; formId: string; years: number; show: boolean }
type State = { syncedAt?: string | null; items: Item[]; extra: Extra[]; message?: string }

const LEVELS: { key: Level | 'all'; label: string }[] = [
  { key: 'all', label: 'Barçasi' }, { key: 'bachelor', label: 'Bakalavriat' }, { key: 'master', label: 'Magistratura' }, { key: 'phd', label: 'Doktorantura' },
]
const LEVEL_LABEL: Record<string, string> = { bachelor: 'Bakalavriat', master: 'Magistratura', phd: 'Doktorantura' }
const FORM_LABEL: Record<string, string> = { day: 'Kunduzgi', evening: 'Keçki', distance: 'Sirtqi' }

const items = ref<Item[]>([])
const extra = ref<Extra[]>([])
const syncedAt = ref<string | null>(null)
const saved = ref('')              // oxirgi saqlangan holat (özgariş bormi — taqqoslaş uçun)
const loading = ref(true)
const saving = ref(false)
const error = ref('')
const message = ref('')
const q = ref('')
const level = ref<Level | 'all'>('all')
const onlyShown = ref(false)

const snapshot = () => JSON.stringify([items.value.map(x => [x.key, x.show, x.years]), extra.value.map(x => [x.id, x.show])])
const dirty = computed(() => !loading.value && snapshot() !== saved.value)
const shownCount = computed(() => items.value.filter(x => x.show).length + extra.value.filter(x => x.show).length)

function apply(s: State) {
  items.value = s.items
  extra.value = s.extra
  if (s.syncedAt !== undefined) syncedAt.value = s.syncedAt ?? null
  saved.value = snapshot()
}

onMounted(async () => {
  try { apply(await api.get<State>('/panel/admission-programs')) }
  catch (e) { error.value = (e as Error).message }
  finally { loading.value = false }
})

const fold = (s: string) => s.toLocaleLowerCase('uz').replace(/[ʻʼ'‘’`]/g, '')
const visible = computed(() => {
  const needle = fold(q.value.trim())
  return items.value.filter(x => (level.value === 'all' || x.level === level.value) && (!onlyShown.value || x.show)
    && (!needle || fold(`${x.code} ${x.title} ${x.faculty}`).includes(needle)))
})
// Fakultet böyiça guruhlar (HEMIS tartibida)
const groups = computed(() => {
  const map = new Map<string, { slug: string; name: string; rows: Item[] }>()
  for (const x of visible.value) {
    if (!map.has(x.facultySlug)) map.set(x.facultySlug, { slug: x.facultySlug, name: x.faculty, rows: [] })
    map.get(x.facultySlug)!.rows.push(x)
  }
  return [...map.values()]
})
const allOn = (rows: Item[]) => rows.length > 0 && rows.every(x => x.show)
function setAll(rows: Item[], value: boolean) { rows.forEach((x) => { x.show = value }) }

async function save() {
  saving.value = true
  error.value = ''
  try {
    const res = await api.post<State>('/panel/admission-programs', {
      items: items.value.map(x => ({ key: x.key, show: x.show, years: x.years })),
      extra: extra.value.map(x => ({ id: x.id, show: x.show })),
    })
    apply(res)
    message.value = res.message ?? 'Saqlandi'
    setTimeout(() => { message.value = '' }, 3000)
  }
  catch (e) { error.value = (e as Error).message }
  finally { saving.value = false }
}

trackUnsaved(dirty)
onBeforeRouteLeave(() => !dirty.value || confirmLeave())
</script>

<template>
  <div class="flex flex-col gap-[18px]">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-[28px] font-bold tracking-tight">Qabul yönalişlari</h1>
        <p class="mt-1.5 max-w-3xl text-[15px] text-muted">
          Sayt «Qabul» sahifasidagi «Özingizga mos yönalişni toping» röyxati. Yönalişlar HEMIS'dan keladi — saytda körinadiganlarini belgilang.
          Nomi HEMIS'dagi kabi; muddat HEMIS'da yöq, kerak bölsa tögrilang.
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2.5">
        <span v-if="dirty" class="text-[13px] text-[#8A5A00]">Saqlanmagan özgarişlar bor</span>
        <span v-else-if="message" class="flex items-center gap-1.5 text-[13px] text-[#0B5A43]"><Icon name="check" :size="15" />{{ message }}</span>
        <button type="button" class="btn-primary h-[46px] px-5" :disabled="saving || !dirty" @click="save">{{ saving ? 'Saqlanmoqda…' : 'Saqlaş' }}</button>
      </div>
    </div>

    <p v-if="error" role="alert" class="rounded-xl bg-red-50 px-4 py-3 text-sm text-red-800">{{ error }}</p>

    <section class="card flex flex-wrap items-center gap-3 px-5 py-4">
      <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-[#DDFBF0] text-[#0B5A43]"><Icon name="check" :size="18" /></span>
      <div class="min-w-0 flex-1">
        <p class="text-base font-bold">Saytda {{ shownCount }} ta yönaliş</p>
        <p class="text-[13px] text-muted">HEMIS'da {{ items.length }} ta<span v-if="syncedAt"> · oxirgi sinxronlaş: {{ dateTime(syncedAt) }}</span></p>
      </div>
      <label class="flex h-11 min-w-[220px] flex-1 items-center gap-2.5 rounded-xl border border-field px-3.5 text-muted sm:max-w-[320px]">
        <Icon name="search" :size="17" />
        <input v-model="q" aria-label="Yönaliş qidiriş" placeholder="Shifr, nom yoki fakultet…" class="min-w-0 flex-1 bg-transparent text-[15px] outline-none">
      </label>
    </section>

    <div class="flex flex-wrap items-center gap-2">
      <button
        v-for="l in LEVELS" :key="l.key" type="button" :aria-pressed="level === l.key"
        class="h-10 rounded-full border px-4 text-sm font-semibold transition-colors"
        :class="level === l.key ? 'border-mint bg-mint text-ink' : 'border-line bg-white text-muted hover:text-ink'"
        @click="level = l.key"
      >{{ l.label }}</button>
      <label class="ml-auto flex cursor-pointer items-center gap-2 text-sm font-medium text-muted">
        <input v-model="onlyShown" type="checkbox" class="size-4 accent-[#0B5A43]"> Faqat saytdagilar
      </label>
    </div>

    <p v-if="loading" class="card px-5 py-10 text-center text-muted">Yuklanmoqda…</p>
    <p v-else-if="!items.length" class="card px-5 py-10 text-center text-muted">HEMIS'dan yönalişlar kelmadi. HEMIS ulanganini va sinxronlaş ötganini tekshiring.</p>
    <p v-else-if="!groups.length" class="card px-5 py-10 text-center text-muted">Heç narsa topilmadi.</p>

    <section v-for="g in groups" :key="g.slug" class="card overflow-hidden">
      <header class="flex items-center gap-3 border-b border-line px-5 py-3.5">
        <h2 class="min-w-0 flex-1 text-base font-bold">{{ g.name }}</h2>
        <span class="text-[13px] text-subtle">{{ g.rows.filter(x => x.show).length }} / {{ g.rows.length }}</span>
        <button type="button" class="btn-ghost h-8! px-3! text-xs!" @click="setAll(g.rows, !allOn(g.rows))">{{ allOn(g.rows) ? 'Barçasini oliş' : 'Barçasini belgilaş' }}</button>
      </header>
      <ul class="divide-y divide-line">
        <li v-for="x in g.rows" :key="x.key" class="flex flex-wrap items-center gap-x-4 gap-y-2 px-5 py-3" :class="x.show && 'bg-[#F3FDF9]'">
          <label class="flex min-w-0 flex-[1_1_320px] cursor-pointer items-center gap-3">
            <input v-model="x.show" type="checkbox" class="size-5 shrink-0 accent-[#0B5A43]" :aria-label="`${x.title} — saytda körsatiş`">
            <span class="min-w-0">
              <span class="block text-[15px] leading-snug font-semibold">{{ x.title }}</span>
              <span class="mt-0.5 block text-[13px] text-muted">{{ x.code || 'shifrsiz' }} · {{ LEVEL_LABEL[x.level] }} · {{ FORM_LABEL[x.formId] ?? x.formId }}</span>
            </span>
          </label>
          <label class="flex items-center gap-2 text-[13px] text-muted">
            Muddat
            <input v-model.number="x.years" type="number" min="1" max="10" class="field h-9! w-16! px-2! text-center text-sm!" :aria-label="`${x.title} — muddat (yil)`">
            yil
          </label>
        </li>
      </ul>
    </section>

    <section v-if="extra.length" class="card overflow-hidden">
      <header class="border-b border-line px-5 py-3.5">
        <h2 class="text-base font-bold">HEMIS'da topilmagan yönalişlar</h2>
        <p class="mt-0.5 text-[13px] text-muted">Avval qölda kiritilgan va hozir saytda turgan yönalişlar. HEMIS röyxatida yöq — kerak bölmasa belgini oling.</p>
      </header>
      <ul class="divide-y divide-line">
        <li v-for="x in extra" :key="x.id" class="px-5 py-3" :class="x.show && 'bg-[#FFFBF0]'">
          <label class="flex cursor-pointer items-center gap-3">
            <input v-model="x.show" type="checkbox" class="size-5 shrink-0 accent-[#8A5A00]" :aria-label="`${x.title} — saytda körsatiş`">
            <span class="min-w-0">
              <span class="block text-[15px] leading-snug font-semibold">{{ x.title }}</span>
              <span class="mt-0.5 block text-[13px] text-muted">{{ x.code }} · {{ LEVEL_LABEL[x.level] }} · {{ FORM_LABEL[x.formId] ?? x.formId }}<span v-if="x.faculty"> · {{ x.faculty }}</span></span>
            </span>
          </label>
        </li>
      </ul>
    </section>
  </div>
</template>
