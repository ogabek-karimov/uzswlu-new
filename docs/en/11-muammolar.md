# 11. Troubleshooting: error → cause → fix

First look at the **log**: `docker compose logs --tail=100 backend` (or `nightly`, `frontend`, `admin`, `db`). Status: `docker compose ps`.

## An admin changed something but the site shows old data

The usual cause was the nginx cache: `/api/…` responses (site data, home page blocks) were stored in nginx. Now `/api/` runs without the nginx cache (`deploy/nginx/uzswlu.conf.template`); for the new config run `docker compose -f docker-compose.prod.yml up -d --build nginx` once. If it still looks old: `docker compose -f docker-compose.prod.yml exec nginx sh -c "rm -rf /var/cache/nginx/site/* && nginx -s reload"`, then `Ctrl+Shift+R` in the browser. To tell the layers apart: `curl.exe -s -D - -o NUL "http://localhost:8080/api/site?lang=uz"` — `X-Cache: HIT` means the nginx cache.

## `502 Bad Gateway` (after rebuilding the backend or frontend)

The old nginx config remembered the backend/frontend IP **once** at start-up: when `docker compose up -d --build backend` recreated the container and the IP changed, nginx went to the old address and returned `502`. In the current config (`deploy/nginx/uzswlu.conf.template`) the names are re-resolved through Docker DNS every 5 seconds, so this fixes itself. If an old nginx container is still running (the new config was not picked up): `docker compose -f docker-compose.prod.yml up -d --build nginx` or `restart nginx`. Check: `curl -i http://api.localhost:8080/healthz` → `200`.

## Start-up

| Symptom | Cause | Fix |
|---|---|---|
| `ports are not available: ... 8000` | the port is busy (often `netsh portproxy` or another program) | `netstat -ano \| findstr ":8000"`; root `.env` → `BACKEND_PORT=3001`, `backend/.env` → `PUBLIC_SERVER_URL=http://localhost:3001` |
| `docker-entrypoint.sh: no such file or directory` | Windows CRLF | `.sh` files must be LF (`.gitattributes` exists); `git add --renormalize .` and rebuild |
| `backend` always `unhealthy` | migration/DB error | `docker compose logs backend`; make the database password equal in `.env.docker` and `backend/.env` (`DATABASE_URL`) |
| `password authentication failed` | `pgdata` was created with an old password | restore the password or (if you do not need the data) `docker compose down -v` ⚠️ — **back up first!** |
| The site opens but the data is sample data | `NUXT_API_BASE` is empty → mock | in `frontend/.env` set `NUXT_API_BASE=http://backend:8000` |
| My code change does not show | the container is old; or libraries changed | `docker compose up -d --build <service>` |

## Site SEO

| Symptom | Cause | Fix |
|---|---|---|
| `localhost` in canonical/sitemap | `NUXT_PUBLIC_SITE_URL` is not set and nginx does not pass `Host` | `frontend/.env` → `NUXT_PUBLIC_SITE_URL=https://domain`, nginx → `proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme;`; restart the site container |
| `sitemap.xml` empty or short | the backend was down (a failing source is skipped), cache 1 hour | check the backend; it refreshes after 1 hour; log: `[sitemap]` |
| Telegram preview old/missing | Telegram keeps its own cache | send the link to `@WebpageBot` |

## Site language

| Symptom | Cause | Fix |
|---|---|---|
| After switching the language the page stays in the old one and changes only on refresh | an old version or the browser cache (bfcache) | the language button loads the whole page (`LangSwitcher.vue`); `plugins/locale-guard.client.ts` reloads once if the address prefix and the language differ. If the server runs an old build, deploy the new one |
| Switching the language is slow | the page is not cached, SSR | when the menu opens or the pointer reaches the button, the other languages are prefetched (Speculation Rules, `LangSwitcher.vue: warm`) |
| An external site (lex.uz, hemis, student) opens in another language | the external site picks its own language | `app/utils/externalLang.ts` (`PREFIX_SITES`) — the link is adapted to the current language; if a new site accepts the language in its address, add it to the list. Sites that take the language only from the browser language (for example philmatt.uzswlu.uz) cannot be fixed from our side — their admins must make `uz` the default |

## Admin panel

| Symptom | Cause | Fix |
|---|---|---|
| “Session expired” window | the JWT expires after 8 hours | **What you typed is kept.** “Sign in again” → sign in in the new window → come back to this window and press “Save” |
| “The server is temporarily not responding (502/504)” | the backend/nginx is not running | `docker compose ps`, `logs backend` |
| “The server did not respond (timed out)” | the request took longer than 30 s (upload 2 min) | internet/backend load; reduce the image size |

## Sign-in and permissions

