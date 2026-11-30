<script setup lang="ts">
import type { MenuGroup } from '#shared/types/api'

const { t } = useI18n()
const localePath = useLocalePath()
const route = useRoute()
const router = useRouter()

// Bosh sahifada turib logo / universitet nomi bosilsa — sahifa boshiga (silliq; «harakatni kamaytirish» yoqilgan bo'lsa — darhol, CSS scroll-behavior)
function toTop(e: MouseEvent) {
  if (route.path !== localePath('/') || e.ctrlKey || e.metaKey || e.shiftKey) return
  e.preventDefault()
  window.scrollTo({ top: 0 })
}
const { data: site } = await useSiteData()

const groups = computed<MenuGroup[]>(() => site.value?.menu ?? [])
const socials = computed(() => sortSocials(site.value?.socials ?? []))

// ── Ochiq menyu: bo'lim id'si, 'more' ("⋯") yoki null ─────────────────────
const open = ref<string | null>(null)
const mobileOpen = ref(false)
const scrolled = ref(false)
let closeTimer: ReturnType<typeof setTimeout> | undefined

function show(key: string) {
  clearTimeout(closeTimer)
  open.value = key
}
function scheduleClose() {
  clearTimeout(closeTimer)
  closeTimer = setTimeout(() => (open.value = null), 140)
}
function toggle(key: string) {
  clearTimeout(closeTimer)
  open.value = open.value === key ? null : key
}

// 4 tagacha havolali bo'lim — kichik ochiluvchi ro'yxat, kattasi — to'liq mega-panel
const isSmall = (g: MenuGroup) => g.links.length <= 4 && !g.links.some(l => l.sdg)
const activeMega = computed(() => {
  const g = groups.value.find(g => g.id === open.value)
  return g && !g.url && !isSmall(g) ? g : undefined
})

// ── "Priority+" navigatsiya: sig'maganlari "⋯" ichiga o'tadi ─────────────
const navEl = ref<HTMLElement>()
const measureEl = ref<HTMLElement>()
const visibleCount = ref(Number.POSITIVE_INFINITY)
const GAP = 2
const MORE_WIDTH = 48

const visibleGroups = computed(() => groups.value.slice(0, visibleCount.value))
const hiddenGroups = computed(() => groups.value.slice(visibleCount.value))

function measure() {
  const nav = navEl.value
  const ruler = measureEl.value
  if (!nav || !ruler) return
  const available = nav.clientWidth
  const widths = Array.from(ruler.children, el => (el as HTMLElement).offsetWidth)
  const total = widths.reduce((sum, w) => sum + w + GAP, 0)
  if (total <= available) {
    visibleCount.value = widths.length
    return
  }
  let used = MORE_WIDTH
  let count = 0
  for (const w of widths) {
    if (used + w + GAP > available) break
    used += w + GAP
    count++
  }
  visibleCount.value = count
}

let resizeObserver: ResizeObserver | undefined

// ── Fasl belgisi: keng ekranda menyu konteyneridan taşqarida (çap çetda), lekin faqat haqiqatan sig'sa ───────
// «Köriniş»da şrift kattalaşsa (A+) konteyner kengayadi va çap çetdagi bo'ş joy torayadi — ekran kengligi
// özgarmagani uçun CSS breakpoint buni sezmaydi; şuning uçun ölçab tanlanadi. 'auto' — SSR/ilk holat (CSS 2xl qoidalari).
const seasonRow = ref<HTMLElement>()
const seasonWrap = ref<HTMLElement>()
const seasonPlace = ref<'auto' | 'out' | 'in'>('auto')
const SEASON_EDGE = 24 // left-6
const SEASON_GAP = 16 // menyudan kamida şunça uzoq
// CSS bilan bir xil çegara (min-[1680px]): server bergan joy bilan ölçov natijasi mos — yuklanganda menyu siljimaydi
const SEASON_OUT_MIN = 1680

