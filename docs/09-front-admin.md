# 9. Sayt (frontend) va admin panel kodi

## Sayt — `frontend/` (Nuxt 4)

### Ishga tushirish

```bash
cd frontend && npx npm@11 install && npm run dev      # http://localhost:3000
npm run build                                          # production build (CI'da ham)
npm test                                               # server mantiqi + SEO + sahifa qoidalari
```

Docker'da `frontend` xizmati o‘zi `npm install && npm run dev` qiladi. Node versiyasi: Nuxt `4.4.8` ga qotirilgan (Node 22 uchun).

### Backend bilan ulanish (`frontend/.env`)

| O‘zgaruvchi | Nima |
|---|---|
| `NUXT_CMS_BASE` | backendning `/api/site` manzili (`http://localhost:8000/api/site`); Docker'da compose o‘zi `http://backend:8000/api/site` qo‘yadi |
| `NUXT_API_BASE`, `NUXT_API_TOKEN` | to‘liq API manzili va **`API_TOKEN`** (backend `.env` dagi bilan bir xil). `NUXT_API_BASE` bo‘sh bo‘lsa — mock ma’lumot |
| `NUXT_STALE_IF_ERROR_SECONDS` | backend o‘chsa oxirgi javob shuncha soniya ko‘rsatiladi (3 soat; `0` — o‘chirilgan) |
| `NUXT_REDIS_URL` | sayt ichki keshi (`useStorage('cache')`) uchun Redis; bo‘sh — jarayon xotirasi (lokal dev). Ko‘p jarayonli production'da shart |
| `NITRO_CLUSTER_WORKERS` | production'da Node jarayonlari soni (build `node-cluster`); bo‘sh — CPU yadrolari soni |
| `NUXT_BACKEND_COOLDOWN_SECONDS` | backend yiqilgandan keyin shuncha soniya unga bormaydi (15) |
| `NUXT_PUBLIC_SITE_URL` | **saytning ochiq manzili** (`https://uzswlu.uz`): canonical, hreflang, `sitemap.xml`, `robots.txt`, og:url shundan yasaladi. Productionda to‘ldiring; bo‘sh bo‘lsa so‘rov manzili olinadi (nginx `Host`/`X-Forwarded-Proto` uzatsin) |
| `NUXT_MEDIA_PUBLIC_ORIGIN` | backendning brauzerga ko‘rinadigan manzili (`PUBLIC_SERVER_URL`) — rasm havolalarini sayt `/media/…` iga almashtirish uchun |

Token **faqat Nuxt serverida** turadi (`runtimeConfig`), brauzerga chiqmaydi.

### Qayerda nima

Marshrutlar va server endpointlari to‘liq ro‘yxati: [reference → Frontend](reference.md). Qisqacha:

| Vazifa | Fayl |
|---|---|
| Yangi sahifa | `app/pages/<nom>.vue` (til prefiksi avtomatik). **`useSeo({ title, description, image })`** chaqiring — Telegram/Facebook preview va qidiruv uchun (`test:pages` tekshiradi) |
| SEO: canonical, hreflang, og:*, twitter | `app/composables/useSeo.ts` (umumiy qism `app.vue` da); standart rasm `public/og-default.jpg` (1200×630) |
| `sitemap.xml`, `robots.txt` | `server/routes/` + `shared/utils/seo.ts`; yangi sahifa turi qo‘shilsa `sitemap.xml.ts` dagi `FIXED` yoki menyuga qo‘shing |
| Menyu | `app/utils/navigation.ts` va backend `site` menyusi |
| Interfeys matni (4 til) | `i18n/locales/{uz,ru,en,zh}.json` — **to‘rttasiga ham** qo‘shing |
| Til almashtirish | `app/components/LangSwitcher.vue` (to‘liq sahifa yuklash + boshqa tillarni oldindan yuklash), `app/plugins/locale-guard.client.ts` (til = manzil prefiksi) |
| Tashqi saytlar tili | `app/utils/externalLang.ts`, `app/plugins/external-lang.client.ts` — lex.uz, hemis, student, studyin havolalari joriy tilni oladi |
| Bosh sahifa bloklari | `app/components/home/` |
| Backend'dan ma’lumot oladigan endpoint | `server/api/<nom>.get.ts` → `server/utils/backend.ts` |
| Ma’lumot turlari | `shared/types/api.ts` (va `frontend/docs/openapi.yaml` — ikkalasi bir xil bo‘lsin) |
| Xodim kabineti | `app/components/cabinet/`, `server/api/me/` |
| Fakultet sahifasi va dekanat | `app/pages/faculty/[slug]/index.vue`, `app/pages/faculty/[slug]/dekanat.vue` (HEMIS ma’lumoti) |
| Fakultet: «Tarix va faoliyat», «Fanlar» | `app/components/InfoSections.vue` (ma’lumot bo‘limlari — yig‘iladigan bloklar; admin → Fakultetlar → «Fakultet haqida — bo‘limlar»), `app/components/faculty/FacultySubjects.vue` (HEMIS fanlari: qidiruv, filtr, 12 tadan sahifalash) |
| Kafedra sahifasi | `app/pages/faculty/[slug]/kafedra/[id].vue` — nomi, mudiri, xodimlari (HEMIS) + qisqa ta’rif, rasm, aloqa, ma’lumot bo‘limlari (admin → Kafedralar); API `GET /faculties/{slug}/departments/{id}` |

