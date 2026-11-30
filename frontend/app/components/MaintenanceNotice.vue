<script setup lang="ts">
// Backend vaqtinça o'chiq va sahifadagi ayrim ma'lumotlarning saqlangan nusxasi yo'q — bo'sh joy o'rniga tushunarli xabar.
// Xato sahifasi (error.vue) o'zi xabar beradi — u yerda takrorlanmaydi.
const { t } = useI18n()
const down = useMaintenance()
const error = useError()
const show = computed(() => down.value && !error.value)
const reload = () => window.location.reload()
</script>

<template>
  <div v-if="show" class="mx-auto max-w-7xl px-4 pt-6 sm:px-6 lg:px-8">
    <div role="status" class="live-blue flex flex-col gap-4 rounded-3xl px-5 py-5 sm:flex-row sm:items-center sm:px-8">
      <div class="flex min-w-0 flex-1 items-start gap-4">
        <span class="grid size-11 shrink-0 place-items-center rounded-2xl bg-white/15" aria-hidden="true">
          <Icon name="lucide:refresh-cw" class="maint-spin size-5" />
        </span>
        <div class="min-w-0">
          <p class="text-lg leading-snug font-semibold">{{ t('maintenance.title') }}</p>
          <p class="mt-1 text-sm leading-relaxed text-white/85">{{ t('maintenance.text') }}</p>
        </div>
      </div>
      <button type="button" class="inline-flex h-11 shrink-0 cursor-pointer items-center justify-center gap-2 self-start rounded-full bg-white px-5 text-sm font-semibold text-[#0b5a43] transition-transform hover:-translate-y-0.5 sm:self-auto" @click="reload">
        <Icon name="lucide:rotate-cw" class="size-4" aria-hidden="true" />
        {{ t('maintenance.retry') }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.maint-spin { animation: maint-spin 3s linear infinite; }
@keyframes maint-spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .maint-spin { animation: none; } }
</style>
