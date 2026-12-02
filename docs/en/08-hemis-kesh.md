# 8. HEMIS, nightly jobs, cache and load protection

## The main idea

**A user request never reaches HEMIS.** A copy of HEMIS is taken **at night**, in a quiet window, and written to the database (`HemisSnapshot`); the site and admin panel read only that copy. The only exception is signing in through HEMIS (OAuth), and it is limited too.

## Nightly jobs (the `nightly` service)

The `nightly` container in `docker compose` runs `python manage.py run_nightly` permanently (no cron/Celery needed). Every day at `HEMIS_SYNC_AT` (+ a random delay), inside the quiet window, it runs **in order** (if one fails, the rest continue):

**Scheduled content (all day):** while waiting, the same process checks every ≤15 s: when a scheduled post's publish time, an event's start/end or a carousel slide's display window arrives, the site cache is refreshed at once (`apps/content/scheduled.py`). It shows on the site within ~15–20 s (previously when the caches expired — 1–1.5 minutes). If the `nightly` container is not running, the content still appears, just later.

| Job | What it does |
|---|---|
| `backup` | backup → verify → remove old ones ([07-zaxira](07-zaxira.md)) |
| `hemis` | HEMIS sync (skipped when `HEMIS_API_URL` is empty) |
| `sessions` | clean up expired staff sessions and revoked JWTs |
| `login_events` | sign-in history older than `LOGIN_EVENT_RETENTION_DAYS` (365) |
| `hits` | site statistics older than `HIT_RETENTION_DAYS` (730) |

| Goal | Command |
|---|---|
| Everything once, now | `python manage.py run_nightly --once` |
| One job | `python manage.py run_nightly --once --only backup` (`hemis`, `sessions`, …) |
| Forced, outside the window | `… --force` |
| HEMIS only | `python manage.py sync_hemis` (refuses during the day; possible with `--force`) |
| See the result | `docker compose logs nightly` |

Rules: after a restart the sync does **not start immediately**; work never starts outside the quiet window; if HEMIS fails it is retried every 20 minutes until the window ends, at most 3 times; two syncs never run at once (a lock in the database); on error the previous copy is kept.

## Connecting HEMIS

`backend/.env`:

```
HEMIS_API_URL=https://hemis.<universitet>.uz/rest/v1
HEMIS_API_TOKEN=...
HEMIS_FACULTY_TYPES=11     # department-list → structureType.code (check at your university)
HEMIS_CHAIR_TYPES=12
```

While it is not connected, `backend/seed_data/hemis-snapshot.json` (sample data) is used — the admin panel shows “HEMIS hali ulanmagan — namuna ma’lumot”.

Load rules (all in `.env`, defaults in [reference → Sozlamalar](../reference.md)):

| Variable | Meaning |
|---|---|
| `HEMIS_SYNC_AT` / `HEMIS_SYNC_JITTER_MINUTES` | every day from this time, + a random delay (a different minute each day) |
| `HEMIS_SYNC_WINDOW` | HEMIS is contacted only in this window (by `TIME_ZONE`) |
| `HEMIS_REQUEST_DELAY` | pause between two requests |
| `HEMIS_MAX_REQUESTS` | request budget for one sync |
| `HEMIS_MAX_CONSECUTIVE_FAILURES` | stops after this many errors in a row (waits for `Retry-After` on `429/503`) |
| `HEMIS_OAUTH_GLOBAL_PER_MIN` | HEMIS sign-in: a shared limit for all IPs |
| `HEMIS_CACHE_SECONDS` | how often the database copy is re-read into memory |

Code: `apps/hemis/` (`api.py` — client, `guard.py` — circuit breaker, `schedule.py` — window, `sync.py`, `cache.py`). Tests: `tests/hemis/test_load_control.py`.

**The faculty dean’s office** also comes from HEMIS: `sync.py: deanery_of` — staff employed in the faculty unit itself (except the dean), deputies first. On the site: the “Dean’s office” block on the faculty page and the `/faculty/<slug>/dekanat` page; nothing is entered by hand. The card’s email and office phone come from the staff cabinet, working hours from admin → Faculties → “Dekanat ish vaqti” (HEMIS does not provide them). Tests: `tests/hemis/test_sync_deanery.py`.

