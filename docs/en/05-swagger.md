# 5. Swagger and the API contract

## Where

| Address | What |
|---|---|
| http://localhost:8000/api/docs/ | Swagger UI (design: `SWAGGER_THEME=modern` or `classic`) |
| http://localhost:8000/api/redoc/ | ReDoc |
| http://localhost:8000/api/schema/ | OpenAPI 3.1 JSON/YAML |
| `/api/schema/?role=editor` | only the operations allowed for that role |
| http://localhost:8000/api/docs/handbook/ | **Project handbook** (the “Loyiha qo‘llanmasi” section of the Swagger page shows this page in a frame) |

The section bar at the top of the Swagger page has **“Loyiha qo‘llanmasi”**: this is the `docs/` handbook itself (with search and the UZ / RU / EN buttons). It is built by `python manage.py build_docs` and copied to `backend/apps/api/handbook.html` (Docker only has `backend/`), so after editing the handbook run `build_docs` and commit the result (CI checks `--check`). The handbook has the same access as Swagger: with `API_DOCS_PUBLIC=false`, only people signed in to the admin panel.

In production `API_DOCS_PUBLIC=false`: only staff signed in to the admin panel see the docs.

**The server is always production.** Swagger’s “Try it out”, the “Sinash uchun kirish” panel and the curl examples go to `SWAGGER_SERVER_URL` no matter where the page is opened (default: `https://api.uzswlu.uz`, `backend/config/settings.py`). To test a local backend through Swagger, set `SWAGGER_SERVER_URL=http://localhost:8000` in `backend/.env`.

## Trying it in Swagger (admin API)

1. Enter your login and password in the **“Sinash uchun kirish”** panel at the top of the page (and the code if 2FA is on). The token is put into **Authorize → `panelJwt`** automatically.
2. By hand: `POST /api/cms/users/login` → “Try it out” → put the `token` from the response into **Authorize**.
3. Operations your role is not allowed are dimmed; there is an “only what I am allowed” filter.
4. For the public site API: **Authorize → `bearerAuth`** — enter `API_TOKEN` (not needed when `API_TOKEN` is empty). Staff cabinet (`/api/me*`): `userSession` (cookie) or `staffBearer` (token: `manage.py issue_staff_session <hemis_id>`).
5. Each admin operation’s description says which roles can do it (`x-roles`) and the object-level rules (“Qoida: …”).

## How the document is built

| Part | Source | Code |
|---|---|---|
| Public site API (`/api/home`, `/api/posts`…) | **the contract** `frontend/docs/openapi.yaml` (mounted in Docker; otherwise the copy `backend/apps/api/contract/openapi.yaml`) | `apps/api/swagger.py: merge_contract` |
| Admin API (`/api/cms/*`) | **generated** from the collection code (no hand-written list) | `apps/api/swagger_fields.py`, `swagger.py: _expand_admin` |
| Roles (`x-roles`) and the “Rollar” section | **from the roles in the database** (admin → Roles and permissions: roles and permission sets): the real `can()` is called for every role; a new or changed role shows up at once (`x-role-catalog`), and `?role=` accepts those roles | `swagger.py: _probe`, `_tag_roles` |
| Role filter `?role=` | schema postprocessing | `swagger.py: filter_by_role` |
| Page design and sign-in panel | `backend/apps/api/templates/api/swagger_modern.html` | — |

The copy is never updated by hand: `cd backend && python manage.py build_docs` copies it from the contract and takes the version in the Swagger title from the project version (`admin/package.json` → `backend/apps/api/contract/VERSION`). If the copy or the version goes stale, `backend/tests/core/test_docs.py` (and `build_docs --check` in CI) fails — the Swagger on the server never goes out of date.

## What guarantees the docs and code match

- `tests/api/test_swagger.py` — **every** endpoint/operation that works in the code is in the docs (you cannot add one and forget the docs).
- `tests/security/test_role_matrix.py` — the roles in Swagger are compared with real responses (if the docs say “allowed”, the server does not return 403, and vice versa).
- `tests/api/test_contract.py` — real API responses match the `openapi.yaml` schema (4 languages × every endpoint) — tagged `slow`.

## How do I …

| Goal | Way |
|---|---|
| Make a new admin collection appear in Swagger | add it to `collections.py` and it appears; `tests.api.test_swagger` checks it |
| Change a public endpoint’s description | edit `frontend/docs/openapi.yaml` (the single contract for frontend and backend), then `build_docs` |
| Change how Swagger looks | `SWAGGER_THEME=classic` or `swagger_modern.html` |
| See all addresses in a table | [reference → Manzillar](../reference.md) |
