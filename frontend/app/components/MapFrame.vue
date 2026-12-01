<script setup lang="ts">
// Xarita (iframe). Sahifa aylantirilganda xarita g'ildirak/barmoqni «ushlab» qolmasin: ustida shaffof qatlam turadi —
// bir marta bosilgach xaritani surish/kattalashtirish mumkin; kursor chiqib ketsa yana qulflanadi.
//
// Yandex vidjeti og'ir (~6 s, ko'p skript). `loading="lazy"` yetmaydi: iframe'ni Vue brauzerda yaratganda `src` avval
// qo'yiladi va yuklash darrov boshlanadi (o'lchov 2026-12-01: bosh sahifada xarita ekrandan 6700 px pastda bo'lsa ham
// 0.3 s da yuklana boshlab, sahifa yuklanishi bilan raqobatlashardi). Shuning uchun `src` faqat xarita ekranga
// yaqinlashganda (400 px oldin) beriladi. IntersectionObserver bo'lmagan eski brauzerda — darrov.
const props = defineProps<{ src: string; title: string }>()

const { t } = useI18n()
const active = ref(false)
const root = ref<HTMLElement | null>(null)
const near = ref(false)
// Xarita yuklanganda — ota komponent yuklanish ekranini yopishi uchun
const emit = defineEmits<{ loaded: [] }>()

let observer: IntersectionObserver | undefined
onMounted(() => {
  if (!('IntersectionObserver' in window) || !root.value) {
    near.value = true
    return
  }
  observer = new IntersectionObserver((entries) => {
    if (entries.some(e => e.isIntersecting)) {
      near.value = true
      observer?.disconnect()
    }
  }, { rootMargin: '400px 0px' })
  observer.observe(root.value)
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <div ref="root" class="absolute inset-0" @mouseleave="active = false">
    <iframe
      v-if="near"
      loading="lazy"
      :src="props.src"
      referrerpolicy="no-referrer-when-downgrade"
      :title="title"
      class="absolute inset-0 size-full border-0"
      :class="!active && 'pointer-events-none'"
      @load="emit('loaded')"
    />
    <button
      v-if="!active"
      type="button"
      class="group/map absolute inset-0 grid cursor-pointer place-items-center"
      :aria-label="t('map.activate')"
      @click="active = true"
    >
      <span class="pointer-events-none translate-y-1 rounded-full bg-ink/80 px-4 py-2 text-sm font-semibold text-white opacity-0 shadow-lg transition duration-200 group-hover/map:translate-y-0 group-hover/map:opacity-100 group-focus-visible/map:translate-y-0 group-focus-visible/map:opacity-100">
        {{ t('map.activate') }}
      </span>
    </button>
  </div>
</template>
