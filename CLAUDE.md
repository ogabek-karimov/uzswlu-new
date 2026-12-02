# Loyiha qoidalari (Claude va dasturchilar uchun)

Foydalanuvchi bilan **o‘zbekcha** gaplashing.

## Git
- Faqat `azik` filialiga push qiling (`git push origin HEAD:azik`). `main` ga tegmang; `azik → main` faqat foydalanuvchi so‘rasa.
- Commit xabari oxirida: `Co-Authored-By: Claude <ishlagan model nomi> <noreply@anthropic.com>` (masalan `Claude Opus 5.5` — haqiqatda ishlagan model, boshqasini yozmang).
- `Claude-Session: <sessiya havolasi>` — **ixtiyoriy**: faqat havola bo‘lsa (bulut sessiyasi, claude.ai/code). Lokal (desktop) sessiyada havola yo‘q — qator qo‘yilmaydi.

## Har o‘zgarishdan keyin (majburiy)
1. **`docs/13-yangiliklar.md` ga yozuv qo‘shing** (bugungi sana ostida, toifa + qisqa matn + commit). Yangi kun bo‘lsa — yangi `## YYYY-MM-DD` sarlavha tepaga.
2. Qo‘llanma bo‘limi o‘zgargan bo‘lsa (`docs/01…12`, `README`) — uni ham, **tarjimalarini ham** (`docs/ru/`, `docs/en/` — xuddi shu nomli fayl) yangilang. **Har push oldidan** (versiya o‘zgargach ham): `cd backend && python manage.py build_docs` — qo‘llanma, `reference.md` va **Swagger** (shartnoma nusxasi `backend/apps/api/contract/openapi.yaml` va versiya `contract/VERSION`) yangilanadi. API o‘zgarsa avval `frontend/docs/openapi.yaml` ni tahrirlang.
3. Testlar: `cd backend && python manage.py test`; frontend/admin: `npm test`.
4. Commit → `git push origin HEAD:azik` → `git ls-remote origin azik` bilan push borligini tekshiring → CI natijasini kuzating (`gh run list --branch azik`; yiqilgan tekshiruv logi — `gh run view <id> --log-failed`).
5. Foydalanuvchiga hisobotda: nima o‘zgardi, push qilindimi (commit raqami), CI holati.
6. **Versiya (admin panel pastida «Versiya X.Y.Z»)** — `admin/src/lib/constants.ts` (`VERSION`) va `admin/package.json` (`version`) da bir xil. Qoida: **yangi ish kunining birinchi push'ida Y (minor) +1, Z = 0**; shu kunning keyingi push'larida faqat tuzatish bo‘lsa Z (patch) +1; X faqat katta qayta qurishda. Yangi versiya changelog'da o‘sha kun yozuvida ko‘rsatiladi. (1.0.0 — 2026-11-08, birinchi ish kuni; har ish kuni +1 minor → 2026-11-26 = 1.18.0.)
