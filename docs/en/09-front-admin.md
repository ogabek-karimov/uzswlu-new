# 9. Site (frontend) and admin panel code

## Site — `frontend/` (Nuxt 4)

### Running it

```bash
cd frontend && npx npm@11 install && npm run dev      # http://localhost:3000
npm run build                                          # production build (also in CI)
npm test                                               # server logic + SEO + page rules
```

In Docker, the `frontend` service runs `npm install && npm run dev` by itself. Node version: Nuxt is pinned to `4.4.8` (for Node 22).

### Connecting to the backend (`frontend/.env`)

| Variable | What |
|---|---|
| `NUXT_CMS_BASE` | the backend’s `/api/site` address (`http://localhost:8000/api/site`); in Docker, compose sets `http://backend:8000/api/site` itself |
| `NUXT_API_BASE`, `NUXT_API_TOKEN` | the full API address and **`API_TOKEN`** (the same as in the backend `.env`). With `NUXT_API_BASE` empty — mock data |
| `NUXT_STALE_IF_ERROR_SECONDS` | how many seconds the last response is shown when the backend is down (3 hours; `0` — off) |
| `NUXT_REDIS_URL` | Redis for the site’s internal cache (`useStorage('cache')`); empty — process memory (local dev). Required in multi-process production |
| `NITRO_CLUSTER_WORKERS` | number of Node processes in production (`node-cluster` build); empty — the number of CPU cores |
| `NUXT_BACKEND_COOLDOWN_SECONDS` | for this many seconds after a backend failure it is not called (15) |
| `NUXT_PUBLIC_SITE_URL` | **the site’s public address** (`https://uzswlu.uz`): canonical, hreflang, `sitemap.xml`, `robots.txt`, og:url are built from it. Fill it in for production; when empty, the request address is used (nginx must pass `Host`/`X-Forwarded-Proto`) |
| `NUXT_MEDIA_PUBLIC_ORIGIN` | the backend address the browser sees (`PUBLIC_SERVER_URL`) — to rewrite image links to the site’s `/media/…` |

The token lives **only on the Nuxt server** (`runtimeConfig`) and never reaches the browser.

### What is where

The full list of routes and server endpoints: [reference → Frontend](../reference.md). In short:

| Task | File |
|---|---|
| New page | `app/pages/<name>.vue` (the language prefix is automatic). Call **`useSeo({ title, description, image })`** — for Telegram/Facebook previews and search (`test:pages` checks it) |
| SEO: canonical, hreflang, og:*, twitter | `app/composables/useSeo.ts` (the shared part is in `app.vue`); default image `public/og-default.jpg` (1200×630) |
| `sitemap.xml`, `robots.txt` | `server/routes/` + `shared/utils/seo.ts`; for a new page type add it to `FIXED` in `sitemap.xml.ts` or to the menu |
| Menu | `app/utils/navigation.ts` and the backend `site` menu |
| Interface texts (4 languages) | `i18n/locales/{uz,ru,en,zh}.json` — add to **all four** |
| Language switching | `app/components/LangSwitcher.vue` (full page load + prefetching the other languages), `app/plugins/locale-guard.client.ts` (language = address prefix) |
| Language of external sites | `app/utils/externalLang.ts`, `app/plugins/external-lang.client.ts` — links to lex.uz, hemis, student, studyin get the current language |
| Home page blocks | `app/components/home/` |
| An endpoint that gets data from the backend | `server/api/<name>.get.ts` → `server/utils/backend.ts` |
| Data types | `shared/types/api.ts` (and `frontend/docs/openapi.yaml` — keep them the same) |
| Staff cabinet | `app/components/cabinet/`, `server/api/me/` |
| Faculty page and dean’s office | `app/pages/faculty/[slug]/index.vue`, `app/pages/faculty/[slug]/dekanat.vue` (HEMIS data) |
| Faculty: “History and activity”, “Subjects” | `app/components/InfoSections.vue` (info sections — collapsible blocks; admin → Faculties → “Fakultet haqida — bölimlar”), `app/components/faculty/FacultySubjects.vue` (HEMIS subjects: search, filter, 12 per page) |
| Department page | `app/pages/faculty/[slug]/kafedra/[id].vue` — name, head, staff (HEMIS) + short description, photo, contacts, info sections (admin → Departments); API `GET /faculties/{slug}/departments/{id}` |