function placeSeason() {
  const row = seasonRow.value
  const btn = seasonWrap.value?.firstElementChild as HTMLElement | null | undefined
  if (!row || !btn) return
  if (window.innerWidth < SEASON_OUT_MIN) { seasonPlace.value = 'in'; return }
  const contentLeft = row.getBoundingClientRect().left + Number.parseFloat(getComputedStyle(row).paddingLeft)
  seasonPlace.value = contentLeft >= SEASON_EDGE + btn.offsetWidth + SEASON_GAP ? 'out' : 'in'
}
// «Köriniş»da şrift qadami özgarsa — darhol qayta tanlanadi (ResizeObserver'ga bog'liq emas), so'ng menyu ham qayta ölçanadi
const a11y = useA11y()
watch(() => a11y.step.value, () => nextTick(() => {
  placeSeason()
  placeA11y()
  nextTick(measure)
}))
// «Maxsus imkoniyatlar» belgisi — pastki qatorda aynan «Qabul» tugmasi tagida: kiriş (profil) tugmasi bilan adaştirilmasin
const a11yWrap = ref<{ $el: HTMLElement }>()
const a11yShift = ref(0)
function placeA11y() {
  const anchor = document.querySelector<HTMLElement>('header [data-a11y-anchor]')
  const btn = a11yWrap.value?.$el as HTMLElement | undefined
  const row = seasonRow.value
  if (!anchor || !btn || !row || !anchor.offsetWidth) { a11yShift.value = 0; return }
  const l = anchor.getBoundingClientRect()
  const rowRight = row.getBoundingClientRect().right - Number.parseFloat(getComputedStyle(row).paddingRight)
  a11yShift.value = Math.max(0, Math.round(rowRight - (l.left + l.width / 2) - btn.offsetWidth / 2))
}
function onResize() {
  placeSeason()
  placeA11y()
}

function onScroll() {
  scrolled.value = window.scrollY > 8
}
function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    open.value = null
    mobileOpen.value = false
  }
}

onMounted(() => {
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })
  window.addEventListener('resize', onResize, { passive: true })
  window.addEventListener('keydown', onKeydown)
  resizeObserver = new ResizeObserver(() => {
    placeSeason()
    placeA11y()
    measure()
  })
  if (navEl.value) resizeObserver.observe(navEl.value)
  // Fasl belgisi: konteyner (şrift / oyna) va tugmaning öz kengligi özgarsa — joyi qayta tanlanadi
  if (seasonRow.value) resizeObserver.observe(seasonRow.value)
  if (seasonWrap.value?.firstElementChild) resizeObserver.observe(seasonWrap.value.firstElementChild)
  placeSeason()
  placeA11y()
  // Shrift kattalashtirilganda (A+) o'lchamlar o'zgaradi — o'lchagich ham kuzatiladi
  if (measureEl.value) resizeObserver.observe(measureEl.value)
  measure()
  document.fonts?.ready.then(measure)
})

onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  window.removeEventListener('resize', onResize)
  window.removeEventListener('keydown', onKeydown)
  resizeObserver?.disconnect()
  document.documentElement.style.overflow = ''
})

// Til almashganda sarlavhalar uzunligi o'zgaradi
watch(groups, () => nextTick(measure))

watch(() => route.fullPath, () => {
  open.value = null
  mobileOpen.value = false
})

watch(mobileOpen, (value) => {
  document.documentElement.style.overflow = value ? 'hidden' : ''
})

const query = ref('')
// Boshqa sahifaga o'tilganda sarlavhadagi qidiruv maydoni tozalanadi (natijalar sahifasida so'rov o'z maydonida turadi)
watch(() => route.path, () => (query.value = ''))
function submitSearch() {
  const q = query.value.trim()
  router.push({ path: localePath('/search'), query: q ? { q } : undefined })
}

const navItem = 'inline-flex h-10 items-center gap-1 whitespace-nowrap rounded-full px-3.5 text-[15px] font-medium text-ink/85 transition-colors hover:bg-brand-50 hover:text-ink'

