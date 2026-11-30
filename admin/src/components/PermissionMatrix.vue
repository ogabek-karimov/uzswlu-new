<script setup lang="ts">
import { computed } from 'vue'
import type { Action } from '@/lib/api'
import { ACTIONS, SECTIONS } from '@/lib/roles'

// Ruxsatlar jadvali: har bo'lim × amal (ko'rish / qo'shish / tahrirlash / o'chirish). Yozish amali belgilansa — ko'rish ham avtomatik;
// ko'rish olib tashlansa — bo'lim butunlay yopiladi. Qator boshidagi belgi — shu bo'limning hammasi, ustun sarlavhasi — shu amal hamma bo'limda.
// `inherited` — rolga to'plamlardan kelgan amallar (kulrang, o'chirib bo'lmaydi: to'plamni olib tashlash kerak).
// Ixcham ko'rinish: bo'limlar guruh ichida 2–3 ustunda, har birida 4 ta kichik tugma (K · Q · T · Ö); tepada — «hamma bo'limda» tugmalari.
const model = defineModel<Record<string, Action[]>>({ required: true })
const props = defineProps<{ disabled?: boolean; inherited?: Record<string, Action[]> }>()
const groups = computed(() => [...new Set(SECTIONS.map(s => s.group))]) // bo'limlar serverdan keladi

const has = (k: string, a: Action) => (model.value[k] ?? []).includes(a)
const fromSet = (k: string, a: Action) => !has(k, a) && (props.inherited?.[k] ?? []).includes(a)
function set(k: string, acts: Action[]) {
  const next = { ...model.value }
  const clean = ACTIONS.map(x => x.key).filter(x => acts.includes(x))
  if (clean.some(x => x !== 'read') && !clean.includes('read')) clean.unshift('read')
  if (clean.length) next[k] = clean
  else delete next[k]
  model.value = next
}
function toggle(k: string, a: Action) {
  if (props.disabled) return
  const cur = model.value[k] ?? []
  if (has(k, a)) set(k, a === 'read' ? [] : cur.filter(x => x !== a)) // ko'rishsiz qolgan bo'lim — yopiladi
  else set(k, [...cur, a])
}
const allRow = (k: string) => ACTIONS.every(a => has(k, a.key))
function toggleRow(k: string) {
  if (!props.disabled) set(k, allRow(k) ? [] : ACTIONS.map(a => a.key))
}
const allCol = (a: Action) => SECTIONS.every(s => has(s.key, a))
function toggleCol(a: Action) {
  if (props.disabled) return
  const on = !allCol(a)
  for (const s of SECTIONS) {
    const cur = model.value[s.key] ?? []
    set(s.key, on ? [...cur, a] : (a === 'read' ? [] : cur.filter(x => x !== a)))
  }
}
const total = computed(() => Object.keys(model.value).length)
const letter = (a: Action) => ({ read: 'K', create: 'Q', update: 'T', delete: 'Ö' } as Record<Action, string>)[a]
</script>

<template>
  <div class="rounded-2xl border border-line">
    <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-2 rounded-t-2xl border-b border-line bg-[#FAF9FD] px-3.5 py-2 text-xs text-muted">
      <span class="font-semibold">Bölimlar <span class="font-normal text-subtle">· {{ total }} ta tanlangan</span></span>
      <div class="flex flex-wrap items-center gap-1">
        <span class="mr-1">Hamma bölimda:</span>
        <button
          v-for="a in ACTIONS" :key="a.key" type="button" :disabled="disabled" :aria-pressed="allCol(a.key)" :title="`${a.label}: hamma bölimda yoqiş/öçiriş`"
          class="inline-flex h-7 items-center gap-1 rounded-full border px-2.5 font-semibold transition-colors disabled:opacity-60"
          :class="allCol(a.key) ? 'border-mint bg-mint text-ink' : 'border-line bg-white text-ink hover:border-brand-700'"
          @click="toggleCol(a.key)"
        ><b class="text-[11px]">{{ letter(a.key) }}</b>{{ a.label }}</button>
      </div>
    </div>
    <div class="grid gap-3 p-3">
      <div v-for="g in groups" :key="g">
        <p class="px-1.5 pb-1 text-[11px] font-bold tracking-[0.14em] text-muted uppercase">{{ g }}</p>
        <ul class="grid gap-x-3 gap-y-0.5 sm:grid-cols-2 xl:grid-cols-3">
          <li v-for="s in SECTIONS.filter(x => x.group === g)" :key="s.key" class="flex items-center justify-between gap-2 rounded-lg px-1.5 py-1 hover:bg-[#FBFAFE]">
            <label class="flex min-w-0 cursor-pointer items-center gap-2 text-[13px] font-medium" :class="disabled && 'cursor-default'" :title="s.label">
              <input type="checkbox" class="size-3.5 shrink-0 accent-[#0b5a43]" :checked="allRow(s.key)" :disabled="disabled" :aria-label="`${s.label}: hammasi`" @change="toggleRow(s.key)">
              <span class="truncate">{{ s.label }}</span>
            </label>
            <div class="flex shrink-0 gap-1">
              <button
                v-for="a in ACTIONS" :key="a.key"
                type="button" role="checkbox" :aria-checked="has(s.key, a.key)" :aria-label="`${s.label} — ${a.label}`" :disabled="disabled"
                class="grid size-6 place-items-center rounded-md border text-[11px] font-bold transition-colors"
                :class="has(s.key, a.key) ? 'border-mint bg-mint text-ink' : fromSet(s.key, a.key) ? 'border-dashed border-brand-300 bg-brand-50 text-brand-400' : 'border-field bg-white text-subtle hover:border-brand-700'"
                :title="fromSet(s.key, a.key) ? `${a.label} — ruxsat töplamidan keladi` : a.label"
                @click="toggle(s.key, a.key)"
              >{{ letter(a.key) }}</button>
            </div>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>
