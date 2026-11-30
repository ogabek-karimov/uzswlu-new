# 4. Security: what is protected, where, and how it is tested

## Threat → protection → code → test

| Threat | Protection | Code | Test |
|---|---|---|---|
| Password guessing | 5 errors → 15-minute lockout; login 10/min; non-existent logins are locked too (logins cannot be discovered) | `apps/panel/auth.py`, `core/throttles.py` | `tests/security/test_auth.py`, `test_hardening.py` |
| Getting someone else’s data by changing an id (IDOR) | the cabinet works only by the HEMIS ID in the session; faculty scope; post owner | `api/views_staff.py`, `panel/collections.py` | `test_access_control.py`, `test_data_theft.py` |
| Discovering a password hash through `where`/`sort` | only the model’s own non-hidden fields; traversing related tables is rejected | `apps/panel/query.py` | `test_query_injection.py` |
| Token theft/reuse | `jti` in the JWT; revoked on logout/refresh/password change/account closure | `apps/panel/jwt.py` | `test_jwt_roles.py` |
| Bypassing 2FA | TOTP, one code never works twice, code errors lock out | `apps/panel/twofactor.py` | `test_auth.py` |
| CSRF (with cookies) | writing requests are checked by `Origin` (`TRUSTED_ORIGINS`) | `apps/panel/auth.py` | `test_auth.py` |
| Uploading a malicious file (PDF/Office/image) | magic bytes, images are rebuilt, active PDF/OOXML content is rejected, zip-bomb limits | `apps/core/filesafe.py`, `core/uploads.py` | `test_files.py` |
| Citizens’ appeal files left public | outside the public `/media/` (`PRIVATE_ROOT`), only the superadmin downloads them | `apps/core/storage.py` | `test_files.py` |
| A downloaded file running a script in the browser | strict Content-Type, `nosniff`, `sandbox` CSP, dangerous types → `attachment` | `apps/core/middleware.py` | `test_files.py` |
| Malicious HTML in text (XSS) | editor HTML is sanitised with `nh3` | `apps/core/html.py` | `test_files.py` |
| Forged/oversized request body | JSON must be an object, depth limit, NUL bytes stripped, size limited per path | `apps/core/parsers.py`, `core/middleware.py` | `test_hardening.py` |
| Scraping and too many requests | `THROTTLE_*` (per IP/user), `NUM_PROXIES` | `apps/core/throttles.py` | `test_throttling_cache.py` |
| Filling the cache (cache-busting) | only known parameters go into the cache key | `apps/api/common.py` (`CACHE_PARAMS`) | `test_cache_pressure.py` |
| A private response left in a cache | admin/cabinet/sign-in responses are `private, no-store`; token-protected ones are `private` | `apps/core/middleware.py`, `api/common.py` | `test_hardening.py`, `test_cache_pressure.py` |
| Faking statistics | `/hit` repeats count once per 10 s, downloads once per hour (per IP) | `apps/api/hits.py`, `api/views.py` | `test_cache_pressure.py` |
| Extra load on HEMIS | night only, pauses, request budget, circuit breaker, global OAuth limit | `apps/hemis/guard.py`, `hemis/schedule.py` | `tests/hemis/test_load_control.py` |
| Wrong settings in production | `manage.py check` warns at start-up | `apps/core/checks.py` | `test_production_checks.py` |
| The permissions document drifting from the code | roles in Swagger are compared with real 403s | `apps/api/swagger.py` | `test_role_matrix.py`, `tests/api/test_swagger.py` |

All together: `cd backend && python manage.py test tests.security` (≈10 s).

## Regular checks (by hand or in CI)

| What | Command | When |
|---|---|---|
| Production settings | `python manage.py check` (with `DEBUG=false`) — [reference → checks](../reference.md) | on every deployment |
| Vulnerable Python libraries | `pip install pip-audit && pip-audit -r backend/requirements.txt` | at least monthly (also in CI, for information) |
| Vulnerable Node libraries | `cd frontend && npm audit --audit-level=high` · `cd admin && npm audit --audit-level=high` | the same |
| Security tests | `python manage.py test tests.security` | on every change |
| Sign-in history and activity | Admin panel → “Sign-in history”, “Activity log” (superadmin only) | when in doubt |

## Mandatory production settings

| Variable | Value | Why |
|---|---|---|
| `DEBUG` | `false` | otherwise Swagger is open and errors are shown |
| `SECRET_KEY` | ≥ 50 characters, random | JWT and sessions rely on it (`W003`) |
| `API_TOKEN` | ≥ 24 characters, random (the same as `NUXT_API_TOKEN` on the frontend) | only the site server opens the public API (`W001`, `W002`) |
| `ALLOWED_HOSTS` | only your domain | never `*` (`W004`) |
| `TRUSTED_ORIGINS` | only the admin and site domains (**no localhost**) | the addresses that send requests with cookies (`W007`) |
| `NUM_PROXIES` | `1` behind nginx, `2` behind Cloudflare + nginx | otherwise every user looks like one IP and limits do not work (`W005`) |
| `API_DOCS_PUBLIC` | `false` | Swagger only for people signed in to the admin panel (`W006`) |
| `SWAGGER_SERVER_URL` | `https://api.uzswlu.uz` (default) | Swagger’s “Try it out” always goes to the production API |
| `SUPERADMIN_PASSWORD` | ≥ 12 characters, not a common one | otherwise the superadmin is not created |
| `REQUIRE_2FA_ROLES` | `superadmin,editor` | mandatory two-step verification |
| `REDIS_URL` | required with several processes/servers | so lockouts and rate-limit counters are shared |
| `BACKUP_COPY_TO` | another disk/network folder | so a disk failure does not take the backup with it (`W009`) |

The nginx side (HTTPS, `X-Forwarded-Proto`, `/media/` rules, closed `/private/`): [10-server](10-server.md).

## Incident response (what to do)

| Situation | Steps |
|---|---|
| A staff member left or an account is compromised | Admin panel → Users → status **“Closed”** (tokens die immediately); change the password |
| The superadmin password leaked | `docker compose exec backend python manage.py changepassword <login>`; review the sign-in history; turn on 2FA |
| `API_TOKEN` leaked | `API_TOKEN=new,old` → update the frontend `NUXT_API_TOKEN` → `API_TOKEN=new` (rotation without downtime) |
| `SECRET_KEY` leaked | set a new one and restart the backend — all sessions and JWTs are revoked, everyone signs in again |
| Suspicious load (DoS/scraping) | `docker compose logs backend`; lower `THROTTLE_*`; block the IP in nginx |
| Data damaged/deleted | [07-zaxira](07-zaxira.md): `backup --find <date>` → `restore <date> --yes` |
| A staff cabinet token leaked | delete the `StaffSession` records (`manage.py shell`) or wait for it to expire (12 hours) |

## Deliberate trade-offs (be aware)

- The Docker image runs as `root` (for local/simple deployments; add `USER` in a stricter environment).
- `?trash=true` is open to roles that can read posts (viewing the trash).
- HTTP → HTTPS redirects are done by nginx (`SECURE_SSL_REDIRECT` is off so it does not break the Docker healthcheck).
- `/api/site/*` (Payload-compatible) is open without `API_TOKEN` — for the frontend; it exposes nothing secret.
- The TOTP secret is stored in the database in the clear (the standard approach) and is never shown in the API.
- File checking is not an antivirus (it does not rule out zero-days) — [`backend/README.md`](../../backend/README.md), section “Fayllar xavfsizligi”.
