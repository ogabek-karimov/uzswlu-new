<script setup lang="ts">
// Sayt blokining körinişi: fon rasmi + rang (tayyor ranglar, kod). Böş rasm — standart surat, rang tanlanmasa — standart rang.
import { computed } from 'vue'
import type { MediaDoc } from '@/lib/api'
import ImageField from './ImageField.vue'

const props = defineProps<{ image: MediaDoc | null; color: string; defaultColor: string; presets: string[]; idPrefix: string }>()
const emit = defineEmits<{ 'update:image': [MediaDoc | null]; 'update:color': [string] }>()
const set = (c: string) => emit('update:color', c)
// RGB palitra: rangni R, G, B (0–255) bo'yicha sozlash
const rgb = computed(() => { const m = /^#([0-9a-f]{6})$/i.exec(props.color); const n = m ? parseInt(m[1]!, 16) : 0; return [n >> 16, (n >> 8) & 255, n & 255] })
const hex = (v: number[]) => '#' + v.map(x => Math.max(0, Math.min(255, Math.round(x || 0))).toString(16).padStart(2, '0')).join('')
const setPart = (i: number, v: number) => { const c = [...rgb.value]; c[i] = v; set(hex(c)) }
const CH = [['R', 'Qizil', '#ff0000'], ['G', 'Yaşil', '#00ff00'], ['B', 'Kök', '#0000ff']] as const
const track = (i: number) => { const a = [...rgb.value]; const b = [...rgb.value]; a[i] = 0; b[i] = 255; return `linear-gradient(90deg, ${hex(a)}, ${hex(b)})` }
</script>

<template>
  <div class="grid gap-4 sm:grid-cols-[minmax(0,240px)_1fr] sm:items-start xl:grid-cols-[minmax(0,240px)_auto_1fr]">
    <ImageField :model-value="image" label="Fon rasmi" folder="carousel" @update:model-value="m => emit('update:image', m)" />
    <div>
      <p class="label">Rang</p>
      <div class="flex flex-wrap gap-2" role="group" aria-label="Tayyor ranglar">
        <button
          v-for="c in presets" :key="c" type="button" class="size-9 rounded-xl ring-1 ring-black/10 transition"
          :class="props.color === c && 'ring-2 ring-ink ring-offset-2'" :style="{ background: c }"
          :aria-label="c === defaultColor ? `${c} (standart)` : c" :aria-pressed="props.color === c" @click="set(c)"
        />
      </div>
      <div class="mt-3 flex items-center gap-2">
        <input :id="`${idPrefix}-color`" :value="color" type="color" class="h-10 w-12 cursor-pointer rounded-xl border border-field bg-white p-1" aria-label="Boşqa rang tanlaş" @input="set(($event.target as HTMLInputElement).value)">
        <input :value="color" class="field h-10! w-28! font-mono text-sm" aria-label="Rang kodi" :placeholder="defaultColor" maxlength="7" @input="set(($event.target as HTMLInputElement).value)">
        <button v-if="color !== defaultColor" type="button" class="text-sm font-semibold text-brand-700 hover:underline" @click="set(defaultColor)">Standart rang</button>
      </div>
      <p class="mt-2 text-xs text-muted">Rasm yuklanmasa — standart bino surati körinadi.</p>
    </div>
    <fieldset class="min-w-0 sm:col-span-2 xl:col-span-1">
      <legend class="label">RGB palitra</legend>
      <div class="grid gap-2.5">
        <div v-for="([k, name], i) in CH" :key="k" class="flex items-center gap-2.5">
          <label :for="`${idPrefix}-${k}`" class="w-4 text-sm font-bold text-muted" :title="name">{{ k }}</label>
          <input :id="`${idPrefix}-${k}`" type="range" min="0" max="255" :value="rgb[i]" class="rgb-range h-3 min-w-0 flex-1 cursor-pointer appearance-none rounded-full" :style="{ background: track(i) }" :aria-label="`${name} (0–255)`" @input="setPart(i, +($event.target as HTMLInputElement).value)">
          <input type="number" min="0" max="255" :value="rgb[i]" class="field h-9! w-[68px]! px-2! text-center text-sm" :aria-label="`${name} qiymati`" @change="setPart(i, +($event.target as HTMLInputElement).value)">
        </div>
      </div>
    </fieldset>
  </div>
</template>

<style scoped>
.rgb-range::-webkit-slider-thumb { appearance: none; width: 18px; height: 18px; border-radius: 9999px; background: #fff; border: 2px solid #16133a; box-shadow: 0 1px 4px rgb(0 0 0 / 0.3); }
.rgb-range::-moz-range-thumb { width: 14px; height: 14px; border-radius: 9999px; background: #fff; border: 2px solid #16133a; }
</style>
