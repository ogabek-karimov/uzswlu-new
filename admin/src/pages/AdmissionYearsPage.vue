<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { api, type I18n, type MediaDoc, type Paginated } from '@/lib/api'
import { SITE_URL } from '@/lib/constants'
import EditorBar from '@/components/EditorBar.vue'
import Icon from '@/components/Icon.vue'
import I18nFields from '@/components/I18nFields.vue'
import LookField from '@/components/LookField.vue'
import ToggleSwitch from '@/components/ToggleSwitch.vue'
import { askConfirm } from '@/lib/confirm'

// Qabul yillari: qoralama → faol (bittasi, saytning hamma joyida) → arxiv (saytda ko'rsatish/yashirish).
// Faol qilish oldingi faol yilni arxivga o'tkazadi va o'sha paytdagi yo'nalishlarni saqlaydi (yo'nalishlar — «Qabul yönalişlari», HEMIS).
type Status = 'draft' | 'active' | 'archive'
type DateRow = { title: I18n; period: I18n; current: boolean }
type FaqRow = { question: I18n; answer: I18n }
type StepRow = { title: I18n; text: I18n }
type CardRow = { icon: string; title: I18n; text: I18n; cta: I18n; url: string }
// Saytdagi tayyor belgilar (backend: admission_defaults.CARD_ICONS, sayt: qabul sahifasi CARD_ICONS)
const CARD_ICONS: { key: string; label: string }[] = [
  { key: 'wallet', label: 'Hamyon (tölov)' }, { key: 'award', label: 'Mukofot (grant)' }, { key: 'graduation-cap', label: 'Bitiruvçi qalpoği' },
  { key: 'book-open', label: 'Kitob' }, { key: 'file-text', label: 'Hujjat' }, { key: 'calendar', label: 'Taqvim' },
  { key: 'info', label: 'Ma’lumot' }, { key: 'users', label: 'Odamlar' },
]
type Year = {
  id: number; year: string; slug: string; status: Status; public: boolean
  applyUrl: string; documents: I18n; documentsUrl: string; address: I18n; hours: I18n; phone: string; telegram: string
  contactTitle: I18n; contactImage: MediaDoc | null; contactColor: string; heroImage: MediaDoc | null; heroColor: string
  dates: DateRow[]; faq: FaqRow[]; programsCount: number
  lead: I18n; stepsTitle: I18n; steps: StepRow[]; cards: CardRow[]
}
const STATUS: Record<Status, { label: string; cls: string }> = {
  active: { label: 'Faol — saytda', cls: 'bg-[#DDFBF0] text-[#0B5A43]' },
  draft: { label: 'Qoralama', cls: 'bg-[#FFF4DB] text-[#8A5A00]' },
  archive: { label: 'Arxiv', cls: 'bg-[#F1F0F5] text-muted' },
}

const items = ref<Year[]>([])
const selected = ref<number | null>(null)
const form = reactive<Partial<Year>>({})
const saving = ref(false)
const error = ref('')
const notice = ref('')
const newYear = ref('')

async function load(keep?: number) {
  const r = await api.get<Paginated<Year>>('/admission-years', { sort: '-year', limit: 100, depth: 1 })
  items.value = r.docs
  // Kirganda tahrir yopiq (hec bir yil tanlanmaydi) — faqat yangi oçilgan / faol qilingan yil oçiq qoladi
  const pick = keep ? items.value.find(y => y.id === keep) : null
  if (pick) open(pick)
  else selected.value = null
}
onMounted(() => load())

const current = computed(() => items.value.find(y => y.id === selected.value) ?? null)
const active = computed(() => items.value.find(y => y.status === 'active') ?? null)
const nextYear = computed(() => {
  const last = items.value.map(y => Number(y.year.slice(0, 4))).sort((a, b) => b - a)[0] ?? new Date().getFullYear()
  return `${last + 1}/${last + 2}`
})

function close() {
  selected.value = null
  error.value = ''
}

function open(y: Year) {
  selected.value = y.id
  error.value = ''
  Object.assign(form, JSON.parse(JSON.stringify(y)))
}

