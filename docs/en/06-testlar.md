# 6. Tests

## The quickest way

| Goal | Command |
|---|---|
| **All** tests (backend + frontend + admin type check) | `scripts/test.sh` · Windows: `.\scripts\test.ps1` |
| Fast set (without the slow ones) | `scripts/test.sh --fast` · `.\scripts\test.ps1 -Fast` |
| Backend only | `cd backend && python manage.py test --parallel` (≈ 30 s) |
| Backend, fast | `python manage.py test --parallel --exclude-tag=slow` (≈ 7 s) |
| One package / file / test | `python manage.py test tests.security` · `tests.security.test_files` · `tests.security.test_files.PdfTests.test_active_content_rejected` |
| Frontend (all) | `cd frontend && npm test` = `test:last-good` (old response when the backend is down, media cache) + `test:seo` (sitemap, robots, links) + `test:pages` (`useSeo` on every page, `<img alt>`, keys equal in 4 languages) + `test:external-lang` (external site languages) |
| Admin (API layer + source rules) | `cd admin && npm test` (timeout, 401, HTML error; no `console.log`/`any`, routes, ≤ 500 lines) |
| Admin (type check + build) | `cd admin && npm run typecheck` · `npm run build` |

Tests are **hermetic**: `manage.py test` picks `config.settings_test` itself — `.env` is not read, the database is in-memory SQLite, the cache is in-process, `MEDIA_ROOT`/`PRIVATE_ROOT`/`BACKUP_DIR` are a temporary folder (real files are never touched), automatic backup is off.

## With PostgreSQL

`/panel/stats` works only on PostgreSQL, so CI tests both databases.

```bash
cd backend
TEST_DATABASE_URL=postgres://uzswlu:parol@localhost:5432/uzswlu python manage.py test --parallel
```

Inside Docker: `requirements-dev.txt` (PyYAML, coverage, pip-audit) is not in the image — first `docker compose exec backend pip install -r requirements-dev.txt`.

## Coverage

```bash
cd backend && pip install -r requirements-dev.txt
coverage run manage.py test && coverage report --skip-empty --show-missing --include='apps/*'
```

## Test map

What each file checks and how many tests it has — a generated table: [reference → Backend testlari xaritasi](../reference.md). In short:

| Folder | What |
|---|---|
| `backend/tests/api/` | public API: the contract (`openapi.yaml`), flows, Swagger completeness |
| `backend/tests/panel/` | admin API: every collection (read → PATCH → copy → delete), pagination, SPA requests |
| `backend/tests/security/` | security: role matrix, IDOR, JWT, 2FA, files, attack simulation, cache pressure |
| `backend/tests/hemis/` | HEMIS load control (schedule, pause, circuit breaker, lock) |
| `backend/tests/core/` | backup/restore/retention policy, **docs** (`test_docs.py`) |
| `frontend/scripts/test-*.mts` | “last good response”, media cache, SEO, pages, external links (Node, no framework) |

Tests tagged `slow` (>2 s or very many requests) are skipped with `--exclude-tag=slow`.

## Writing a new test

- An empty database is enough: `tests.support.Base` (2 users, 2 faculties, 2 departments — very fast).
- Sample data needed: `SeededTestCase` (once per class; has `self.superadmin`).
- Panel sign-in: `jwt_for('ed')` (a Bearer header) or `self.client.force_login(user)`; request: `api('get', url, headers)`.
- If a test with many logins hits the limit (429) — `@loose('login')`.
- Put `@tag('slow')` on a slow class.
- In file tests, build samples in code (`tests/security/test_files.py`: `pdf()`, `ooxml()`, `png()`).
- For a test that writes to the database and checks files or backups, use `TransactionTestCase` (example: `tests/core/test_backup.py`).
- Instead of `time.sleep`, control time (the `now=` parameter or `override_settings`).

More: [`backend/tests/README.md`](../../backend/tests/README.md).

## CI (GitHub Actions)

`.github/workflows/ci.yml` — on a push to the `azik` branch and on every pull request:

| Job | What it does |
|---|---|
| `backend` | `makemigrations --check` (migrations match the models), tests + coverage — in a **SQLite and PostgreSQL 16** matrix, `build_docs --check` (docs are not stale) |
| `frontend` | `npm ci`, `npm test`, `npm run build` |
| `admin` | `npm ci`, `npm test`, `npm run build` (`vue-tsc` + `vite build`) |
| `audit` | `pip-audit`, `npm audit` — for information (does not fail the build) |

When CI is red, first see **which job** failed: migrations → you changed a model and did not run `makemigrations`; docs → `cd backend && python manage.py build_docs` and commit; a type error → `cd admin && npm run typecheck`.
