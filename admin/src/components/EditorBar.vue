<script setup lang="ts">
// Tahrirlash oynasining tepa paneli: sarlavha + «Saqlash» va «Yopish» doim tepada. Sticky — forma uzun bo'lsa ham
// tugmalar ko'rinib turadi. Kartaning ichki chetiga (px-5 py-[18px]) yopishadi — boshqa padding'da `flush` bering.
import Icon from './Icon.vue'

withDefaults(defineProps<{ saving?: boolean; submit?: boolean; saveLabel?: string; closable?: boolean; noSave?: boolean; flush?: boolean }>(), { closable: true })
const emit = defineEmits<{ save: []; close: [] }>()
</script>

<template>
  <div class="sticky top-[72px] z-10 flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-line bg-white/95 py-3 backdrop-blur" :class="flush ? 'px-5' : '-mx-5 -mt-[18px] mb-1 rounded-t-[20px] px-5'">
    <div class="min-w-0 flex-1"><slot /></div>
    <div class="flex shrink-0 flex-wrap items-center justify-end gap-1.5">
      <slot name="actions" />
      <button v-if="!noSave" :type="submit ? 'submit' : 'button'" class="btn-primary h-9! px-4! text-sm!" :disabled="saving" @click="!submit && emit('save')">{{ saving ? 'Saqlanmoqda…' : (saveLabel ?? 'Saqlaş') }}</button>
      <button v-if="closable" type="button" class="btn-ghost h-9! gap-1 px-3! text-sm!" aria-label="Yopiş" @click="emit('close')"><Icon name="x" :size="15" /> Yopiş</button>
    </div>
  </div>
</template>
