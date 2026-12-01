<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { closeConfirm, confirmState as s } from '@/lib/confirm'
import Icon from './Icon.vue'

// Umumiy tasdiq oynasi (lib/confirm.ts → askConfirm). Ekran o'rtasida; Esc yoki fonni bosiş — bekor, Enter — tasdiq.
const okBtn = ref<HTMLButtonElement>()
const cancelBtn = ref<HTMLButtonElement>()
let lastFocus: HTMLElement | null = null

watch(() => s.open, async (open) => {
  if (open) {
    lastFocus = document.activeElement as HTMLElement | null
    await nextTick()
    // Xavfli amalda fokus «Bekor qiliş» da — tasodifiy Enter öçirib yubormasin
    ;(s.tone === 'danger' ? cancelBtn : okBtn).value?.focus()
  }
  else lastFocus?.focus?.()
})

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') { e.preventDefault(); closeConfirm(false) }
  if (e.key === 'Tab') { // fokus oyna içida qoladi
    const list = [cancelBtn.value, okBtn.value].filter(Boolean) as HTMLElement[]
    const i = list.indexOf(document.activeElement as HTMLElement)
    e.preventDefault()
    list[(i + (e.shiftKey ? -1 : 1) + list.length) % list.length]?.focus()
  }
}

const TONE = {
  danger: { icon: 'trash', ring: 'bg-[#FDECEA] text-[#B42318]', ok: 'bg-[#D92D20] text-white hover:bg-[#B42318]' },
  warning: { icon: 'alert', ring: 'bg-[#FEF3DC] text-[#B54708]', ok: 'bg-mint text-ink hover:bg-[#5cfdd0]' },
  info: { icon: 'info', ring: 'bg-[#DDFBF0] text-[#0B5A43]', ok: 'bg-mint text-ink hover:bg-[#5cfdd0]' },
} as const
</script>

<template>
  <Transition
    enter-active-class="transition duration-200 ease-out" enter-from-class="opacity-0" leave-active-class="transition duration-150 ease-in" leave-to-class="opacity-0"
  >
    <div v-if="s.open" class="fixed inset-0 z-[100] grid place-items-center bg-night/45 p-4 backdrop-blur-[3px]" @mousedown.self="closeConfirm(false)" @keydown="onKey">
      <section
        role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-text"
        class="confirm-pop w-full max-w-[440px] rounded-[24px] bg-white p-6 text-center shadow-[0_30px_80px_-20px_rgb(17_12_46/0.45)] sm:p-7"
      >
        <span class="mx-auto grid size-14 place-items-center rounded-full" :class="TONE[s.tone].ring" aria-hidden="true">
          <Icon :name="TONE[s.tone].icon" :size="26" />
        </span>
        <h2 id="confirm-title" class="mt-4 text-[20px] font-bold tracking-tight">{{ s.title }}</h2>
        <p id="confirm-text" class="mt-2 text-[15px] leading-relaxed whitespace-pre-line text-muted">{{ s.message }}</p>
        <div class="mt-6 grid grid-cols-2 gap-2.5">
          <button ref="cancelBtn" type="button" class="btn-ghost h-12! w-full" @click="closeConfirm(false)">{{ s.cancel }}</button>
          <button ref="okBtn" type="button" class="btn h-12! w-full font-semibold transition-colors" :class="TONE[s.tone].ok" @click="closeConfirm(true)">{{ s.ok }}</button>
        </div>
      </section>
    </div>
  </Transition>
</template>

<style scoped>
.confirm-pop { animation: pop 0.22s cubic-bezier(0.2, 0.9, 0.3, 1.2); }
@keyframes pop { from { transform: translateY(8px) scale(0.96); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .confirm-pop { animation: none; } }
</style>
