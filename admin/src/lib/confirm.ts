import { reactive } from 'vue'

// Brauzerning oddiy confirm() oynasi o'rniga — ekran o'rtasida chiqadigan tasdiq oynasi (components/ConfirmDialog.vue).
// Foydalanish: if (!(await askConfirm('Karta öçirilsinmi?'))) return
export type ConfirmTone = 'danger' | 'warning' | 'info'
export type ConfirmOptions = {
  title?: string
  message: string
  ok?: string
  cancel?: string
  tone?: ConfirmTone
}

type State = Required<Omit<ConfirmOptions, 'tone'>> & { tone: ConfirmTone; open: boolean }

export const confirmState = reactive<State>({ open: false, title: '', message: '', ok: '', cancel: '', tone: 'warning' })
let resolver: ((v: boolean) => void) | null = null

// Matnga qarab ohang: öçiriş / olib taşlaş — qizil; qolgani — sariq ogohlantiriş
const DANGER = /öçiril|öçiriş|olib taşla|butunlay|savatga/i

export function askConfirm(opts: string | ConfirmOptions): Promise<boolean> {
  const o = typeof opts === 'string' ? { message: opts } : opts
  const tone = o.tone ?? (DANGER.test(o.message) ? 'danger' : 'warning')
  resolver?.(false) // oldingisi ochiq qolgan bölsa — bekor
  Object.assign(confirmState, {
    open: true,
    message: o.message,
    tone,
    title: o.title ?? (tone === 'danger' ? 'Öçirişni tasdiqlang' : 'Tasdiqlang'),
    ok: o.ok ?? (tone === 'danger' ? 'Ha, öçiriş' : 'Ha, davom etiş'),
    cancel: o.cancel ?? 'Bekor qiliş',
  })
  return new Promise((resolve) => { resolver = resolve })
}

/** Saqlanmagan özgarişlar bilan sahifadan çiqiş — barça muharrirlarda bir xil matn */
export const confirmLeave = () => askConfirm({
  title: 'Saqlanmagan özgarişlar bor',
  message: 'Kiritgan özgarişlaringiz saqlanmagan. Sahifadan çiqsangiz, ular yöqoladi.',
  ok: 'Saqlamasdan çiqiş',
  cancel: 'Sahifada qoliş',
  tone: 'warning',
})

export function closeConfirm(value: boolean) {
  confirmState.open = false
  resolver?.(value)
  resolver = null
}