**Info sections (template).** Faculty and department information that HEMIS lacks is not one text but template sections: faculty — history, teaching and research, international cooperation, achievements, internships, facilities, admission; department — about, goals and objectives, research, teaching materials and publications, cooperation, achievements, events and outreach. The template (titles in 4 languages, order, hints) lives in one place — `backend/apps/structure/info.py`; the admin fetches it from `GET /api/cms/panel/info-templates`. In the admin (shared `InfoSectionsEditor.vue`) sections are a list: filled languages are marked, one section is open at a time, “+ Own section” adds a topic outside the template (Uzbek title required). Empty sections are not shown on the site; HTML is sanitised on the backend. Text from the old site (uzswlu.uz) was split into sections: faculties — by migration (`seed_data/faculty_sections.json`), departments — by HEMIS department name (`seed_data/department_sections.json`, `python manage.py fill_department_info`; runs on container start and after HEMIS sync, once per department — what the admin deletes does not come back).

### What happens when the backend is down

`server/utils/last-good.ts` — the “last good response”: when the backend fails, the site shows the last successful GET response for `NUXT_STALE_IF_ERROR_SECONDS`, and for `NUXT_BACKEND_COOLDOWN_SECONDS` after the failure it does not hit the backend. During that time, data without an old copy (a page never opened) returns 503 at once instead of waiting — the page does not hang, the content area is empty; this applies only when the backend cannot be reached at all (network/timeout, 502/503/504), a 500/429 from one endpoint does not block other requests. With such a 503, the top of the page shows the “Sayt vaqtinça yangilanmoqda” message and a “Qayta yuklaş” button (`components/MaintenanceNotice.vue`, `composables/useMaintenance.ts`), and the page itself is returned with 503 + `Retry-After: 60` + `no-store` (`plugins/maintenance.server.ts`) — if nginx has a full cached copy of the page it serves that, and an incomplete page is never cached. The error page (`error.vue`) shows the same text on 503. Media (`/media/…`) is served through the site with caching (`media-cache.ts`).

### If the API contract changes

`frontend/docs/openapi.yaml` is the **single contract** for frontend and backend. After changing it: update `shared/types/api.ts`, refresh the backend copy (`cd backend && python manage.py build_docs`) and run `python manage.py test tests.api` ([05-swagger](05-swagger.md)).

## Admin panel — `admin/` (Vue 3 + Vite)

### Running it

```bash
cd admin && npm install && npm run dev      # http://localhost:5173
npm run typecheck                           # vue-tsc --noEmit
npm run build                               # typecheck + vite build (also in CI)
```

| Variable | What |
|---|---|
| `BACKEND_URL` | Vite proxy address (default `http://localhost:8000`; in Docker `http://backend:8000`) |
| `ADMIN_PORT` | admin port (default 5173) |
| `VITE_MEDIA_BASE`, `VITE_SITE_URL` | where the browser opens images and the site from |

`/api` requests go to the backend through Vite (so cookies work from one origin). If the admin is on another address, it **must** be in `TRUSTED_ORIGINS` in the backend `.env`.

### What is where

Pages and who sees them: [reference → Admin panel sahifalari](../reference.md).

| Task | File |
|---|---|
| New page | `src/pages/XxxPage.vue` + a route in `src/router.ts` (`meta.roles` or `superOnly`) + a menu item in `components/AppSidebar.vue` |
| Backend request | `src/lib/api.ts` (`api.get/post/patch`) — **only through it** (no direct `fetch`). Timeout 30 s (file upload 2 min), an HTML/502 response becomes a readable message, 401 leads to session expiry |
| Session expiry, unsaved work | `src/lib/session.ts`, `components/SessionExpiredModal.vue`: if the user typed nothing — to the sign-in page; if they were typing (`trackUnsaved(dirty)` or wrote in a field) — the page stays, “Sign in again” opens in a new window, and after signing in “Save” is pressed again |
| Sign-in state, role check | `src/lib/auth.ts` |
| A field in 4 languages | `components/I18nFields.vue`, `LangTabs.vue` |
| Text editor | `components/RichEditor.vue` (TipTap) |
| Post publish time (now / date from the text / a set time) | `pages/PostEditPage.vue`; finding a date in the text — `src/lib/textdate.ts` (`detectPostDate`): Uzbek (Latin, Cyrillic), Russian, English, Chinese and the forms `20.10.2026`, `2026-10-20`; no year → current year (last year if it would be in the future), no time → 09:00, no day → the 1st. A future time means scheduling (`Post.visible`: `published_at <= now`; when the time comes, `nightly` refreshes the site cache within ~15 s ([08](08-hemis-kesh.md))). Tests: `admin/scripts/test-api.mts` (section 11) |
| The “Saved” notification | `src/lib/toast.ts`, `components/AppToaster.vue` — called by `api.ts` after a successful save/delete |
| Choosing an image/file | `MediaPicker.vue`, `ImageField.vue`, `PdfAttachments.vue` |
| Styles | `src/styles.css` (Tailwind 4; the global `cursor: pointer` rule for buttons is here) |

> **Hiding by role is only a convenience.** Hiding a page from the menu is not security — the real permission is in the backend (`apps/panel/collections.py`). When you add a section, keep both in line ([03-ruxsatlar](03-ruxsatlar.md)).