async function save() {
  if (!current.value) return
  saving.value = true
  error.value = ''
  try {
    const { year, applyUrl, documents, documentsUrl, address, hours, phone, telegram, dates, faq, lead, stepsTitle, steps, cards, contactTitle, contactImage, contactColor, heroImage, heroColor } = form
    await api.patch(`/admission-years/${current.value.id}`, {
      year, applyUrl, documents, documentsUrl, address, hours, phone, telegram, dates, faq, lead, stepsTitle, steps, cards,
      contactTitle, contactImage: contactImage?.id ?? null, contactColor, heroImage: heroImage?.id ?? null, heroColor,
    })
    notice.value = `${year} saqlandi`
    await load()  // saqlangaç tahrir yopiladi
  }
  catch (e) { error.value = (e as Error).message }
  finally { saving.value = false }
}

async function createYear() {
  const year = (newYear.value || nextYear.value).trim()
  error.value = ''
  try {
    const r = await api.post<{ doc: Year }>('/admission-years', { year, copyFrom: active.value?.id })
    newYear.value = ''
    notice.value = `${year} qoralama sifatida ochildi (joriy yildan nusxa). Saytda hali körinmaydi.`
    await load(r.doc.id)
  }
  catch (e) { error.value = (e as Error).message }
}

async function activate() {
  if (!current.value) return
  const ok = (await askConfirm(`DIQQAT! «${current.value.year}» faol qilinsinmi?\n\nSaytning hamma joyida (header, menyu, Qabul sahifasi) darhol şu yil körinadi. «${active.value?.year ?? ''}» arxivga ötadi.\n\nFaqat yuqori tashkilotlar qabul parametrlarini rasman tasdiqlaganidan keyin bosing.`))
  if (!ok) return
  try {
    await api.patch(`/admission-years/${current.value.id}`, { status: 'active' })
    notice.value = `${current.value.year} endi faol — saytda körinadi`
    await load(current.value.id)
  }
  catch (e) { error.value = (e as Error).message }
}

async function togglePublic(y: Year) {
  await api.patch(`/admission-years/${y.id}`, { public: !y.public })
  y.public = !y.public
  if (current.value?.id === y.id) form.public = y.public
}

async function remove() {
  if (!current.value || !(await askConfirm(`«${current.value.year}» butunlay öçirilsinmi? Qaytarib bölmaydi.`))) return
  await api.del(`/admission-years/${current.value.id}`)
  selected.value = null
  await load()
}

// Ko'rinish maydonlari (LookField v-model; bo'sh — standart)
const field = <K extends 'heroImage' | 'contactImage' | 'heroColor' | 'contactColor'>(k: K, d: Year[K]) => computed({ get: () => (form[k] ?? d) as Year[K], set: (v: Year[K]) => { form[k] = v } })
const heroImage = field('heroImage', null)
const contactImage = field('contactImage', null)
const heroColor = field('heroColor', '#382b85')
const contactColor = field('contactColor', '#16264f')
// Forma bo'limlari (chapdagi ro'yxat) — o'ngda faqat tanlangani ko'rinadi
const PARTS = ['Asosiy ma’lumot', 'Sahifa boşi', 'Ma’lumot kartalari', 'Kerakli hujjatlar', 'Muhim sanalar', 'Köp söraladigan savollar', 'Qabul komissiyasi kartasi']
const part = ref(1)
const addDate = () => form.dates?.push({ title: {}, period: {}, current: false })
const addFaq = () => form.faq?.push({ question: {}, answer: {} })
const addStep = () => form.steps?.push({ title: {}, text: {} })
const addCard = () => form.cards?.push({ icon: 'info', title: {}, text: {}, cta: {}, url: '' })
function move<T>(list: T[] | undefined, i: number, d: number) {
  if (!list || i + d < 0 || i + d >= list.length) return
  const [x] = list.splice(i, 1)
  list.splice(i + d, 0, x!)
}
</script>

