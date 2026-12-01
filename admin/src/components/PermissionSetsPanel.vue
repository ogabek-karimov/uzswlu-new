<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import Icon from '@/components/Icon.vue'
import PermissionMatrix from '@/components/PermissionMatrix.vue'
import { type Action, api, ApiError } from '@/lib/api'
import { actionsLabel, type PermissionSetDoc, SECTIONS } from '@/lib/roles'
import { askConfirm } from '@/lib/confirm'

// Ruxsat to'plamlari («Rollar va ruxsatlar» sahifasidagi tab, faqat superadmin): qayta ishlatiladigan to'plamlar — masalan, «Yangilik muharriri»
// (yangiliklar: ko'rish, qo'shish, tahrirlash). Rolga bir nechta to'plam biriktiriladi; to'plam o'zgarsa — unga bog'langan rollar ham o'zgaradi.
const props = defineProps<{ sets: PermissionSetDoc[] }>()
const emit = defineEmits<{ changed: [] }>()
const editing = ref<number | 'new' | null>(null)
const form = reactive({ name: '', description: '', permissions: {} as Record<string, Action[]> })
const error = ref('')
const message = ref('')
const saving = ref(false)
const current = computed(() => props.sets.find(s => s.id === editing.value))

function pick(s: PermissionSetDoc | null) {
  error.value = ''
  editing.value = s ? s.id : 'new'
  Object.assign(form, { name: s?.name ?? '', description: s?.description ?? '', permissions: JSON.parse(JSON.stringify(s?.permissions ?? {})) })
}

async function save() {
  error.value = ''
  if (!form.name.trim()) { error.value = 'To‘plam nomi majburiy'; return }
  if (!Object.keys(form.permissions).length) { error.value = 'Kamida bitta bölimda amal belgilang'; return }
  saving.value = true
  try {
    const body = { name: form.name.trim(), description: form.description.trim(), permissions: form.permissions }
    if (editing.value === 'new') await api.post('/permission-sets', body)
    else await api.patch(`/permission-sets/${editing.value}`, body)
    flash('Töplam saqlandi')
    editing.value = null
    emit('changed')
  }
  catch (e) { error.value = e instanceof ApiError ? e.message : 'Saqlab bölmadi' }
  finally { saving.value = false }
}

async function remove(s: PermissionSetDoc) {
  if (!(await askConfirm(`«${s.name}» töplami öçirilsinmi?` + (s.roles ? ` U ${s.roles} ta roldan olib taşlanadi (rollarning öz belgilari qoladi).` : '')))) return
  try {
    await api.del(`/permission-sets/${s.id}`)
    flash('Töplam öçirildi')
    if (editing.value === s.id) editing.value = null
    emit('changed')
  }
  catch (e) { flash(e instanceof ApiError ? e.message : 'Öçirib bölmadi') }
}

function flash(text: string) {
  message.value = text
  setTimeout(() => { if (message.value === text) message.value = '' }, 4000)
}
const lines = (s: PermissionSetDoc) => SECTIONS.filter(x => s.permissions[x.key]).map(x => `${x.label} (${actionsLabel(s.permissions[x.key])})`).join(', ')
defineExpose({ pick })
</script>

<template>
  <div class="flex flex-col gap-4">
    <p v-if="message" role="status" class="rounded-xl bg-mint/20 px-3.5 py-2.5 text-sm font-semibold">{{ message }}</p>

    <section v-if="editing !== null" class="card overflow-hidden border-2! border-brand-700!">
      <div class="flex items-center justify-between gap-3 bg-brand-50 px-5 py-4">
        <h2 class="text-base font-bold">{{ editing === 'new' ? 'Yangi töplam' : current?.name }}</h2>
        <div class="flex items-center gap-1.5">
          <button type="submit" form="ps-form" class="btn-primary h-9! px-4! text-sm!" :disabled="saving">Saqlaş</button>
          <button type="button" class="btn-ghost h-9! gap-1 bg-white px-3! text-sm!" @click="editing = null"><Icon name="x" :size="15" /> Yopiş</button>
        </div>
      </div>
      <form id="ps-form" class="grid gap-4 p-5" @submit.prevent="save">
        <div class="grid gap-3.5 sm:grid-cols-2">
          <div><label for="ps-name" class="label">Nomi *</label><input id="ps-name" v-model="form.name" class="field" required placeholder="Masalan: Yangilik muharriri"></div>
          <div><label for="ps-desc" class="label">Izoh</label><input id="ps-desc" v-model="form.description" class="field" placeholder="Nimaga ruxsat beradi"></div>
        </div>
        <div>
          <p class="label">Bölimlar bo‘yiça amallar</p>
          <PermissionMatrix v-model="form.permissions" />
        </div>
        <p v-if="error" class="rounded-xl bg-red-50 px-3.5 py-2.5 text-sm text-red-800">{{ error }}</p>
      </form>
    </section>

    <p v-if="!sets.length && editing === null" class="card px-5 py-10 text-center text-sm text-muted">Hali töplam yöq. «Yangi töplam» bilan boşlang — masalan, «Yangilik muharriri»: yangiliklar — köriş, qöşiş, tahrirlaş.</p>
    <div class="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
      <article v-for="s in sets" :key="s.id" class="card flex flex-col gap-1 px-3.5 py-3">
        <div class="flex items-center gap-1.5">
          <b class="min-w-0 flex-1 truncate text-[15px]" :title="s.name">{{ s.name }}</b>
          <button type="button" class="grid size-7 shrink-0 place-items-center rounded-lg text-muted hover:bg-brand-50 hover:text-brand-700" :aria-label="`${s.name} — tahrirlaş`" title="Tahrirlaş" @click="pick(s)"><Icon name="edit" :size="14" /></button>
          <button type="button" class="grid size-7 shrink-0 place-items-center rounded-lg text-subtle hover:bg-red-50 hover:text-red-700" :aria-label="`${s.name} — öçiriş`" title="Öçiriş" @click="remove(s)"><Icon name="trash" :size="14" /></button>
        </div>
        <p class="truncate text-[13px] text-muted" :title="s.description || ''">{{ s.description || '—' }}</p>
        <p class="truncate text-xs text-subtle" :title="lines(s)">{{ lines(s) }}</p>
        <p class="text-xs text-muted">{{ s.roles }} ta rolga biriktirilgan</p>
      </article>
    </div>
  </div>
</template>