**Ma’lumot bo‘limlari (qolib).** Fakultet va kafedraning HEMIS’da yo‘q ma’lumoti bitta matn emas, qolib bo‘limlari: fakultet — tarix, ta’lim va ilmiy faoliyat, xalqaro hamkorlik, yutuqlar, stajirovka, moddiy-texnik baza, qabul; kafedra — kafedra haqida, maqsad va vazifalar, ilmiy faoliyat, o‘quv-uslubiy ishlar va nashrlar, hamkorlik, yutuqlar, ma’naviy-ma’rifiy tadbirlar. Qolib (nomi 4 tilda, tartibi, maslahat) bitta joyda — `backend/apps/structure/info.py`; admin uni `GET /api/cms/panel/info-templates` dan oladi. Adminda (umumiy `InfoSectionsEditor.vue`) bo‘limlar ro‘yxati: to‘ldirilgan tillar belgilanadi, bitta bo‘lim ochiladi, «+ O‘z bo‘limini qo‘shish» (qolibda yo‘q mavzu, o‘zbekcha nomi majburiy). Bo‘sh bo‘lim saytda chiqmaydi, HTML backend’da tozalanadi. Eski saytdagi (uzswlu.uz) matn bo‘limlarga ajratib ko‘chirilgan: fakultetlar — migratsiyada (`seed_data/faculty_sections.json`), kafedralar — HEMIS kafedrasi nomi bo‘yicha (`seed_data/department_sections.json`, `python manage.py fill_department_info`; konteyner start’ida va HEMIS sinxronlashidan keyin o‘zi ishlaydi, har kafedra bir marta — admin o‘chirgani qaytmaydi).

### Backend o‘chganda nima bo‘ladi

`server/utils/last-good.ts` — «oxirgi yaxshi javob»: backend yiqilsa sayt oxirgi muvaffaqiyatli GET javobini `NUXT_STALE_IF_ERROR_SECONDS` davomida ko‘rsatadi va yiqilgandan keyin `NUXT_BACKEND_COOLDOWN_SECONDS` davomida backendni urmaydi. Shu vaqtda eski nusxasi yo‘q ma’lumot (hech ochilmagan sahifa) kutmay darhol 503 bilan qaytadi — sahifa qotmaydi, mazmun qismi bo‘sh chiqadi; bu faqat backendga umuman yetib bo‘lmaganda (tarmoq/timeout, 502/503/504), bitta endpoint’ning 500/429 xatosi boshqa so‘rovlarni to‘smaydi. Bunday 503 bo‘lsa sahifa tepasida «Sayt vaqtinça yangilanmoqda» xabari va «Qayta yuklaş» tugmasi chiqadi (`components/MaintenanceNotice.vue`, `composables/useMaintenance.ts`), sahifaning o‘zi ham 503 + `Retry-After: 60` + `no-store` bilan qaytadi (`plugins/maintenance.server.ts`) — nginx shu sahifaning keshdagi to‘liq nusxasi bo‘lsa o‘shani beradi, chala sahifa keshlanmaydi. Xato sahifasi (`error.vue`) 503 da ham shu matnni ko‘rsatadi. Media (`/media/…`) sayt orqali keshlanib beriladi (`media-cache.ts`).