| Symptom | Cause | Fix |
|---|---|---|
| Cannot sign in to the admin panel, “locked” | 5 wrong attempts → 15-minute lockout | wait 15 minutes, or the superadmin: Users → “Unblock” |
| Forgot the superadmin password | — | `docker compose exec backend python manage.py changepassword superadmin` |
| Lost the 2FA device | neither the phone nor the backup codes | superadmin: Users → the “2FA” button on the user’s row (turns it off, the user sets it up again). If it is the superadmin themself — on the server: `manage.py shell -c "from apps.accounts.models import User; u=User.objects.get(username='NOM'); u.totp_enabled=False; u.totp_secret=''; u.recovery_hashes=[]; u.save()"` |
| `401` on the public API | `API_TOKEN` does not match | backend `API_TOKEN` = frontend `NUXT_API_TOKEN` |
| `401` on the admin API | the JWT expired (8 hours) or you were signed out | sign in again |
| `403` + “Origin” | the request came from an address not in `TRUSTED_ORIGINS` | add the domain to `TRUSTED_ORIGINS` (exact `https://…`, no trailing `/`) |
| `403` on another faculty’s data | the user is limited by `scope` | [03-ruxsatlar](03-ruxsatlar.md): change the scope |
| An editor does not see the “Users” section | it is `superadmin`-only | normal; the role table — [reference](../reference.md) |

## Requests and load

| Symptom | Cause | Fix |
|---|---|---|
| `429 Too Many Requests` for everyone at once | `NUM_PROXIES=0`, behind nginx everyone is one IP | `NUM_PROXIES=1` |
| `429` for one user | really many requests | raise `THROTTLE_*` ([08-hemis-kesh](08-hemis-kesh.md)) or clear the cache |
| `413` | larger than the body/file limit | `DATA_UPLOAD_MAX_MEMORY_SIZE`, `BODY_LIMITS`/`UPLOAD_LIMITS`, nginx `client_max_body_size` |
| `415` | a `Content-Type` that is not allowed | send JSON/multipart |
| Slow responses | cache off or a single process | `PUBLIC_CACHE_SECONDS`, `REDIS_URL`, `WEB_CONCURRENCY` |

Clearing the cache: `docker compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.clear()"`.

## HEMIS

| Symptom | Cause | Fix |
|---|---|---|
| Data is stale | the nightly sync did not run | Dashboard (HEMIS card); `docker compose logs nightly`; `sync_hemis --force` |
| `sync_hemis` fails | wrong URL/token or HEMIS is down | `HEMIS_API_URL`, `HEMIS_API_TOKEN`; the site keeps working from the old copy |
| The faculty/department list is empty | `HEMIS_FACULTY_TYPES`/`HEMIS_CHAIR_TYPES` do not match | check the HEMIS unit type codes |
| A faculty’s dean’s office is empty | HEMIS data not synced yet | fills itself after the next sync (`sync_hemis --force`) |
| `nightly` is not running | the container crashed | `docker compose up -d nightly`; run `run_nightly` by hand |

## Backups

| Symptom | Cause | Fix |
|---|---|---|
| `backup --status` ≠ 0 | the last backup is older than `BACKUP_MAX_AGE_HOURS` (36 h) | `docker compose logs nightly`; `backup` by hand; is the disk full (`df -h`) |
| `pg_dump: not found` | `postgresql-client` is missing in the container | `docker compose build backend` (it is in the Dockerfile) |
| `restore` refused | no `--yes` or a damaged archive | `--yes`; check the file’s integrity in `backup --list` |
| Disk full | `backups/` grew | `backup --plan` (what will be deleted), reduce `BACKUP_KEEP_*`, `backup --prune` |

More: [07-zaxira](07-zaxira.md).

## Tests

| Symptom | Fix |
|---|---|
| `test_docs` failed: “reference.md is stale” | `cd backend && python manage.py build_docs` and commit the result |
| `test_docs`: “link/path not found” | fix the file/anchor name in the document |
| `test_docs`: “translation missing” | every guide `docs/NN-*.md` needs a copy in `docs/ru/` and `docs/en/` |
| PostgreSQL tests do not connect | check `TEST_DATABASE_URL=postgres://…` ([06-testlar](06-testlar.md)) |
| The `/panel/stats` test is skipped on SQLite | normal: it is PostgreSQL-only |

## When nothing helps

1. `docker compose logs --since 30m backend > log.txt` — the exact error text.
2. `docker compose exec backend python manage.py check` — settings warnings.
3. `python manage.py showmigrations | grep "\[ \]"` — any unapplied migrations.
4. Back to the last working state: `restore` via [07-zaxira](07-zaxira.md).
