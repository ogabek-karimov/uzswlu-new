<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { api } from '@/lib/api'
import { fileSize } from '@/lib/format'
import Icon from '@/components/Icon.vue'
import { askConfirm } from '@/lib/confirm'

// BRM hujjatlari hali eski saytda (uzswlu.uz) bo'lsa — bir tugma bilan o'zimizning serverga ko'chirish.
// Server fayllarni fon jarayonida bittadan yuklab, tekshirib saqlaydi; bu sahifa holatni har 2 soniyada so'rab turadi.
// Sahifani yopsa ham jarayon serverda davom etadi — qaytib kirganda holat yana ko'rinadi.
type Item = { title: string; where: string; size?: number; error?: string }
type Job = { running: boolean; finished?: boolean; stopped?: boolean; total?: number; left?: number; done?: Item[]; failed?: Item[]; current?: Item | null; bytes?: number; by?: string }
type State = { total: number; job: Job }

const emit = defineEmits<{ changed: [] }>()
const state = ref<State | null>(null)
const error = ref('')
const busy = ref(false)
const showFailed = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
let seenDone = 0

const job = computed<Job>(() => state.value?.job ?? { running: false })
const total = computed(() => state.value?.total ?? 0)
const done = computed(() => job.value.done ?? [])
const failed = computed(() => job.value.failed ?? [])
const processed = computed(() => done.value.length + failed.value.length)
const percent = computed(() => (job.value.total ? Math.round(((job.value.total - (job.value.left ?? 0)) / job.value.total) * 100) : 0))
const visible = computed(() => total.value > 0 || job.value.running || processed.value > 0)

async function poll() {
  clearTimeout(timer)
  try {
    state.value = await api.get<State>('/panel/legacy-files')
    error.value = ''
    if (done.value.length > seenDone) { seenDone = done.value.length; if (!job.value.running) emit('changed') }
  }
  catch (e) { error.value = (e as Error).message }
  if (job.value.running) timer = setTimeout(poll, 2000)
}
onMounted(async () => { await poll(); seenDone = done.value.length })
onBeforeUnmount(() => clearTimeout(timer))

async function act(action: 'start' | 'stop') {
  if (action === 'start' && !(await askConfirm(`${total.value} ta hujjat eski saytdan (uzswlu.uz) serverimizga köçirilsinmi? Katta fayllar bor — jarayon bir necha daqiqa davom etadi (sahifani yopsangiz ham serverda davom etadi).`))) return
  busy.value = true
  try {
    await api.post('/panel/legacy-files', { action })
    seenDone = 0
    await poll()
  }
  catch (e) { error.value = (e as Error).message }
  finally { busy.value = false }
}
</script>

<template>
  <section v-if="visible" class="card flex flex-col gap-3 px-5 py-4" aria-live="polite">
    <div class="flex flex-wrap items-center gap-3">
      <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-[#FEF3DC] text-[#8A5A00]"><Icon name="docs" :size="18" /></span>
      <div class="min-w-0 flex-1">
        <h3 class="text-base font-bold">Eski saytdagi hujjatlar</h3>
        <p v-if="job.running" class="text-[13px] text-muted">
          Köçirilmoqda… {{ (job.total ?? 0) - (job.left ?? 0) }} / {{ job.total }}
          <span v-if="job.current" class="text-subtle">· {{ job.current.where }}: {{ job.current.title }}</span>
        </p>
        <p v-else-if="processed" class="text-[13px] text-muted">
          <span class="font-semibold text-[#0B5A43]">{{ done.length }} ta köçirildi</span><span v-if="job.bytes"> ({{ fileSize(job.bytes) }})</span><span v-if="failed.length"> · <span class="font-semibold text-red-700">{{ failed.length }} ta olinmadi</span></span><span v-if="job.stopped"> · töxtatildi</span><span v-if="total"> · eski saytda yana {{ total }} ta</span>
        </p>
        <p v-else class="text-[13px] leading-snug text-muted"><b class="text-ink">{{ total }} ta</b> BRM hujjati hali eski saytdan (uzswlu.uz) oçilyapti. Serverimizga köçiring — eski sayt öçirilganda ham işlaydi.</p>
      </div>
      <button v-if="job.running" type="button" class="btn-ghost h-9! px-4! text-sm!" :disabled="busy" @click="act('stop')">Töxtatiş</button>
      <button v-else-if="total" type="button" class="btn-primary h-9! px-4! text-sm!" :disabled="busy" @click="act('start')">{{ processed ? 'Qolganlarini köçiriş' : 'Serverimizga köçiriş' }}</button>
    </div>
    <div v-if="job.running || processed" class="h-2 overflow-hidden rounded-full bg-canvas" role="progressbar" :aria-valuenow="percent" aria-valuemin="0" aria-valuemax="100" aria-label="Köçiriş jarayoni">
      <div class="h-full rounded-full bg-mint transition-[width] duration-500" :style="{ width: `${percent}%` }" />
    </div>
    <p v-if="error" class="rounded-xl bg-red-50 px-3.5 py-2.5 text-sm text-red-800">{{ error }}</p>
    <div v-if="failed.length && !job.running">
      <button type="button" class="text-[13px] font-semibold text-brand-700 underline" :aria-expanded="showFailed" @click="showFailed = !showFailed">{{ showFailed ? 'Yaşiriş' : `Olinmagan hujjatlar (${failed.length})` }}</button>
      <ul v-if="showFailed" class="mt-2 flex max-h-60 flex-col gap-1 overflow-auto text-xs">
        <li v-for="(f, i) in failed" :key="i" class="rounded-lg bg-canvas px-3 py-1.5"><b>{{ f.where }}</b> · {{ f.title }} — <span class="text-red-700">{{ f.error }}</span></li>
      </ul>
      <p class="mt-1.5 text-xs text-subtle">Bular eski saytda ham oçilmaydi yoki u vaqtinça band edi. «Qolganlarini köçiriş» bilan qayta urining; kerak bölsa, maqsad sahifasida PDF'ni qölda yuklang yoki hujjatni olib taşlang.</p>
    </div>
  </section>
</template>