<template>
  <div class="flex flex-col gap-[18px]">
    <div class="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 class="text-[28px] font-bold tracking-tight">Qabul yillari</h1>
        <p class="mt-1.5 max-w-3xl text-[15px] text-muted">Har öquv yili alohida saqlanadi. Yangi yilni oldindan qoralama sifatida tayyorlang — saytda faqat «faol» yil körinadi, eskilari arxivda qoladi.</p>
      </div>
      <a :href="`${SITE_URL}/qabul`" target="_blank" rel="noopener" class="btn-ghost h-[46px]">Saytda köriş ↗</a>
    </div>

    <!-- Ogohlantirish -->
    <div class="flex gap-3 rounded-[16px] border-2 border-[#F3B4BC] bg-[#FDECEE] px-4 py-3.5 text-[14px] leading-relaxed text-[#8E1324]" role="note">
      <Icon name="lock" :size="20" class="mt-0.5 shrink-0" />
      <p><b>Muhim:</b> qabul yilini faqat <b>yuqori tashkilotlar qabul parametrlarini rasman tasdiqlaganidan keyin</b> faol qiling. Faol qilingan yil saytning barça joyida (header «Qabul …» tugmasi, menyu, Qabul sahifasi) <b>darhol</b> körinadi.</p>
    </div>

    <p v-if="error" class="text-sm font-semibold text-[#C5192D]" role="alert">{{ error }}</p>
    <p v-else-if="notice" class="text-sm font-semibold text-[#0B5A43]" role="status">{{ notice }}</p>

    <div class="flex flex-wrap items-start gap-[18px]">
      <!-- Yillar ro'yxati -->
      <section class="card min-w-0 flex-[1_1_300px] px-5 py-[18px] lg:sticky lg:top-[88px] lg:max-h-[calc(100dvh-104px)] lg:overflow-y-auto lg:overscroll-contain">
        <h2 class="text-lg font-bold">Yillar</h2>
        <ul class="mt-3 flex flex-col gap-2">
          <li v-for="y in items" :key="y.id" class="flex items-center gap-2 rounded-[14px] border px-3 py-2.5" :class="selected === y.id ? 'border-2 border-brand-700' : 'border-[#F0EEF6]'">
            <button type="button" class="min-w-0 flex-1 text-left" @click="open(y)">
              <span class="block text-[16px] font-bold tabular-nums">{{ y.year }}</span>
              <span class="mt-1 inline-block rounded-full px-2 py-0.5 text-xs font-semibold" :class="STATUS[y.status].cls">{{ STATUS[y.status].label }}</span>
            </button>
            <button
              v-if="y.status === 'archive'"
              type="button"
              class="grid size-9 shrink-0 place-items-center rounded-full transition-colors"
              :class="y.public ? 'bg-[#DDFBF0] text-[#0B5A43]' : 'bg-[#F1F0F5] text-muted'"
              :title="y.public ? 'Arxiv saytda körinadi — yaşiriş uçun bosing' : 'Arxiv saytda yaşirin — körsatiş uçun bosing'"
              @click="togglePublic(y)"
            >
              <Icon :name="y.public ? 'eye' : 'eyeOff'" :size="17" />
            </button>
          </li>
        </ul>
        <div class="mt-4 rounded-[14px] bg-[#F5F3FE] p-3">
          <label for="ay-new" class="label">Yangi öquv yili</label>
          <div class="flex gap-2">
            <input id="ay-new" v-model="newYear" class="field" :placeholder="nextYear">
            <button type="button" class="btn-primary h-[46px] shrink-0 gap-1.5" @click="createYear"><Icon name="plus" :size="16" /> Oçiş</button>
          </div>
          <p class="mt-1.5 text-xs text-muted">Joriy yildan nusxa olinadi (sanalar, hujjatlar, savol-javob) — qoralama, saytda körinmaydi.</p>
        </div>
        <!-- Tanlangan yilning bo'limlari: bittasi o'ngda ochiladi -->
        <nav v-if="current" class="mt-5" aria-label="Sahifa bölimlari">
          <h2 class="text-lg font-bold">Bölimlar</h2>
          <p class="mt-0.5 text-xs text-muted">Qabul {{ current.year }} sahifasining qismlari — tanlanganini öngda tahrirlang.</p>
          <ol class="mt-3 grid gap-1">
            <li v-for="(t, i) in PARTS" :key="t">
              <button type="button" class="flex w-full items-center gap-2.5 rounded-xl px-3 py-2.5 text-left text-sm font-semibold transition" :class="part === i + 1 ? 'bg-brand-50 text-brand-800' : 'hover:bg-canvas'" :aria-current="part === i + 1 ? 'true' : undefined" @click="part = i + 1">
                <span class="grid size-6 shrink-0 place-items-center rounded-lg text-xs" :class="part === i + 1 ? 'bg-brand-700 text-white' : 'bg-canvas text-muted'">{{ i + 1 }}</span>{{ t }}
              </button>
            </li>
          </ol>
        </nav>
      </section>

      <!-- Tanlangan yil (yilni bosganda oçiladi) -->
      <section v-if="!current" class="flex min-w-0 flex-[3_1_560px] flex-col items-center rounded-[22px] border-2 border-dashed border-field px-6 py-14 text-center">
        <span class="grid size-14 place-items-center rounded-full bg-brand-50 text-brand-700"><Icon name="edit" :size="24" /></span>
        <h2 class="mt-5 text-[20px] font-bold tracking-tight">Tahrirlaş uçun yilni tanlang</h2>
        <p class="mt-2 max-w-md text-[15px] leading-relaxed text-muted">Çapdagi röyxatdan öquv yilini bosing yoki pastdagi «Yangi öquv yili» orqali yangisini oçing.</p>
      </section>
      <form v-else class="card min-w-0 flex-[3_1_560px] px-5 py-[18px]" @submit.prevent="save">
        <EditorBar submit :saving="saving" @close="close">
          <h2 class="text-lg font-bold">Qabul {{ current.year }} <span class="ml-2 rounded-full px-2 py-0.5 align-middle text-xs font-semibold" :class="STATUS[current.status].cls">{{ STATUS[current.status].label }}</span></h2>
          <template #actions>
            <button v-if="current.status !== 'active'" type="button" class="h-9 rounded-full bg-[#C5192D] px-4 text-sm font-bold text-white transition hover:bg-[#A31424]" @click="activate">Faol qiliş</button>
            <button v-if="current.status !== 'active'" type="button" class="btn-ghost h-9! px-3! text-sm! text-[#C5192D]" @click="remove">Öçiriş</button>
          </template>
        </EditorBar>
        <p v-if="current.status === 'archive'" class="mt-2 text-sm text-muted">Arxiv: {{ current.programsCount }} ta yönaliş {{ current.year }} holatida saqlangan. Saytda: {{ current.public ? `/qabul/${current.slug}` : 'yaşirin' }}.</p>

        <section v-show="part === 1" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">1.</span>Asosiy ma’lumot</h3><p class="mt-0.5 text-xs text-muted">Öquv yili va ariza havolasi.</p></div>
          </div>
          <div class="mt-3.5 grid gap-3.5 sm:grid-cols-2">
            <div><label for="ay-year" class="label">Öquv yili</label><input id="ay-year" v-model="form.year" class="field" placeholder="2027/2028"></div>
            <div><label for="ay-apply" class="label">Ariza topşiriş havolasi</label><input id="ay-apply" v-model="form.applyUrl" class="field" placeholder="https://my.uzbmb.uz"></div>
          </div>
        </section>
        <section v-show="part === 2" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">2.</span>Sahifa boşi</h3><p class="mt-0.5 text-xs text-muted">Tepadagi katta blok: «Qabul 2026/2027», matn, fon va öng tomondagi qadamlar.</p></div>
          </div>
          <div class="mt-3.5 grid gap-3.5">
            <I18nFields v-model="form.lead" label="Sarlavha ostidagi matn" textarea :rows="2" layout="rows" id-prefix="ay-lead" />
            <LookField v-model:image="heroImage" v-model:color="heroColor" default-color="#382b85" :presets="['#382b85', '#1f2a6b', '#0b5a43', '#7a1f3d', '#16264f']" id-prefix="ay-hero" />
            <div class="relative isolate overflow-hidden rounded-2xl p-5 text-white" :style="{ backgroundColor: heroColor }" aria-label="Taxminiy körinişi">
              <img :src="form.heroImage?.url || `${SITE_URL}/images/main-building.webp`" alt="" class="absolute inset-0 -z-20 size-full object-cover opacity-35">
              <span class="absolute inset-0 -z-10" :style="{ background: `linear-gradient(120deg, color-mix(in srgb, ${heroColor} 55%, black), color-mix(in srgb, ${heroColor} 86%, transparent))` }" />
              <p class="font-display text-2xl font-semibold">Qabul {{ form.year }}</p>
              <p class="mt-1 line-clamp-2 text-sm text-white/85">{{ form.lead?.uz }}</p>
            </div>
            <I18nFields v-model="form.stepsTitle" label="Qadamlar sarlavhasi (masalan, «Tört qadamda talaba böling»)" layout="rows" id-prefix="ay-st" />
          </div>
          <ol class="mt-3 grid gap-2.5">
            <li v-for="(x, i) in form.steps" :key="i" class="rounded-[14px] border border-[#F0EEF6] p-3">
              <div class="mb-2 flex items-center justify-between gap-2">
                <span class="text-sm font-bold text-muted">{{ i + 1 }}-qadam</span>
                <span class="flex gap-1">
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.steps, i, -1)">↑</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.steps, i, 1)">↓</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs text-[#C5192D]" @click="form.steps?.splice(i, 1)">Öçiriş</button>
                </span>
              </div>
              <div class="grid gap-2.5">
                <I18nFields v-model="x.title" label="Qadam nomi" :id-prefix="`ay-s${i}t`" />
                <I18nFields v-model="x.text" label="Izoh" :id-prefix="`ay-s${i}x`" />
              </div>
            </li>
          </ol>
          <div class="mt-2.5 flex items-center justify-between gap-2"><p v-if="!form.steps?.length" class="text-xs text-muted">Qadam yöq — saytda standart 4 qadam körinadi.</p><button type="button" class="btn-ghost ml-auto h-9 gap-1.5 text-sm" @click="addStep"><Icon name="plus" :size="15" /> Qadam qöşiş</button></div>
        </section>
        <section v-show="part === 3" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">3.</span>Ma’lumot kartalari</h3><p class="mt-0.5 text-xs text-muted">Yönalişlar röyxatidan keyingi kartalar (masalan, «Kontrakt narxlari»). Karta yöq bölsa — bölim saytda körinmaydi.</p></div>
            <button type="button" class="btn-ghost h-9 shrink-0 gap-1.5 text-sm" @click="addCard"><Icon name="plus" :size="15" /> Karta</button>
          </div>
          <ol class="mt-2 grid gap-2.5">
            <li v-for="(c, i) in form.cards" :key="i" class="rounded-[14px] border border-[#F0EEF6] p-3">
              <div class="mb-2 flex items-center justify-between gap-2">
                <span class="text-sm font-bold text-muted">{{ i + 1 }}-karta</span>
                <span class="flex gap-1">
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.cards, i, -1)">↑</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.cards, i, 1)">↓</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs text-[#C5192D]" @click="form.cards?.splice(i, 1)">Öçiriş</button>
                </span>
              </div>
              <div class="grid gap-2.5">
                <div class="grid gap-2.5 sm:grid-cols-2">
                  <div>
                    <label :for="`ay-c${i}i`" class="label">Belgi</label>
                    <select :id="`ay-c${i}i`" v-model="c.icon" class="field">
                      <option v-for="ic in CARD_ICONS" :key="ic.key" :value="ic.key">{{ ic.label }}</option>
                    </select>
                  </div>
                  <div><label :for="`ay-c${i}u`" class="label">Havola</label><input :id="`ay-c${i}u`" v-model="c.url" class="field" placeholder="/tolov-kontrakt-miqdori yoki https://…"></div>
                </div>
                <I18nFields v-model="c.title" label="Sarlavha" :id-prefix="`ay-c${i}t`" />
                <I18nFields v-model="c.text" label="Matn" textarea :rows="2" :id-prefix="`ay-c${i}x`" />
                <I18nFields v-model="c.cta" label="Tugma matni" :id-prefix="`ay-c${i}b`" />
              </div>
            </li>
          </ol>
        </section>
        <section v-show="part === 4" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">4.</span>Kerakli hujjatlar</h3><p class="mt-0.5 text-xs text-muted">Har qatorda bitta hujjat.</p></div>
          </div>
          <div class="mt-3.5 grid gap-3.5">
            <I18nFields v-model="form.documents" label="Hujjatlar" textarea :rows="4" layout="rows" id-prefix="ay-docs" />
            <div><label for="ay-docurl" class="label">Töliq röyxat havolasi</label><input id="ay-docurl" v-model="form.documentsUrl" class="field"></div>
          </div>
        </section>
        <section v-show="part === 5" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">5.</span>Muhim sanalar</h3><p class="mt-0.5 text-xs text-muted">Qabul bosqiçlari va muddatlari.</p></div>
            <button type="button" class="btn-ghost h-9 shrink-0 gap-1.5 text-sm" @click="addDate"><Icon name="plus" :size="15" /> Bosqiç</button>
          </div>
          <ol class="mt-2 grid gap-2.5">
            <li v-for="(d, i) in form.dates" :key="i" class="rounded-[14px] border border-[#F0EEF6] p-3">
              <div class="mb-2 flex items-center justify-between gap-2">
                <span class="text-sm font-bold text-muted">{{ i + 1 }}-bosqiç</span>
                <span class="flex gap-1">
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.dates, i, -1)">↑</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.dates, i, 1)">↓</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs text-[#C5192D]" @click="form.dates?.splice(i, 1)">Öçiriş</button>
                </span>
              </div>
              <div class="grid gap-2.5">
                <I18nFields v-model="d.title" label="Bosqiç nomi" :id-prefix="`ay-d${i}t`" />
                <I18nFields v-model="d.period" label="Muddat" :id-prefix="`ay-d${i}p`" />
                <ToggleSwitch v-model="d.current" label="Hozirgi bosqiç (saytda ajratib körsatiladi)" />
              </div>
            </li>
          </ol>
        </section>
        <section v-show="part === 6" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">6.</span>Köp söraladigan savollar</h3><p class="mt-0.5 text-xs text-muted">Savol va javoblar.</p></div>
            <button type="button" class="btn-ghost h-9 shrink-0 gap-1.5 text-sm" @click="addFaq"><Icon name="plus" :size="15" /> Savol</button>
          </div>
          <ol class="mt-2 grid gap-2.5">
            <li v-for="(x, i) in form.faq" :key="i" class="rounded-[14px] border border-[#F0EEF6] p-3">
              <div class="mb-2 flex items-center justify-between gap-2">
                <span class="text-sm font-bold text-muted">{{ i + 1 }}-savol</span>
                <span class="flex gap-1">
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.faq, i, -1)">↑</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs" @click="move(form.faq, i, 1)">↓</button>
                  <button type="button" class="btn-ghost h-8 px-2 text-xs text-[#C5192D]" @click="form.faq?.splice(i, 1)">Öçiriş</button>
                </span>
              </div>
              <div class="grid gap-2.5">
                <I18nFields v-model="x.question" label="Savol" :id-prefix="`ay-f${i}q`" />
                <I18nFields v-model="x.answer" label="Javob" textarea :rows="3" :id-prefix="`ay-f${i}a`" />
              </div>
            </li>
          </ol>
        </section>
        <section v-show="part === 7" class="mt-4 rounded-2xl border border-line p-4 sm:p-5">
          <div class="flex items-start justify-between gap-3">
            <div><h3 class="text-base font-bold"><span class="mr-1.5 text-muted">7.</span>Qabul komissiyasi kartasi</h3><p class="mt-0.5 text-xs text-muted">Sahifa pastidagi karta: sarlavha, manzil, aloqa, fon rasmi va rangi.</p></div>
          </div>
          <div class="mt-3.5 grid gap-3.5">
            <I18nFields v-model="form.contactTitle" label="Sarlavha (böş — «Qabul komissiyasi»)" layout="rows" id-prefix="ay-ctitle" />
            <I18nFields v-model="form.address" label="Manzil" layout="rows" id-prefix="ay-addr" />
            <I18nFields v-model="form.hours" label="Iş vaqti" layout="rows" id-prefix="ay-hours" />
            <div class="grid gap-3.5 sm:grid-cols-2">
              <div><label for="ay-phone" class="label">Telefon</label><input id="ay-phone" v-model="form.phone" class="field"></div>
              <div><label for="ay-tg" class="label">Telegram</label><input id="ay-tg" v-model="form.telegram" class="field"></div>
            </div>
            <LookField v-model:image="contactImage" v-model:color="contactColor" default-color="#16264f" :presets="['#16264f', '#3d8ee6', '#1258c8', '#0b5a43', '#5b4bc4', '#c5192d']" id-prefix="ay-contact" />
            <div class="relative isolate overflow-hidden rounded-2xl p-5 text-white" :style="{ backgroundColor: contactColor }" aria-label="Taxminiy körinişi">
              <img :src="form.contactImage?.url || `${SITE_URL}/images/admission-building.webp`" alt="" class="absolute inset-0 -z-20 size-full object-cover">
              <span class="absolute inset-0 -z-10" :style="{ background: `linear-gradient(90deg, color-mix(in srgb, ${contactColor} 82%, transparent), color-mix(in srgb, ${contactColor} 12%, transparent) 50%, color-mix(in srgb, ${contactColor} 62%, transparent))` }" />
              <p class="font-display text-2xl font-semibold">{{ form.contactTitle?.uz || 'Qabul komissiyasi' }}</p>
              <p class="mt-1 text-sm text-white/90">{{ form.address?.uz }} · {{ form.hours?.uz }}</p>
            </div>
          </div>
        </section>
        <p class="mt-5 text-xs text-muted">Yönalişlar HEMIS'dan keladi — saytda körinadiganlarini «Qabul yönalişlari» bölimida belgilang. Yil arxivga ötganda ular şu yil uçun saqlab qolinadi.</p>
      </form>
    </div>
  </div>
</template>
