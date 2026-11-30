# UzSWLU project — handbook

This is the **single entry point** for the project: “where do I find what” and “what do I use to run / check / manage it”. To search, open [index.html](../index.html) in a browser (`/` or `Ctrl+K` — search; spellings such as `o‘`/`o'`/`ö`, `ch`/`ç` are treated as equal, typos are corrected, ↑ ↓ and Enter jump to a result, a search can be shared with `?q=word`; language — the UZ / RU / EN buttons).

> The project has three parts: the **site** (`frontend/`, Nuxt), the **admin panel** (`admin/`, Vue) and the **backend** (`backend/`, Django + DRF + PostgreSQL). Everything starts with one Docker Compose command.

| What | Address (local) | Folder |
|---|---|---|
| Site (4 languages: uz, ru, en, zh) | http://localhost:3000 | `frontend/` |
| Admin panel | http://localhost:5173 (sign-in: `/kirish`) | `admin/` |
| Backend API | http://localhost:8000/api/ | `backend/` |
| Swagger (API docs) | http://localhost:8000/api/docs/ (production: https://api.uzswlu.uz/api/docs/) | `backend/apps/api/swagger.py` |
| PostgreSQL | `localhost:5433` | Docker volume `pgdata` |

## Quick find: “I want to …”

### Running and daily work

| Goal | Command / place | Details |
|---|---|---|
| Start everything | `docker compose up -d` | [01-boshlash](01-boshlash.md) |
| See what is running | `docker compose ps` | [01-boshlash](01-boshlash.md) |
| Look for an error (logs) | `docker compose logs -f backend` | [11-muammolar](11-muammolar.md) |
| Stop (data is kept) | `docker compose down` | [01-boshlash](01-boshlash.md) |
| Port is busy, the site does not open | root `.env` → `BACKEND_PORT=3001` | [11-muammolar](11-muammolar.md) |
| Forgot the superadmin password | `docker compose exec backend python manage.py changepassword superadmin` | [11-muammolar](11-muammolar.md) |

### Sign-in, roles, permissions

| Goal | Where | Details |
|---|---|---|
| Who can do what (role table) | `docs/reference.md` → “Rol × kolleksiya” | [03-ruxsatlar](03-ruxsatlar.md) |
| Add a staff member/editor | Admin panel → Users | [03-ruxsatlar](03-ruxsatlar.md) |
| Unblock a user | Users → “Unblock” | [11-muammolar](11-muammolar.md) |
| Enable / require 2FA | Profile; `REQUIRE_2FA_ROLES` | [03-ruxsatlar](03-ruxsatlar.md) |
| Bind a faculty admin to one faculty | User → “access scope” (`scope`) | [03-ruxsatlar](03-ruxsatlar.md) |
| Token types (JWT, API_TOKEN, staff session) | `apps/panel/jwt.py`, `apps/api/common.py` | [03-ruxsatlar](03-ruxsatlar.md) |

### API and Swagger

| Goal | Where | Details |
|---|---|---|
| Try the API in a browser | http://localhost:8000/api/docs/ | [05-swagger](05-swagger.md) |
| See only the operations of your role | Swagger → choose a role (`?role=editor`) | [05-swagger](05-swagger.md) |
| Sign in to the admin API from Swagger | `/api/cms/users/login` → token → **Authorize** | [05-swagger](05-swagger.md) |
| Site API contract (frontend ↔ backend) | `frontend/docs/openapi.yaml` | [05-swagger](05-swagger.md) |
| List of all URLs | `docs/reference.md` → “Manzillar” | [reference](../reference.md) |

### Tests and quality

| Goal | Command | Details |
|---|---|---|
| All tests (backend + frontend + admin) | `scripts/test.sh` (Windows: `scripts\test.ps1`) | [06-testlar](06-testlar.md) |
| Backend only, fast | `cd backend && python manage.py test --parallel --exclude-tag=slow` | [06-testlar](06-testlar.md) |
| Security tests | `python manage.py test tests.security` | [04-xavfsizlik](04-xavfsizlik.md) |
| Test against PostgreSQL | `TEST_DATABASE_URL=postgres://… python manage.py test` | [06-testlar](06-testlar.md) |
| Are the production settings right | `python manage.py check` | [04-xavfsizlik](04-xavfsizlik.md) |
| Vulnerable libraries | `pip-audit -r requirements.txt`, `npm audit` | [04-xavfsizlik](04-xavfsizlik.md) |

### Backups

