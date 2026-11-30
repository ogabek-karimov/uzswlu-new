# 12. How do I: recipes for extending the code

Each recipe: **what you change → in which file → what you check**. Always at the end: `cd backend && python manage.py test` and (if the docs are affected) `python manage.py build_docs`.

## A new admin collection (for example “New section”)

1. **Model**: in the right app (`backend/apps/<app>/models.py`); for texts a 4-language `JSONField` (`apps/core/fields.py`, `LANGS`). Then `python manage.py makemigrations`.
2. **Collection class**: `backend/apps/panel/collections.py` — inherit from `Collection`: `slug`, `model`, `access` (who can do what), `out()` (model → JSON), `write()` (JSON → model), if needed `can()`/`scope()` (an object-level rule) and `rules` (text for Swagger).
3. **Register it**: in `REGISTRY` at the end of the same file. No separate URL is written — `/api/cms/<slug>` works automatically.
4. **Admin page**: `admin/src/pages/<Name>Page.vue`, `admin/src/router.ts` (`roles`/`superOnly`) and the menu.
5. **Test**: add an example to `backend/tests/panel/test_collections.py`, and for permissions to `tests/security/test_access_control.py`.
6. **Check**: the role table (`docs/reference.md`) updates itself — run `build_docs`; Swagger (`/api/docs/?role=editor`) shows the new operations.

## Adding a field to an existing model

1. Field on the model → `makemigrations` → `migrate`.
2. Add it to the collection’s `out()` and `write()` methods (`apps/panel/collections.py`). For text — HTML sanitising through `core/html.py`.
3. If the public site needs it: `apps/api/builders.py` (response shape) and `frontend/docs/openapi.yaml` + `frontend/shared/types/api.ts` (the contract). Contract test: `tests/api/test_contract.py`.
4. Admin form: the matching `admin/src/pages/*Page.vue`.

## A new public API endpoint

1. View: `backend/apps/api/views.py` (or `staff.py` — for the cabinet). For a list/GET, `CachedGetMixin` (`apps/api/common.py`) gives caching.
2. Address: `backend/apps/api/urls.py`.
3. Set `throttle_scope` (`public`, `search`, `appeals`, …) — the list is in `settings.py → DEFAULT_THROTTLE_RATES`. If you need a new category, add it there and `THROTTLE_<NAME>` to `.env.example`.
4. Swagger description with `@extend_schema` (`tags`, `summary`).
5. Site side: `frontend/server/api/…` (the browser calls this) and types in `frontend/shared/types/api.ts`.
6. Test: `tests/api/test_flows.py` (flow), `tests/api/test_swagger.py` (is it in the docs).
7. **Security**: if an object is returned by ID — add a “someone else’s record” test like the ones in `tests/security/test_data_theft.py`.

## A new site page

1. `frontend/app/pages/<name>.vue` — inside, **`useSeo({ title: () => t('…'), description: () => t('…') })`** (with an image — `image`). For a private page — `noindex: true`.
2. Texts — into `i18n/locales/{uz,ru,en,zh}.json`, **all four** (checked by `npm run test:pages`).
3. If it appears in the menu — the backend menu; internal menu links get into `sitemap.xml` automatically. If it is not in the menu — add it to `FIXED` in `server/routes/sitemap.xml.ts`.
4. `cd frontend && npm test`.

## A new language (for example `kk`)

1. Backend: `apps/core/fields.py` → `LANGS`.
2. Site: `frontend/nuxt.config.ts` → `i18n.locales` and `frontend/i18n/locales/kk.json` (a copy of `uz.json`).
3. Admin: the 4-language fields (`admin/src/components/LangTabs.vue`) take the language list — check that file.
4. Existing records have the new language empty; `HIDE_UNTRANSLATED_POSTS` hides untranslated posts.

## A new role

1. `backend/apps/accounts/models.py` → `ROLES` (+ a migration; the `role` field is 12 characters long).
2. `backend/apps/panel/collections.py` → a role set (like `EDITORS`, `SDG`) and the `access` of the collections it needs.
3. `admin/src/router.ts` — into the page’s `roles`; menu visibility.
4. Tests: `tests/security/test_access_control.py`, `tests/security/test_jwt_roles.py`.
5. `build_docs` — the role × collection table is updated.

## Changing a rate limit

In `.env`, `THROTTLE_<NAME>=count/period` (`sec`, `min`, `hour`, `day`), then restart the backend: `docker compose restart backend`. The list: [reference → Sozlamalar](../reference.md).

## Resetting the superadmin password

```bash
docker compose exec backend python manage.py changepassword superadmin
```

If the superadmin is gone (for example everything was deleted): only when there are **no** users does `seed_demo --first-run` create a new one from the `SUPERADMIN_*` settings; otherwise set an existing user’s `role` to `superadmin` through `manage.py shell`.

## A new command (`manage.py`)

`backend/apps/<app>/management/commands/<name>.py` — a `BaseCommand`; **always** write the `help` text: the command table in `reference.md` is generated from it. Then `build_docs`.

## A new nightly job

Add it to the `TASKS` list in `backend/apps/core/nightly.py` (order matters: the backup comes first). Check that a job error does not stop the others (examples in `tests/hemis/…`, `tests/core/test_backup.py`).

## A new `.env` setting

1. In `settings.py`, `env('NAME', 'default')` (or `env_bool`, `env_list`).
2. Add it to `backend/.env.example` with a comment.
3. `build_docs` — the “Sozlamalar” table updates itself.

## A new test

- File: `backend/tests/<area>/test_<name>.py`; base classes in `tests/support.py` (`Base`, `SeededTestCase`, `jwt_for`, `api`, `loose`).
- A slow test gets `@tag('slow')`.
- Just one test: `python manage.py test tests.panel.test_collections.NomTest.test_x`.
- More: [06-testlar](06-testlar.md).

## A new handbook page

Write `docs/NN-nom.md`, put a translation with the same name in `docs/ru/` and `docs/en/` → add it to the “Document map” of all three `README.md` files → `cd backend && python manage.py build_docs`. Links, file paths and the presence of translations are checked by a test. When you change an existing handbook section, update its ru/en copy too.

## Next step

If something goes wrong: [11-muammolar](11-muammolar.md).