### API shartnomasi o‘zgarsa

`frontend/docs/openapi.yaml` — frontend va backend uchun **yagona shartnoma**. O‘zgartirsangiz: `shared/types/api.ts` ni moslang, backend nusxasini yangilang (`cd backend && python manage.py build_docs`) va `python manage.py test tests.api` ni ishga tushiring ([05-swagger](05-swagger.md)).

## Admin panel — `admin/` (Vue 3 + Vite)

### Ishga tushirish

```bash
cd admin && npm install && npm run dev      # http://localhost:5173
npm run typecheck                           # vue-tsc --noEmit
npm run build                               # typecheck + vite build (CI'da ham)
```

| O‘zgaruvchi | Nima |
|---|---|
| `BACKEND_URL` | Vite proksi manzili (standart `http://localhost:8000`; Docker'da `http://backend:8000`) |
| `ADMIN_PORT` | admin porti (standart 5173) |
| `VITE_MEDIA_BASE`, `VITE_SITE_URL` | brauzer rasmlar va saytni qayerdan ochishi |

`/api` so‘rovlari Vite orqali backendga yo‘naltiriladi (cookie bitta manzildan ishlashi uchun). Admin boshqa manzilda bo‘lsa, u backend `.env` dagi `TRUSTED_ORIGINS` da bo‘lishi **shart**.

### Qayerda nima

Sahifalar va ularni kim ko‘rishi: [reference → Admin panel sahifalari](reference.md).

| Vazifa | Fayl |
|---|---|
| Yangi sahifa | `src/pages/XxxPage.vue` + `src/router.ts` ga marshrut (`meta.roles` yoki `superOnly`) + `components/AppSidebar.vue` ga menyu bandi |
| Backendga so‘rov | `src/lib/api.ts` (`api.get/post/patch`) — **faqat shu orqali** (`fetch` to‘g‘ridan-to‘g‘ri yo‘q). Timeout 30 s (fayl yuklash 2 min), HTML/502 javob tushunarli xabarga aylanadi, 401 sessiya tugashiga olib keladi |
| Sessiya tugashi, saqlanmagan ish | `src/lib/session.ts`, `components/SessionExpiredModal.vue`: foydalanuvchi yozmagan bo‘lsa — kirish sahifasiga; yozib turgan bo‘lsa (`trackUnsaved(dirty)` yoki maydonga yozgan) — sahifa o‘zgarmaydi, «Qayta kirish» yangi oynada ochiladi, kirgach «Saqlash» qayta bosiladi |
| Kirish holati, rol tekshiruvi | `src/lib/auth.ts` |
| 4 tilli maydon | `components/I18nFields.vue`, `LangTabs.vue` |
| Matn muharriri | `components/RichEditor.vue` (TipTap) |
| Post nashr vaqti (hozir / matndagi sana / belgilangan vaqt) | `pages/PostEditPage.vue`; matndan sana topish — `src/lib/textdate.ts` (`detectPostDate`): o‘zbek (lotin, kirill), rus, ingliz, xitoy va `20.10.2026`, `2026-10-20` yozuvlari; yil yo‘q → joriy yil (kelajakka tushsa — o‘tgan yil), vaqt yo‘q → 09:00, kun yo‘q → 1-kun. Kelajak vaqt — rejalashtirish (`Post.visible`: `published_at <= hozir`); vaqti kelganda `nightly` sayt keshini ~15 s ichida yangilaydi ([08](08-hemis-kesh.md)). Testlar: `admin/scripts/test-api.mts` (11-bo‘lim) |
| «Saqlandi» bildirishi | `src/lib/toast.ts`, `components/AppToaster.vue` — `api.ts` muvaffaqiyatli saqlash/o‘chirishdan keyin chaqiradi |
| Rasm/fayl tanlash | `MediaPicker.vue`, `ImageField.vue`, `PdfAttachments.vue` |
| Uslublar | `src/styles.css` (Tailwind 4; tugmalar uchun global `cursor: pointer` qoidasi shu yerda) |

> **Rol yashirish faqat qulaylik.** Sahifani menyudan yashirish xavfsizlik emas — haqiqiy ruxsat backendda (`apps/panel/collections.py`). Yangi bo‘lim qo‘shsangiz, ikkalasini ham moslang ([03-ruxsatlar](03-ruxsatlar.md)).