| Goal | Command | Details |
|---|---|---|
| Take a backup now | `docker compose exec backend python manage.py backup` | [07-zaxira](07-zaxira.md) |
| List backups and what will be deleted | `backup --list` / `backup --plan` | [07-zaxira](07-zaxira.md) |
| Pin a backup before a big change | `backup --pin FILE` | [07-zaxira](07-zaxira.md) |
| Find and restore the state at a date | `backup --find 2026-08-15` → `restore 2026-08-15 --yes` | [07-zaxira](07-zaxira.md) |
| Is the backup fresh (monitoring) | `backup --status` | [07-zaxira](07-zaxira.md) |

### HEMIS, cache, load

| Goal | Where | Details |
|---|---|---|
| Connect HEMIS | `backend/.env` → `HEMIS_API_URL`, `HEMIS_API_TOKEN` | [08-hemis-kesh](08-hemis-kesh.md) |
| When HEMIS was last updated | Admin panel → Dashboard (HEMIS card) | [08-hemis-kesh](08-hemis-kesh.md) |
| Update HEMIS manually | `python manage.py sync_hemis --force` | [08-hemis-kesh](08-hemis-kesh.md) |
| Change request limits | `.env` → `THROTTLE_*` | [08-hemis-kesh](08-hemis-kesh.md) |
| Clear the cache | `python manage.py shell -c "from django.core.cache import cache; cache.clear()"` | [08-hemis-kesh](08-hemis-kesh.md) |

### Writing code

| Goal | Where | Details |
|---|---|---|
| Which file does what | `docs/reference.md` → “Backend fayllar xaritasi” | [02-tuzilma](02-tuzilma.md) |
| Add a collection, field, endpoint, language, role | — | [12-qanday-qilaman](12-qanday-qilaman.md) |
| Add a site or admin page | `frontend/app/pages/`, `admin/src/pages/` | [09-front-admin](09-front-admin.md) |
| What a setting (`.env`) does | `docs/reference.md` → “Sozlamalar” | [reference](../reference.md) |

### Deploying to a server

| Goal | Where | Details |
|---|---|---|
| Pre-deployment checklist | — | [10-server](10-server.md) |
| nginx setup (media, headers) | — | [10-server](10-server.md) |
| Update and rollback procedure | — | [10-server](10-server.md) |

## Document map

1. [01-boshlash](01-boshlash.md) — installation, first sign-in, daily commands
2. [02-tuzilma](02-tuzilma.md) — folders, architecture, data flow, cache layers
3. [03-ruxsatlar](03-ruxsatlar.md) — roles, sign-in types, 2FA, how to check permissions
4. [04-xavfsizlik](04-xavfsizlik.md) — threat → protection → code → test, checks, incident response
5. [05-swagger](05-swagger.md) — Swagger, per-role view, contract
6. [06-testlar](06-testlar.md) — running tests, map, CI
7. [07-zaxira](07-zaxira.md) — backups, restore, scenarios
8. [08-hemis-kesh](08-hemis-kesh.md) — HEMIS, nightly jobs, cache, load protection
9. [09-front-admin](09-front-admin.md) — site and admin panel code
10. [10-server](10-server.md) — deploying to a server
11. [11-muammolar](11-muammolar.md) — error → cause → fix
12. [12-qanday-qilaman](12-qanday-qilaman.md) — recipes for extending the code
13. [13-yangiliklar](../13-yangiliklar.md) — **what changed** (by date, written after every change; Uzbek only)
14. [reference](../reference.md) — **generated from code**: role table, URLs, commands, settings, tests, file map (Uzbek only)

Older in-depth documents: [`backend/README.md`](../../backend/README.md) (HEMIS, security, files), [`backend/tests/README.md`](../../backend/tests/README.md), [`frontend/README.md`](../../frontend/README.md).

## How this document is updated

- **After every change** an entry is added to [13-yangiliklar](../13-yangiliklar.md) (rule: the root `CLAUDE.md`).
- `docs/*.md` — written by hand (main language — Uzbek); translations live in `docs/ru/` and `docs/en/` with the same file names. A new guide: `NN-name.md` (the number sets the order) in all three folders and in the map above.
- `docs/reference.md` and `docs/index.html` — **generated**: `cd backend && python manage.py build_docs`.
- Tests keep the docs current (`backend/tests/core/test_docs.py`): links, `manage.py` commands, existence of `backend/…` paths, `reference.md` matching the code, and a translation for every guide are checked. If you change the code and forget `build_docs`, CI fails.