**Subjects taught** also come from HEMIS: `sync.py: subjects_by_faculty` — the faculty curricula from `data/curriculum-list` (latest academic year only), then `data/curriculum-subject-list` for each; subjects are de-duplicated per level (bachelor/master), with department and credits. On the site: the “Subjects” section of the faculty page (search, level filter, 12 per page). There is no sample list: until HEMIS is connected the section says “will appear after synchronisation”; an error while reading subjects does not stop the sync — the list stays empty. Tests: `tests/hemis/test_sync_subjects.py`.

**Study programmes** come from the same curricula: `sync.py: programs_of` — specialty (code, name), level and study form (`educationForm`: full-time/evening/distance), de-duplicated; the faculty’s programme count comes from here too. If HEMIS has programmes, the site shows only the HEMIS list, otherwise the ones entered in the admin. HEMIS has no duration: it is taken from the same programme in the admin, otherwise a default (bachelor 4/5, master 2).

**HEMIS takes priority.** If a faculty, department or programme name exists in HEMIS, the Uzbek name on the site is always the HEMIS one — even if the admin entered a different name (`builders_site.py: prefer_hemis`). HEMIS has no other languages: ru/en/zh use the admin translation, otherwise the Uzbek HEMIS name. Tests: `tests/hemis/test_hemis_priority.py`.

### Signing in through HEMIS (OAuth2)

`.env`: `HEMIS_OAUTH_URL`, `HEMIS_OAUTH_CLIENT_ID`, `HEMIS_OAUTH_CLIENT_SECRET`. Return address in the OAuth client: `<PUBLIC_SERVER_URL>/api/auth/hemis/callback`.

- Admin panel: `/api/auth/hemis/login?next=admin` — only staff whom the superadmin gave a HEMIS ID can sign in.
- Staff cabinet: `/api/auth/hemis/login?next=cabinet`.
- Status: `GET /api/auth/hemis/status`. Testing the cabinet: `python manage.py issue_staff_session <hemis_id>`.

## Where do I see the HEMIS status

- Admin panel → **Dashboard** → HEMIS card: last successful sync, whether it is stale (`stale`), last error.
- Backend API: `GET /api/cms/panel/hemis` (superadmin/editor).
- Log: `docker compose logs nightly`.

## Cache

Map of the layers: [02-tuzilma → Cache layers](02-tuzilma.md).

| Question | Answer |
|---|---|
| An admin changed something but the site does not show it | the public API cache refreshes itself (`bump_content_version`); on the Nuxt side the old response (`NUXT_STALE_IF_ERROR_SECONDS`) is shown only **when the backend is down**. Reload the browser with `Ctrl+F5` |
| Clear the cache by hand | `docker compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.clear()"` |
| Turn the cache off (for testing) | `.env` → `PUBLIC_CACHE_SECONDS=0` |
| Several processes/servers | set `REDIS_URL` (otherwise a file cache: `CACHE_DIR`) — lockouts and rate-limit counters become shared |

## Rate limits

`apps/core/throttles.py`; values in `.env` (`THROTTLE_*`, format `count/period` — `sec`, `min`, `hour`, `day`). Defaults:

| Address | Limit | Counted by |
|---|---|---|
| Admin sign-in / token refresh | 10/min | IP |
| Public API (without `API_TOKEN`) | 300/min | IP (the site server with a correct `API_TOKEN` is not limited) |
| Search | 20/min | IP |
| Sending an appeal | 20/hour (+ one email — 3 per day) | IP |
| Admin API | read 1200/min, write 180/min | user |
| Cabinet / file upload | 180/min / 30 per hour | staff member |
| HEMIS sign-in | 20/min | IP |
| Swagger/schema | 60/min | IP/user |

**Set `NUM_PROXIES` correctly** (`1` behind nginx): otherwise every user looks like one IP, and after the first 300 requests everyone gets `429`. The site (Nuxt) server should pass the visitor IP in `X-Forwarded-For`.

If you get `429`: wait, or (for testing) raise `THROTTLE_*`; clearing the cache also resets the counters.

## Gunicorn (production)

`WEB_CONCURRENCY` (processes, 3), `WEB_THREADS` (threads, 2), `WEB_TIMEOUT` (30 s). A process is recycled after every 1000 requests (against memory leaks). When load grows, raise `WEB_CONCURRENCY` and set `REDIS_URL`.
