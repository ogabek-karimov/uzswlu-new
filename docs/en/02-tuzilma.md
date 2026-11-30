# 2. Structure: folders, architecture, data flow

## Repository map

| Folder / file | What | Entry point |
|---|---|---|
| `backend/` | Django 5.2 + DRF: API, admin panel API, HEMIS, backups | `backend/manage.py`, `backend/config/settings.py` |
| `frontend/` | Nuxt 4 site (Tailwind 4, 4 languages) + Nuxt server layer | `frontend/nuxt.config.ts`, `frontend/app/pages/` |
| `admin/` | Vue 3 admin panel (Vite, Tailwind 4, TipTap editor) | `admin/src/router.ts`, `admin/src/pages/` |
| `docs/` | this handbook | `docs/README.md`, `docs/index.html` |
| `scripts/` | all tests in one command: `test.sh`, `test.ps1` | — |
| `docker-compose.yml` | local environment: db, backend, nightly, frontend, admin | — |
| `.github/workflows/ci.yml` | CI: backend (SQLite+PostgreSQL), frontend, admin, audit, docs | — |
| `.env.docker.example`, `backend/.env.example`, `frontend/.env.example` | sample settings | — |
| `backend/seed_data/` | initial content and a sample HEMIS snapshot | the `seed_demo` command |

## Architecture

```
Browser ──► Nuxt server (frontend :3000) ──► Backend /api/…  ──► PostgreSQL
              │   token (API_TOKEN) lives only here                ▲
              │   last-good-response cache, /media cache           │
              ▼                                                    │
        HTML to the browser                             Admin panel (:5173) ──► Backend /api/cms/…
                                                         (cookie or JWT)
At night: nightly container ──► backup → HEMIS sync → clean-up
                                       └──► HEMIS REST API (only in the quiet window; user requests never reach HEMIS)
```

Main rules:

- **The browser never calls the backend directly** (for the site): `browser → Nuxt server → backend`. `API_TOKEN` lives only on the Nuxt server.
- The **admin panel** reaches the backend through `/api/cms/*`; the Vite dev server proxies `/api` to the backend (so cookies work from one origin). On the server, nginx does this.
- **HEMIS** is read-only and copied only at night. The site and admin read the copy from the database ([08-hemis-kesh](08-hemis-kesh.md)).
- **Content** changed in the admin → database → the public API cache version goes up (`bump_content_version`) → the site gets the new data.

## Data flow: “an admin added a news item → it appeared on the site”

1. The admin panel (`admin/src/pages/PostEditPage.vue`) sends `POST /api/cms/posts` (JWT/cookie + an `Origin` check).
2. `backend/apps/panel/views.py` → role/object permission (`collections.py: can()`), HTML is sanitised (`core/html.py`), the image is converted to WebP (`core/uploads.py`), a version and the activity log are written (`core/activity.py`).
3. `purge_site_cache()` → the public API cache version goes up (if `SITE_PURGE_URL` is set, the site server is notified too; optional).
4. The site requests `GET /api/posts` (`frontend/server/api/posts/…`) → `backend/apps/api/views.py` → `builders.py` builds the response in the contract shape.

## Cache layers (useful when troubleshooting)

| Layer | Where | Lifetime | How it is cleared |
|---|---|---|---|
| Backend public API cache | `apps/api/common.py` (`CachedGetMixin`), Redis or file cache | `PUBLIC_CACHE_SECONDS` (60 s) | automatically when an admin changes something (`bump_content_version`) |
| HEMIS copy (in memory) | `apps/hemis/cache.py` | `HEMIS_CACHE_SECONDS` (300 s) | automatically after a sync |
| Nuxt “last good response” | `frontend/server/utils/last-good.ts` | an old response for up to 3 hours if the backend is down | `NUXT_STALE_IF_ERROR_SECONDS` |
| Nuxt media cache | `frontend/server/utils/media-cache.ts` | temporary | when the server restarts |
| Browser | API `Cache-Control` | ≤ 30 s (token-protected — `private`) | — |
| Rate-limit counters | `core/throttles.py` | the `THROTTLE_*` window | `cache.clear()` |

## Backend apps (`backend/apps/`)

| App | Purpose | Main models |
|---|---|---|
| `core` | shared: media, settings, activity, file safety, middleware, nightly jobs, backups, rate limits | `Media`, `SiteSettings`, `Activity`, `Hit` |
| `accounts` | admin users and staff cabinet sessions | `User`, `StaffSession` |
| `content` | posts (news/announcement/event), slides, leadership, documents, videos, quick services, symbols | `Post`, `Slide`, `Document`, `Video`, `QuickLink`, … |
| `structure` | faculties, departments, staff profiles, programmes, admission, appeals | `Faculty`, `Department`, `StaffProfile`, `Appeal` |
| `pages` | static pages and SDG (sustainable development goals) | `Page`, `SdgGoal` |
| `hemis` | HEMIS client, snapshot, OAuth sign-in, timetable | `HemisSnapshot` |
| `api` | **public** site API, cabinet (`/me`), Swagger | — |
| `panel` | **admin panel** API (`/api/cms/*`), JWT, 2FA, sign-in history, versions | `LoginEvent`, `Version`, `RevokedToken` |

What each file does — a generated table: [reference → file map](../reference.md).

## Frontend (`frontend/`)

| Place | What |
|---|---|
| `app/pages/` | pages (file name = route); language prefix: `/ru`, `/en`, `/zh` |
| `app/components/` | `home/*` home page blocks, `staff/*`, `cabinet/*`, `The*.vue` (header, footer) |
| `app/composables/` | `useSiteData`, `useTrack` (statistics), `useA11y` (for visually impaired users) … |
| `i18n/locales/*.json` | interface texts: `uz`, `ru`, `en`, `zh` |
| `server/api/` | Nuxt server layer: the browser calls it, it calls the backend |
| `server/utils/backend.ts` | backend request + last good response + media link rewriting |
| `server/utils/mock-*.ts` | demo data when `NUXT_API_BASE` is empty |
| `shared/types/api.ts` | API types (same as `frontend/docs/openapi.yaml`) |
| `shared/utils/seo.ts` | sitemap/robots/link building (pure functions; tested by `frontend/scripts/test-seo.mts`) |
| `server/routes/sitemap.xml.ts`, `robots.txt.ts` | `/sitemap.xml` (4 languages) and `/robots.txt` — dynamic |
| `scripts/test-*.mts` | frontend tests (`npm test`) |

## Admin (`admin/`)

| Place | What |
|---|---|
| `src/router.ts` | routes and role-based access (`roles`, `superOnly`) |
| `src/pages/*Page.vue` | each section: Posts, Media, Users, Statistics, SDG … |
| `src/lib/api.ts` | backend requests (`/api/cms/*`) |
| `src/lib/auth.ts` | sign-in state, `me()`, role check |
| `src/components/` | `RichEditor` (TipTap), `MediaPicker`, `ImageField`, `LangTabs` (4 languages) … |
| `vite.config.ts` | `/api` proxy (`BACKEND_URL`), port (`ADMIN_PORT`) |

## Next step

Roles and sign-in: [03-ruxsatlar](03-ruxsatlar.md). Extending the code: [12-qanday-qilaman](12-qanday-qilaman.md).
