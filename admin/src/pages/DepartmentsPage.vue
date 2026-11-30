<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api, type I18n, type MediaDoc, type Paginated } from '@/lib/api'
import { LANGS, type Lang, SITE_URL } from '@/lib/constants'
import { hemisBadge, useHemis } from '@/lib/hemis'
import EditorBar from '@/components/EditorBar.vue'
import ImageField from '@/components/ImageField.vue'
import InfoSectionsEditor, { type InfoSection } from '@/components/InfoSectionsEditor.vue'
import ToggleSwitch from '@/components/ToggleSwitch.vue'

// Kafedralar: nomi, mudiri va xodimlar HEMIS'dan; qisqa ta'rif, rasm, aloqa, tarjimalar va ma'lumot bo'limlari (qolib) — shu yerda
type Dept = { id: number; hemisId: string; faculty?: string | null; name?: I18n; image?: MediaDoc | number | null; about?: I18n; room?: string | null; ext?: string | null; email?: string | null; showStaff?: boolean; sections?: InfoSection[] }

const route = useRoute()
const hemis = useHemis()
const badge = computed(() => hemisBadge(hemis.value))
const own = ref<Dept[]>([])
const faculty = ref('all')
const tab = ref<'all' | 'done' | 'todo'>('all')
const sel = ref<string | null>(null)
const lang = ref<Lang>('uz')
const saving = ref(false)
const saved = ref(false)
const error = ref('')
const form = reactive({ name: {} as I18n, image: null as MediaDoc | null, about: {} as I18n, room: '', ext: '', email: '', showStaff: true, sections: [] as InfoSection[] })
// Bo'limlar qolibi (bo'sh) — backend'dan; hali yozuvi yo'q kafedra uchun
const template = ref<InfoSection[]>([])

async function load() {
  own.value = (await api.get<Paginated<Dept>>('/departments', { limit: 1000, depth: 1 })).docs
}
onMounted(async () => {
  await load()
  template.value = (await api.get<{ department: InfoSection[] }>('/panel/info-templates')).department
  if (sel.value) pick(sel.value)
})

// HEMIS'dagi barcha kafedralar (fakultet bilan)
const all = computed(() => (hemis.value?.faculties ?? []).flatMap(f => f.departments.map(d => ({ ...d, faculty: f.slug, facultyName: f.name }))))
const ownOf = (id: string) => own.value.find(d => d.hemisId === id)
const hasText = (h?: string | null) => !!(h ?? '').replace(/<[^>]+>|&nbsp;|\s/g, '')
const filled = (id: string) => { const d = ownOf(id); return !!d?.about?.uz?.trim() || !!d?.sections?.some(x => hasText(x.html.uz)) }
const rows = computed(() => all.value.filter(d =>
  (faculty.value === 'all' || d.faculty === faculty.value)
  && (tab.value === 'all' || (tab.value === 'done' ? filled(d.id) : !filled(d.id)))))
const counts = computed(() => {
  const base = all.value.filter(d => faculty.value === 'all' || d.faculty === faculty.value)
  return { all: base.length, done: base.filter(d => filled(d.id)).length, todo: base.filter(d => !filled(d.id)).length }
})
const current = computed(() => all.value.find(d => d.id === sel.value) ?? null)

function pick(id: string) {
  sel.value = id
  saved.value = false
  error.value = ''
  const d = ownOf(id)
  Object.assign(form, { name: { ...(d?.name ?? {}) }, image: d?.image && typeof d.image === 'object' ? d.image : null, about: { ...(d?.about ?? {}) }, room: d?.room ?? '', ext: d?.ext ?? '', email: d?.email ?? '', showStaff: d?.showStaff !== false,
    sections: (d?.sections?.length ? d.sections : template.value).map(x => ({ ...x, title: { ...x.title }, html: { ...x.html } })) })
}

