<script setup lang="ts">
// Sayt blokining körinişi: fon rasmi + rang (tayyor ranglar, kod). Böş rasm — standart surat, rang tanlanmasa — standart rang.
import type { MediaDoc } from '@/lib/api'
import ImageField from './ImageField.vue'

const props = defineProps<{ image: MediaDoc | null; color: string; defaultColor: string; presets: string[]; idPrefix: string }>()
const emit = defineEmits<{ 'update:image': [MediaDoc | null]; 'update:color': [string] }>()
const set = (c: string) => emit('update:color', c)
</script>

<template>
  <div class="grid gap-4 sm:grid-cols-[minmax(0,240px)_1fr] sm:items-start">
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
  </div>
</template>
