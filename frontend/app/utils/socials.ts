import type { SocialLink } from '#shared/types/api'

type Network = SocialLink['network']

/** Chap paneldagi tartib — eski saytdagidek */
const ORDER: Network[] = ['facebook', 'x', 'instagram', 'telegram', 'youtube']

/** Universitetning ijtimoiy tarmoqlari: ikonka, brend rangi (ink — ikonka, fill — hover'dagi fon) */
export const siteNetworks: Record<Network, { label: string; icon: string; ink: string; fill: string }> = {
  facebook: { label: 'Facebook', icon: 'simple-icons:facebook', ink: 'text-[#1877f2]', fill: 'bg-[#1877f2]' },
  x: { label: 'X (Twitter)', icon: 'simple-icons:x', ink: 'text-black', fill: 'bg-black' },
  instagram: { label: 'Instagram', icon: 'simple-icons:instagram', ink: 'text-[#e1306c]', fill: 'bg-[linear-gradient(45deg,#f9a03f,#d6249f,#5851db)]' },
  telegram: { label: 'Telegram', icon: 'simple-icons:telegram', ink: 'text-[#229ed9]', fill: 'bg-[#229ed9]' },
  youtube: { label: 'YouTube', icon: 'simple-icons:youtube', ink: 'text-[#ff0000]', fill: 'bg-[#ff0000]' },
}

const HOSTS: [RegExp, Network][] = [
  [/^(t\.me|telegram\.me)$/, 'telegram'],
  [/(^|\.)instagram\.com$/, 'instagram'],
  [/(^|\.)facebook\.com$|^fb\.com$/, 'facebook'],
  [/(^|\.)youtube\.com$|^youtu\.be$/, 'youtube'],
  [/^(x|twitter)\.com$/, 'x'],
]

/** Havola qaysi ijtimoiy tarmoqqa olib boradi (t.me → telegram); boshqa sayt bo'lsa — null */
export function socialOf(url?: string | null): Network | null {
  try {
    const host = new URL(url ?? '').hostname.replace(/^www\./, '').toLowerCase()
    return HOSTS.find(([re]) => re.test(host))?.[1] ?? null
  }
  catch {
    return null
  }
}

export type ProsePart = { html: string } | { social: Network; url: string; label: string }

// Alohida qatordagi bitta havola: <p>(<strong>)<a href="…">matn</a>(</strong>)</p> — matn ichida boshqa <a> yo'q
const SOCIAL_P = /<p(?:\s[^>]*)?>\s*(?:<(strong|b|em)>\s*)?<a\s[^>]*?href="([^"]+)"[^>]*>((?:(?!<\/?a[\s>])[\s\S])*?)<\/a>\s*(?:<\/\1>\s*)?<\/p>/gi
const decode = (s: string) => s.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ')

/** Matndagi alohida qatorda turgan ijtimoiy tarmoq havolalarini ajratadi — ular ikonkali tugma bo'lib chiqadi, qolgani oddiy matn */
export function splitSocial(html: string): ProsePart[] {
  const out: ProsePart[] = []
  let last = 0
  for (const m of html.matchAll(SOCIAL_P)) {
    const url = decode(m[2]!)
    const social = socialOf(url)
    if (!social) continue
    const before = html.slice(last, m.index)
    if (before.trim()) out.push({ html: before })
    out.push({ social, url, label: decode(m[3]!.replace(/<[^>]+>/g, '')).trim() || siteNetworks[social].label })
    last = m.index! + m[0].length
  }
  const rest = html.slice(last)
  if (rest.trim() || !out.length) out.push({ html: rest })
  return out
}

/** Admin panelda kiritilgan havolalar (GET /site → socials), eski saytdagi tartibda */
export const sortSocials = (list: SocialLink[]) =>
  list.filter(s => siteNetworks[s.network]).sort((a, b) => ORDER.indexOf(a.network) - ORDER.indexOf(b.network))

/** «Filologiya masalalari» — universitetning ilmiy jurnali (sarlavhada logotip) */
export const JOURNAL = { url: 'https://philmatt.uzswlu.uz/', logo: '/images/journal-fm.webp' }
