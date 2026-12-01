<script setup lang="ts">
// Ma'lumot bo'limlari (qolib): fakultet/kafedraning HEMIS'da yo'q ma'lumoti. Qolib (nomi, tartibi, maslahat) — backend
// `apps/structure/info.py`; bu yerda faqat to'ldiriladi. Ixcham: bitta bo'lim ochiq, tillar — tab, to'ldirilgan til belgilanadi.
// O'z bo'limi (qolibda yo'q mavzu) qo'shiladi: nomi (özbekça majburiy) + matn. Bo'sh bo'lim saytda chiqmaydi.
import { computed, ref } from 'vue'

import RichEditor from '@/components/RichEditor.vue'
import { LANGS, type Lang } from '@/lib/constants'
import type { I18n } from '@/lib/api'
import { askConfirm } from '@/lib/confirm'

export type InfoSection = { key: string; custom: boolean; title: I18n; hint?: string; html: I18n }

const props = defineProps<{ modelValue: InfoSection[]; owner: string; note?: string }>()
const emit = defineEmits<{ 'update:modelValue': [InfoSection[]] }>()

const open = ref<string | null>(null)
const lang = ref<Lang>('uz')

const plain = (h?: string | null) => (h ?? '').replace(/<[^>]+>|&nbsp;|\s/g, '')
const filled = (s: InfoSection, l: Lang) => !!plain(s.html[l])
const filledCount = computed(() => props.modelValue.filter(s => filled(s, 'uz')).length)

function patch(key: string, change: Partial<InfoSection>) {
  emit('update:modelValue', props.modelValue.map(s => (s.key === key ? { ...s, ...change } : s)))
}
function setHtml(s: InfoSection, value: string) {
  patch(s.key, { html: { ...s.html, [lang.value]: value || null } })
}
function setTitle(s: InfoSection, l: Lang, value: string) {
  patch(s.key, { title: { ...s.title, [l]: value || null } })
}
function toggle(key: string) {
  open.value = open.value === key ? null : key
}
function addCustom() {
  const n = Math.max(0, ...props.modelValue.filter(s => s.custom).map(s => Number(s.key.split('-')[1]) || 0)) + 1
  const key = `custom-${n}`
  emit('update:modelValue', [...props.modelValue, { key, custom: true, title: {}, html: {} }])
  open.value = key
  lang.value = 'uz'
}
async function remove(s: InfoSection) {
  if (plain(s.html.uz) && !(await askConfirm(`«${s.title.uz || 'Bölim'}» bölimi öçirilsinmi?`))) return
  emit('update:modelValue', props.modelValue.filter(x => x.key !== s.key))
  if (open.value === s.key) open.value = null
}
</script>

<template>
  <div class="flex flex-col gap-2">
    <p class="text-[13px] leading-normal text-muted">
      {{ note ?? 'HEMIS’da bor ma’lumot (rahbar, xodimlar, yönalişlar, fanlar) bu yerga yozilmaydi — saytda öz-özidan çiqadi.' }}
      <span class="font-semibold text-ink">{{ filledCount }} / {{ modelValue.length }}</span> bölim töldirilgan; böş bölim saytda körinmaydi.
    </p>
    <ul class="flex flex-col gap-1.5">
      <li v-for="s in modelValue" :key="s.key" class="overflow-hidden rounded-xl border bg-white transition-colors" :class="open === s.key ? 'border-brand-500' : 'border-field'">
        <button type="button" class="flex w-full items-center gap-2.5 px-3.5 py-2.5 text-left" :aria-expanded="open === s.key" :aria-controls="`${owner}-sec-${s.key}`" @click="toggle(s.key)">
          <span class="size-2 shrink-0 rounded-full" :class="filled(s, 'uz') ? 'bg-emerald-500' : 'bg-field'" aria-hidden="true" />
          <span class="min-w-0 flex-1 truncate text-sm font-semibold">{{ s.title.uz || (s.custom ? 'Yangi bölim' : s.key) }}<span v-if="s.custom" class="ml-1.5 text-[11px] font-medium text-subtle">· öz bölimi</span></span>
          <span class="flex shrink-0 gap-0.5" :aria-label="`Töldirilgan tillar: ${LANGS.filter(l => filled(s, l.code)).map(l => l.short).join(', ') || 'yöq'}`">
            <span v-for="l in LANGS" :key="l.code" class="rounded px-1 text-[10px] font-bold" :class="filled(s, l.code) ? 'bg-emerald-50 text-emerald-700' : 'text-subtle/60'" aria-hidden="true">{{ l.short }}</span>
          </span>
          <span class="shrink-0 text-xs text-muted transition-transform" :class="open === s.key && 'rotate-180'" aria-hidden="true">▾</span>
        </button>
        <div v-if="open === s.key" :id="`${owner}-sec-${s.key}`" class="flex flex-col gap-2 border-t border-field px-3.5 pt-2.5 pb-3.5">
          <p v-if="s.hint" class="text-xs text-subtle">💡 {{ s.hint }}</p>
          <div v-if="s.custom" class="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            <label v-for="l in LANGS" :key="l.code" class="flex items-center gap-2">
              <span class="w-[26px] shrink-0 text-[11px] font-bold text-subtle">{{ l.short }}</span>
              <input :value="s.title[l.code] ?? ''" class="field h-9!" :placeholder="l.code === 'uz' ? 'Bölim nomi (majburiy)' : 'Bölim nomi'" :aria-label="`Bölim nomi · ${l.label}`" @input="e => setTitle(s, l.code, (e.target as HTMLInputElement).value)">
            </label>
          </div>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div role="tablist" aria-label="Til" class="flex gap-1">
              <button v-for="l in LANGS" :key="l.code" type="button" role="tab" :aria-selected="lang === l.code" class="h-7 min-w-[38px] rounded-lg px-2 text-[11px] font-bold" :class="lang === l.code ? 'bg-mint text-ink' : filled(s, l.code) ? 'border border-emerald-200 bg-emerald-50 text-emerald-700' : 'border border-field bg-white text-muted'" @click="lang = l.code">{{ l.short }}</button>
            </div>
            <button v-if="s.custom" type="button" class="text-xs font-semibold text-red-600 hover:underline" @click="remove(s)">Bölimni öçiriş</button>
          </div>
          <div class="overflow-hidden rounded-xl border border-field">
            <RichEditor :key="`${owner}-${s.key}-${lang}`" :model-value="s.html[lang] ?? ''" :placeholder="lang === 'uz' ? (s.hint || 'Matn…') : 'Tarjima (böş bölsa, saytda özbekçasi körinadi)'" @update:model-value="v => setHtml(s, v)" />
          </div>
        </div>
      </li>
    </ul>
    <button type="button" class="self-start rounded-lg px-1 text-sm font-semibold text-brand-700 hover:underline" @click="addCustom">+ Öz bölimini qöşiş</button>
  </div>
</template>