// Kafedra ro'yxat ichida, o'z joyida keng ochiladi (qolganlari pastga suriladi); yana bosilsa yoki «Yopish» — yopiladi
async function toggle(id: string) {
  if (sel.value === id) { sel.value = null; return }
  pick(id)
  await nextTick()
  document.getElementById(`dep-${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

// Fakultetlar sahifasidagi "Ta'rif →" havolasi: ?d=<kafedra>. Kirganda hech biri ochiq emas
watch([all, () => route.query.d], () => {
  const q = String(route.query.d ?? '')
  if (q && all.value.some(d => d.id === q) && sel.value !== q) { faculty.value = all.value.find(d => d.id === q)!.faculty; toggle(q) }
}, { immediate: true })

async function save() {
  if (!current.value) return
  if (form.sections.some(x => x.custom && !x.title.uz?.trim())) { error.value = 'Öz bölimingizga özbekça nom yozing'; return }
  saving.value = true
  error.value = ''
  const data = {
    hemisId: current.value.id, faculty: current.value.faculty,
    name: { ...form.name, uz: current.value.name },
    image: form.image?.id ?? null, about: form.about, room: form.room.trim() || null, ext: form.ext.trim() || null, email: form.email.trim() || null, showStaff: form.showStaff,
    sections: form.sections,
  }
  try {
    const existing = ownOf(current.value.id)
    if (existing) await api.patch(`/departments/${existing.id}`, data)
    else await api.post('/departments', data)
    await load()
    saved.value = true
  }
  catch (e) {
    error.value = (e as Error).message
  }
  finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="flex flex-col gap-[18px]">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-[28px] font-bold tracking-tight">Kafedralar</h1>
        <p class="mt-1.5 max-w-[700px] text-[15px] leading-normal text-muted">Kafedralar, mudirlar va xodimlar HEMIS’dan olinadi (özbekça nom ham — HEMIS ustuvor). Siz qisqa ta’rif, rasm, aloqa va kafedra haqidagi bölimlarni (qolib böyiça) töldirasiz.</p>
      </div>
      <span class="flex items-center gap-2 rounded-full px-3 py-2 text-[13px] font-semibold" :class="badge.ok ? 'bg-[#DDFBF0] text-[#0B5A43]' : 'bg-[#FEF3DC] text-[#8A5A00]'">
        <span class="size-[7px] rounded-full" :class="badge.ok ? 'bg-[#12B76A]' : 'bg-[#F79009]'" />{{ badge.text }}
      </span>
    </div>

    <section class="card min-w-0 p-0!">
      <div class="flex flex-wrap items-center gap-2.5 px-[18px] py-3.5">
        <select v-model="faculty" class="field h-10! w-auto! max-w-full" aria-label="Fakultet">
          <option value="all">Barça fakultetlar</option>
          <option v-for="f in hemis?.faculties ?? []" :key="f.slug" :value="f.slug">{{ f.name }}</option>
        </select>
        <div role="tablist" aria-label="Holati" class="flex gap-1">
          <button v-for="t in ([['all', 'Hammasi'], ['done', 'Töldirilgan'], ['todo', 'Töldiriş kerak']] as const)" :key="t[0]" type="button" role="tab" :aria-selected="tab === t[0]" class="h-9 rounded-full px-3 text-xs font-semibold" :class="tab === t[0] ? 'bg-mint text-ink' : 'border border-field text-[#3D3958]'" @click="tab = t[0]">{{ t[1] }} <span class="opacity-70">{{ counts[t[0]] }}</span></button>
        </div>
      </div>
      <ul class="border-t border-[#F0EEF6] text-sm">
        <li class="dep-cols hidden bg-[#FAF9FD] px-[18px] py-3 text-xs font-semibold text-muted md:grid" aria-hidden="true"><span>Kafedra</span><span>Mudir (HEMIS)</span><span>Fakultet</span><span>Ta’rif</span></li>
        <li v-if="!rows.length" class="px-5 py-10 text-center text-muted">Kafedra topilmadi.</li>
        <li v-for="d in rows" :id="`dep-${d.id}`" :key="d.id" class="scroll-mt-[84px] border-t border-[#F0EEF6]" :class="sel === d.id && 'mx-2 my-2 rounded-2xl border-2! border-brand-700 shadow-[0_18px_40px_-28px_rgb(56_43_133/0.5)]'">
          <button type="button" class="dep-cols grid w-full items-center gap-x-3 gap-y-1 px-[18px] py-3 text-left transition-colors hover:bg-[#FAF9FD]" :class="sel === d.id && 'rounded-t-2xl bg-brand-50 hover:bg-brand-50'" :aria-expanded="sel === d.id" :aria-controls="`dep-ed-${d.id}`" @click="toggle(d.id)">
            <span class="min-w-0"><b class="block">{{ d.name }}</b><span class="block text-[11px] text-subtle">HEMIS ID {{ d.id }}</span></span>
            <span class="text-[13px] text-muted"><span class="md:hidden">Mudir: </span>{{ d.head || '—' }}</span>
            <span class="text-[13px] text-muted">{{ d.facultyName }}</span>
            <span class="flex items-center justify-between gap-2">
              <span class="chip text-[11px]!" :class="filled(d.id) ? 'bg-[#DDFBF0] text-[#0B5A43]' : 'bg-[#FEF3DC] text-[#8A5A00]'">{{ filled(d.id) ? 'Töldirilgan' : 'Böş' }}</span>
              <span class="text-xs text-muted transition-transform" :class="sel === d.id && 'rotate-180'" aria-hidden="true">▾</span>
            </span>
          </button>

          <!-- Tanlangan kafedra: shu joyda keng ochiladi -->
          <div v-if="sel === d.id && current" :id="`dep-ed-${d.id}`">
            <EditorBar flush :saving="saving" @save="save" @close="sel = null">
              <span class="text-sm font-bold">Kafedrani tahrirlaş</span>
              <template #actions>
                <span v-if="error" class="text-sm text-red-600" role="alert">{{ error }}</span>
                <span v-else-if="saved" class="text-sm text-[#0B5A43]">Saqlandi ✓</span>
                <a :href="`${SITE_URL}/faculty/${current.faculty}/kafedra/${current.id}`" target="_blank" rel="noopener" class="btn-ghost h-9! px-3! text-sm!">Saytda ↗</a>
              </template>
            </EditorBar>
            <div class="grid gap-6 px-5 pt-4 pb-5 lg:grid-cols-[minmax(300px,380px)_minmax(0,1fr)]">
              <div class="flex min-w-0 flex-col gap-3">
                <ImageField v-model="form.image" folder="logos" label="+ Kafedra rasmi" />
                <fieldset>
                  <legend class="label">Nomi tarjimalari <span class="font-normal">— HEMIS’da faqat özbekça</span></legend>
                  <div class="flex flex-col gap-2">
                    <label v-for="l in LANGS.filter(x => x.code !== 'uz')" :key="l.code" class="flex items-center gap-2">
                      <span class="w-[30px] shrink-0 text-xs font-bold text-subtle">{{ l.short }}</span>
                      <input v-model="form.name[l.code]" class="field" :aria-label="`Nomi · ${l.label}`">
                    </label>
                  </div>
                </fieldset>
                <div>
                  <div class="mb-1.5 flex items-center justify-between gap-2">
                    <span class="label mb-0!">Qisqa ta’rif <span class="font-normal">(1–3 jumla)</span></span>
                    <div role="tablist" aria-label="Til" class="flex gap-1">
                      <button v-for="l in LANGS" :key="l.code" type="button" role="tab" :aria-selected="lang === l.code" class="h-7 min-w-[38px] rounded-lg px-2 text-[11px] font-bold" :class="lang === l.code ? 'bg-mint text-ink' : 'border border-field bg-white text-muted'" @click="lang = l.code">{{ l.short }}</button>
                    </div>
                  </div>
                  <textarea v-model="form.about[lang]" rows="3" class="field h-auto! py-2.5 leading-relaxed" :aria-label="`Qisqa ta’rif · ${lang}`" />
                </div>
                <div class="grid grid-cols-2 gap-2.5">
                  <div><label for="dp-room" class="label">Xona</label><input id="dp-room" v-model="form.room" class="field"></div>
                  <div><label for="dp-ext" class="label">Içki telefon</label><input id="dp-ext" v-model="form.ext" class="field" inputmode="numeric"></div>
                  <div class="col-span-2"><label for="dp-mail" class="label">E-poçta</label><input id="dp-mail" v-model="form.email" class="field" type="email" placeholder="kafedra@uzswlu.uz"></div>
                </div>
                <div class="flex items-center justify-between gap-3 text-[13px] text-[#3D3958]">
                  <span>Xodimlar röyxatini sahifada körsatiş (HEMIS’dan)</span>
                  <ToggleSwitch v-model="form.showStaff" label="Xodimlar röyxatini körsatiş" />
                </div>
              </div>
              <div class="min-w-0">
                <h3 class="mb-2 text-sm font-bold">Kafedra haqida — bölimlar <span class="text-xs font-medium text-subtle">· saytda yiğiladigan bloklar</span></h3>
                <InfoSectionsEditor v-model="form.sections" :owner="`dp-${current.id}`" />
              </div>
            </div>
          </div>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
@media (min-width: 768px) {
  .dep-cols { grid-template-columns: minmax(0, 2fr) minmax(0, 1fr) minmax(0, 1.3fr) 130px; }
}
</style>