// Joriy sahifa qaysi bölimga tegişli — menyu yozuvi ostida ingiçka çiziq (main.css → .nav-current)
const EXTRA: Record<string, string[]> = { news: ['/news', '/events', '/announcements'] }
const here = computed(() => route.path.replace(/^\/(ru|en|zh)(?=\/|$)/, '').replace(/\/+$/, '') || '/')
const under = (url?: string | null) => {
  if (!url || /^https?:/i.test(url)) return false
  const u = url.split(/[?#]/)[0]!.replace(/\/+$/, '')
  return !!u && u !== '/' && (here.value === u || here.value.startsWith(`${u}/`))
}
const isCurrent = (g: MenuGroup) => under(g.url) || under(g.overview) || g.links.some(l => under(l.url)) || (EXTRA[g.id] ?? []).some(under)
const currentHidden = computed(() => hiddenGroups.value.some(isCurrent))
</script>

<template>
  <!-- Mega-menyu ochiq bo'lsa header'da backdrop-blur yo'q: ichma-ich blur ishlamaydi, menyuning shisha foni sahifani xiralashtirishi uchun -->
  <header
    data-site-header
    class="sticky top-0 z-50 border-b transition-[background-color,box-shadow,border-color] duration-300"
    :class="open
      ? 'border-line bg-paper shadow-[0_10px_30px_-18px_rgba(19,17,47,0.35)]'
      : scrolled || mobileOpen
        ? 'border-line bg-paper/95 shadow-[0_10px_30px_-18px_rgba(19,17,47,0.35)] backdrop-blur-md'
        : 'border-transparent bg-paper'"
    @mouseleave="scheduleClose"
  >
    <!-- Qishki bezak: qor parchalari menyu yozuvlari va ikonkalar ustiga qo'nadi (faqat qishda, brauzerda) -->
    <HeaderSnow />
    <!-- 1-qator: logo, qidiruv, amallar -->
    <div class="mx-auto flex h-[72px] max-w-7xl items-center gap-2 px-3 min-[380px]:px-4 sm:gap-4 sm:px-6 lg:px-8" @mouseenter="scheduleClose">
      <NuxtLink :to="localePath('/')" class="flex shrink-0 items-center gap-3" :aria-label="t('university.name')" @click="toTop">
        <BrandMark class="size-10 min-[380px]:size-12" />
        <!-- Juda tor telefonda (<380px) qisqa nom yashiriladi — o'ngdagi tugmalar sig'ishi uchun (logo qoladi) -->
        <span class="hidden text-[15px] font-semibold text-ink min-[380px]:inline sm:hidden">{{ t('university.short') }}</span>
        <span class="hidden leading-tight sm:block">
          <!-- Sayt nomi — bitta butun nom: ikkala qator bir xil, qalin -->
          <span class="block text-[15px] font-semibold text-ink">{{ t('university.line1') }}</span>
          <span class="block text-[15px] font-semibold text-ink">{{ t('university.line2') }}</span>
        </span>
      </NuxtLink>

      <form role="search" class="mx-auto hidden w-full max-w-sm xl:block" @submit.prevent="submitSearch">
        <label for="header-search" class="sr-only">{{ t('hero.searchLabel') }}</label>
        <div class="flex h-11 items-center gap-2 rounded-full border border-line bg-white px-4 transition focus-within:border-brand-300 focus-within:ring-4 focus-within:ring-brand-100">
          <!-- Ikonka — qidirish tugmasi (bosilsa so'rov yuboriladi) -->
          <button type="submit" class="grid shrink-0 cursor-pointer place-items-center text-muted transition-colors hover:text-brand-800" :aria-label="t('nav.search')">
            <Icon name="lucide:search" class="size-4" />
          </button>
          <input
            id="header-search"
            v-model="query"
            type="search"
            autocomplete="off"
            :placeholder="t('nav.searchPlaceholder')"
            class="min-w-0 flex-1 bg-transparent text-sm text-ink outline-none placeholder:text-muted/80 focus-visible:outline-none"
          >
        </div>
      </form>

      <div class="ml-auto flex items-center gap-0.5 sm:gap-1.5 xl:ml-0">
        <!-- «Filologiya masalalari» ilmiy jurnali (eski saytda chap paneldagi «FM» belgisi) -->
        <a
          :href="JOURNAL.url"
          target="_blank"
          rel="noopener"
          class="group relative mr-1 hidden h-11 shrink-0 items-center rounded-xl px-1.5 md:inline-flex"
          :aria-label="t('journal.name')"
        >
          <img :src="JOURNAL.logo" alt="" width="150" height="91" loading="eager" class="h-9 w-auto transition-transform duration-200 group-hover:scale-105">
          <span
            aria-hidden="true"
            class="pointer-events-none absolute top-full left-1/2 z-10 mt-2 -translate-x-1/2 -translate-y-1 rounded-lg bg-ink px-2.5 py-1 text-xs font-semibold whitespace-nowrap text-white opacity-0 shadow-lg transition duration-200 group-hover:translate-y-0 group-hover:opacity-100 group-focus-visible:translate-y-0 group-focus-visible:opacity-100"
          >{{ t('journal.name') }}</span>
        </a>
        <LangSwitcher />
        <NuxtLink
          :to="localePath('/search')"
          class="grid size-10 place-items-center rounded-full text-ink transition-colors hover:bg-brand-50 xl:hidden"
          :aria-label="t('nav.search')"
        >
          <Icon name="lucide:search" class="size-5" />
        </NuxtLink>
        <NuxtLink
          :to="localePath(ADMISSION_PATH)"
          data-a11y-anchor
          class="hidden items-center gap-1.5 rounded-full bg-accent-400 px-5 py-2.5 text-sm font-semibold whitespace-nowrap text-ink transition-colors hover:bg-accent-300 sm:inline-flex"
        >
          {{ t('nav.admission', { year: admissionYear(site).short }) }}
          <Icon name="lucide:arrow-up-right" class="size-4" />
        </NuxtLink>
        <!-- Bildirishnomalar: faqat kabinetga kirgan xodimga (mehmonda chiqmaydi) -->
        <ClientOnly><CabinetNotificationBell /></ClientOnly>
        <LoginMenu />
        <button
          type="button"
          class="grid size-10 place-items-center rounded-full text-ink transition-colors hover:bg-brand-50 md:hidden"
          :aria-expanded="mobileOpen"
          aria-controls="mobile-menu"
          :aria-label="mobileOpen ? t('nav.close') : t('nav.menu')"
          @click="mobileOpen = !mobileOpen"
        >
          <Icon :name="mobileOpen ? 'lucide:x' : 'lucide:menu'" class="size-6" />
        </button>
      </div>
    </div>

    <!-- 2-qator: asosiy menyu (planshet va kompyuter) -->
    <div class="relative hidden border-t border-line/70 md:block">
      <div ref="seasonRow" class="mx-auto flex h-14 max-w-7xl items-center overflow-x-clip px-4 sm:px-6 lg:px-8">
        <!-- Joriy fasl belgisi: keng ekranda (≥1680px) menyu qatorining chap chetida (menyudan tashqarida); torroqda — menyu qatori ostida,
             chap burchakda (menyu joyini egallamaydi, «Aloqa» gacha hamma band sig'adi) -->
        <div
          ref="seasonWrap"
          class="shrink-0 transition duration-200"
          :style="scrolled ? { opacity: 0, pointerEvents: 'none', transform: 'translateY(-6px)' } : undefined"
          :inert="scrolled || undefined"
          :class="{
            'absolute top-full left-6 z-10 mt-3 min-[1680px]:top-1/2 min-[1680px]:left-6 min-[1680px]:mt-0 min-[1680px]:-translate-y-1/2': seasonPlace === 'auto',
            'absolute top-1/2 left-6 -translate-y-1/2': seasonPlace === 'out',
            'absolute top-full left-6 z-10 mt-3': seasonPlace === 'in',
          }"
        >
          <SeasonButton />
        </div>
        <nav ref="navEl" class="relative min-w-0 flex-1" :aria-label="t('nav.menu')">
          <!-- O'lchagich: hamma bo'limlar ko'rinmas holda — qaysilari sig'ishini hisoblash uchun -->
          <ul ref="measureEl" aria-hidden="true" class="pointer-events-none invisible absolute top-0 left-0 flex gap-0.5">
            <li v-for="group in groups" :key="group.id">
              <span :class="navItem">{{ group.title }}<span v-if="!group.url" class="inline-block size-4" /></span>
            </li>
          </ul>

          <ul class="flex items-center gap-0.5">
            <li
              v-for="(group, i) in visibleGroups"
              :key="group.id"
              class="relative"
              @mouseenter="group.url ? scheduleClose() : show(group.id)"
            >
              <NuxtLink v-if="group.url" :to="localePath(group.url)" :class="[navItem, isCurrent(group) && 'nav-current']">{{ group.title }}</NuxtLink>
              <button
                v-else
                type="button"
                :class="[navItem, open === group.id && 'bg-brand-50 text-ink', isCurrent(group) && 'nav-current']"
                :aria-expanded="open === group.id"
                aria-haspopup="true"
                @click="toggle(group.id)"
              >
                {{ group.title }}
                <Icon name="lucide:chevron-down" class="size-4 opacity-60 transition-transform duration-200" :class="open === group.id && 'rotate-180'" />
              </button>

              <!-- Kichik bo'limlar (Ta'lim yo'nalishlari, Video) uchun ixcham ro'yxat -->
              <Transition
                enter-active-class="transition duration-150 ease-out"
                enter-from-class="opacity-0 -translate-y-1"
                leave-active-class="transition duration-100 ease-in"
                leave-to-class="opacity-0 -translate-y-1"
              >
                <div
                  v-if="open === group.id && !group.url && isSmall(group)"
                  class="absolute top-full z-10 mt-2 w-80 rounded-2xl border border-white/70 bg-paper/60 p-2 shadow-[0_24px_48px_-20px_rgba(19,17,47,0.4)] backdrop-blur-xl backdrop-saturate-[1.8]"
                  :class="i > visibleGroups.length / 2 ? 'right-0' : 'left-0'"
                >
                  <NuxtLink
                    v-if="group.overview"
                    :to="localePath(group.overview)"
                    class="group/ov flex items-center justify-between rounded-xl px-3 pt-2.5 pb-1 font-display text-lg font-semibold text-ink transition-colors hover:text-brand-700"
                    :title="t('nav.overview')"
                  >
                    <span class="flex-1">{{ group.title }}</span>
                    <Icon name="lucide:arrow-right" class="size-4 text-brand-600 transition-transform group-hover/ov:translate-x-1" />
                  </NuxtLink>
                  <p v-if="group.description" class="px-3 pt-2 pb-1 text-xs leading-relaxed text-muted">{{ group.description }}</p>
                  <NavMenuLink
                    v-for="link in group.links"
                    :key="link.url"
                    :link="link"
                    class="group/link flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium text-ink transition-colors hover:bg-brand-50"
                  >
                    <NavLinkIcon :icon="link.icon" :group="group.id" />
                    <span class="flex-1">{{ link.title }}</span>
                    <Icon name="lucide:arrow-right" class="size-4 text-brand-600 opacity-0 transition-opacity group-hover/link:opacity-100" />
                  </NavMenuLink>
                </div>
              </Transition>
            </li>

            <!-- "⋯" — sig'magan bo'limlar -->
            <li v-if="hiddenGroups.length" @mouseenter="show('more')">
              <button
                type="button"
                class="grid size-10 place-items-center rounded-full transition-colors"
                :class="[open === 'more' ? 'bg-ink text-white' : 'bg-brand-50 text-ink hover:bg-brand-100', currentHidden && 'nav-current']"
                :aria-expanded="open === 'more'"
                aria-haspopup="true"
                :aria-label="`${t('nav.more')}: ${hiddenGroups.map(g => g.title).join(', ')}`"
                :title="t('nav.more')"
                @click="toggle('more')"
              >
                <Icon name="lucide:ellipsis" class="size-5" />
              </button>
            </li>
          </ul>
        </nav>

        <!-- Maxsus imkoniyatlar (shrift, kontrast) — ko'rishi zaif foydalanuvchilar oson topishi uchun menyu qatorida -->
        <A11yControls ref="a11yWrap" variant="nav" class="ml-4 shrink-0" :style="{ marginRight: `${a11yShift}px` }" />
      </div>
    </div>

    <!-- Mega-panel (katta bo'limlar) -->
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 -translate-y-1"
      leave-active-class="transition duration-150 ease-in"
      leave-to-class="opacity-0 -translate-y-1"
    >
      <div
        v-if="activeMega"
        class="absolute inset-x-0 top-full hidden max-h-[calc(100dvh-10rem)] overflow-y-auto border-t border-white/60 bg-paper/60 shadow-[0_30px_60px_-30px_rgba(19,17,47,0.35)] backdrop-blur-xl backdrop-saturate-[1.8] md:block"
        @mouseenter="activeMega && show(activeMega.id)"
      >
        <NavMegaPanel :group="activeMega" />
      </div>
    </Transition>

    <!-- "⋯" paneli -->
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 -translate-y-1"
      leave-active-class="transition duration-150 ease-in"
      leave-to-class="opacity-0 -translate-y-1"
    >
      <div
        v-if="open === 'more' && hiddenGroups.length"
        class="absolute inset-x-0 top-full hidden max-h-[calc(100dvh-10rem)] overflow-y-auto border-t border-white/60 bg-paper/60 shadow-[0_30px_60px_-30px_rgba(19,17,47,0.35)] backdrop-blur-xl backdrop-saturate-[1.8] md:block"
        @mouseenter="show('more')"
      >
        <NavMorePanel :groups="hiddenGroups" />
      </div>
    </Transition>

    <!-- Mobil menyu -->
    <Transition
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0"
      leave-active-class="transition duration-150 ease-in"
      leave-to-class="opacity-0"
    >
      <div
        v-if="mobileOpen"
        id="mobile-menu"
        class="absolute inset-x-0 top-full h-[calc(100dvh-4.5rem)] overflow-y-auto border-t border-line bg-paper md:hidden"
      >
        <nav class="mx-auto max-w-7xl px-4 pt-2 pb-10 sm:px-6" :aria-label="t('nav.menu')">
          <template v-for="group in groups" :key="group.id">
            <NuxtLink
              v-if="group.url"
              :to="localePath(group.url)"
              class="flex items-center gap-3 border-b border-line py-4 text-lg font-semibold text-ink"
            >
              <NavGroupIcon :id="group.id" class="size-5 text-brand-600" />
              {{ group.title }}
            </NuxtLink>
            <details v-else class="group border-b border-line">
              <summary class="flex cursor-pointer list-none items-center gap-3 py-4 text-lg font-semibold text-ink [&::-webkit-details-marker]:hidden">
                <NavGroupIcon :id="group.id" class="size-5 text-brand-600" />
                <span class="flex-1">{{ group.title }}</span>
                <span class="text-xs font-medium text-muted">{{ group.links.length }}</span>
                <Icon name="lucide:chevron-down" class="size-5 text-muted transition-transform group-open:rotate-180" />
              </summary>
              <NuxtLink
                v-if="group.overview"
                :to="localePath(group.overview)"
                class="mb-3 flex items-center justify-between rounded-2xl bg-brand-50 px-4 py-3 text-[15px] font-semibold text-brand-800"
              >
                {{ t('nav.overview') }}
                <Icon name="lucide:arrow-right" class="size-4" />
              </NuxtLink>
              <NavSdgGrid v-if="group.links.some(l => l.sdg)" :links="group.links" compact class="pb-5" />
              <ul v-else class="grid gap-0.5 pb-4 sm:grid-cols-2">
                <li v-for="link in group.links" :key="link.url">
                  <NavMenuLink
                    :link="link"
                    class="group/link flex items-center gap-3 rounded-xl px-2 py-2.5 text-[15px] hover:bg-brand-50"
                    :class="link.highlight ? 'font-semibold text-brand-800' : 'font-medium text-ink/85'"
                  >
                    <NavLinkIcon v-if="link.icon" :icon="link.icon" small />
                    <span v-else class="size-1.5 shrink-0 rounded-full" :class="link.highlight ? 'bg-accent-500' : 'bg-brand-300'" />
                    <span class="flex-1">{{ link.title }}</span>
                    <span v-if="link.file" class="rounded bg-red-50 px-1.5 py-0.5 text-[10px] font-bold text-red-700 uppercase">{{ link.file }}</span>
                  </NavMenuLink>
                </li>
              </ul>
            </details>
          </template>

          <NuxtLink
            :to="localePath(ADMISSION_PATH)"
            class="mt-6 flex items-center justify-center gap-2 rounded-full bg-accent-400 px-5 py-3.5 font-semibold text-ink"
          >
            {{ t('nav.admission', { year: admissionYear(site).short }) }}
            <Icon name="lucide:arrow-up-right" class="size-4" />
          </NuxtLink>

          <!-- Telefonda chap panel o'rniga: jurnal, ijtimoiy tarmoqlar va o'quv binolari -->
          <a :href="JOURNAL.url" target="_blank" rel="noopener" class="mt-4 flex items-center gap-3 rounded-2xl border border-line bg-white p-3 text-ink">
            <img :src="JOURNAL.logo" alt="" width="150" height="91" loading="lazy" class="h-10 w-auto">
            <span class="flex-1 text-[15px] font-semibold">{{ t('journal.name') }}</span>
            <Icon name="lucide:arrow-up-right" class="text-base text-muted" />
          </a>
          <ul class="mt-4 flex flex-wrap gap-2" :aria-label="t('social.title')">
            <li v-for="s in socials" :key="s.network">
              <a :href="s.url" target="_blank" rel="noopener" class="grid size-11 place-items-center rounded-2xl text-white" :class="siteNetworks[s.network].fill" :aria-label="siteNetworks[s.network].label">
                <Icon :name="siteNetworks[s.network].icon" class="text-[1.2rem]" />
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </Transition>
  </header>
</template>
