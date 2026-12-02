# 10. Deploying to a server

> The current `docker-compose.yml` is for the **local** environment (code is mounted into the container, `runserver`/dev server). In production `DEBUG=false`: the backend runs with gunicorn, the site and admin are served as builds, with nginx (HTTPS) in front.

## Pre-deployment checklist

| # | Check | How | Why |
|---|---|---|---|
| 1 | `DEBUG=false` | `backend/.env` | the debug page leaks secrets |
| 2 | `SECRET_KEY` — long and random (≥ 50 characters) | `uzswlu.W003` | JWT and sessions rely on it |
| 3 | `ALLOWED_HOSTS` — only your domain | `uzswlu.W004` | Host header attacks |
| 4 | `TRUSTED_ORIGINS` — only `https://` domains (no localhost) | `uzswlu.W007` | the addresses that send requests with a cookie/token |
| 5 | `API_TOKEN` ≥ 24 characters, the same as `NUXT_API_TOKEN` on the frontend | `uzswlu.W001/W002` | the public API only from the site |
| 6 | `NUM_PROXIES=1` (nginx), with Cloudflare — `2` | `uzswlu.W005` | otherwise every user becomes one IP |
| 7 | `API_DOCS_PUBLIC=false` | `uzswlu.W006` | Swagger only for signed-in admins |
| 8 | `BACKUP_ENABLED=true`, `BACKUP_DIR` on a separate disk, `BACKUP_COPY_TO` filled in | `uzswlu.W008/W009` | so a disk failure does not lose everything |
| 9 | Strong `SUPERADMIN_PASSWORD` (≥ 12 characters) | — | the first superadmin is created with it |
| 10 | `REQUIRE_2FA_ROLES=superadmin` (recommended) | — | protects admin accounts from theft |
| 11 | `COOKIE_SECURE=true` (default), HTTPS works | the padlock in the browser | cookies only over HTTPS |
| 12 | `PUBLIC_SERVER_URL=https://api.your.uz` | `.env` | so media links come out right |
| 12a | **`NUXT_PUBLIC_SITE_URL=https://your.uz`** (`frontend/.env`) | `curl https://your.uz/sitemap.xml \| head` — addresses must start with the domain, not `localhost` | canonical, hreflang, sitemap and Telegram previews come from it; otherwise search engines are shown `localhost` |
| 12b | `SWAGGER_SERVER_URL=https://api.uzswlu.uz` (default) | Swagger → the “Servers” list | “Try it out” and curl examples always go to the production API ([05-swagger](05-swagger.md)) |
| 13 | HEMIS: `HEMIS_API_URL`, `HEMIS_API_TOKEN` | [08-hemis-kesh](08-hemis-kesh.md) | when empty — sample data |
| 14 | `pgdata`, `media`, `private`, `backups` — persistent volumes | `docker volume ls` | so data survives when a container is removed |

One command checks it all:

```bash
docker compose exec backend python manage.py check --deploy
docker compose exec backend python manage.py check        # uzswlu.W00x warnings
docker compose exec backend python manage.py backup --status
```

If the result has **no warnings**, the settings are right.

## Server layout (recommended)

```
Internet ─► nginx :443 (HTTPS)
              ├─ your.uz          ─► Nuxt server   127.0.0.1:3000
              ├─ admin.your.uz    ─► static files (admin/dist) + /api/ ─► backend
              └─ api.your.uz      ─► backend       127.0.0.1:8000  (+ /media/ directly)
Backend ─► PostgreSQL (closed to the outside)
```

- **Never expose** the database port (`5433`) to the outside (it is bound to `127.0.0.1`).
- The `private/` folder (staff documents) is **not served** by nginx — only the backend serves it (with a permission check).

## nginx example (api and admin)

```nginx
# /etc/nginx/conf.d/uzswlu.conf — adapt to your domain
server {
  listen 443 ssl http2;
  server_name api.sizning.uz;
  # ssl_certificate / ssl_certificate_key — Let's Encrypt (certbot)

  client_max_body_size 25m;                 # upload limit in line with the backend BODY_LIMITS/UPLOAD_LIMITS

  location /media/ {                        # uploaded public images
    alias /srv/uzswlu/media/;
    expires 7d;
    add_header X-Content-Type-Options nosniff;
  }
  location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;   # NUM_PROXIES=1 relies on this
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_read_timeout 40s;
  }
}

server {
  listen 443 ssl http2;
  server_name admin.sizning.uz;
  root /srv/uzswlu/admin-dist;              # cd admin && npm run build
  location /api/ { proxy_pass http://127.0.0.1:8000; proxy_set_header Host api.sizning.uz;
                   proxy_set_header X-Forwarded-For $remote_addr; proxy_set_header X-Forwarded-Proto $scheme; }
  location / { try_files $uri /index.html; }    # SPA routes
}
```

> **Overwrite** `X-Forwarded-For` (`$remote_addr`), not `$proxy_add_x_forwarded_for` — otherwise a user can send a fake IP and get around the rate limit.

## Load and speed (1000+ concurrent users)

**Test result (sandbox, 2 cores, SQLite — approximate):** the backend API serves ~500 requests/s; even when 1000 requests arrive at once, all get an answer in ~3 seconds without errors (an average request takes 5 ms). The site side (Nuxt, server-side rendering) was not tested — it is the heaviest part, hence the layers below.

The request path and the cache on each layer — a user almost never reaches the database or HEMIS:

| Layer | What it does | Lifetime |
|---|---|---|
| nginx `proxy_cache` | the finished page HTML, no request reaches Node | 30–60 s (+ a stale copy on error); refreshed at once when an admin saves |
| Nuxt `routeRules` (`frontend/nuxt.config.ts`) | an `s-maxage=30, stale-while-revalidate=30` header on pages (there is no separate page cache in Node — chained “serve stale and refresh” delayed content by up to 2 minutes) | 30 s (+30 s) |
| Nuxt `server/api` cache | `/api/home`, `/api/site` and others; cleared when an admin saves (`/api/_purge`); a stale copy is **not served** (`swr: false`) — the main cache is in the backend | 5 s |
| nginx `/api/` | **not cached** (`proxy_cache off`, `no-cache` to the browser) | — |
| “Last good response” | a stored copy when the backend is down | 3 hours |
| Backend public response cache (`PUBLIC_CACHE_SECONDS`) | does not go back to the database, refreshed at once when content changes; **stampede protection**: when it expires (or the cache is empty), one request goes to the database, the remaining thousands get the old copy or wait for the result (`PUBLIC_CACHE_STALE_SECONDS`) | 60 s (+ 300 s old copy) |

**HEMIS impact:** a public page request **never goes** to HEMIS — student/staff data is read from the copy in the database (`HEMIS_CACHE_SECONDS`), and the copy is refreshed by a separate sync. If HEMIS is slow or down, the site shows the old copy and does not hang (the breaker: `backend/apps/hemis/guard.py`). Only **signing in** through HEMIS (OAuth) reaches HEMIS — it is limited separately (`THROTTLE_HEMIS_AUTH`).

### Nginx: a cache for the site and several Node instances

```nginx
proxy_cache_path /var/cache/nginx/uzswlu levels=1:2 keys_zone=site:50m max_size=1g inactive=10m use_temp_path=off;

upstream nuxt {                       # Node runs on one core — start instances by the number of cores
  least_conn;
  server 127.0.0.1:3000;
  server 127.0.0.1:3001;              # PORT=3001 node .output/server/index.mjs
  keepalive 64;
}

server {
  listen 443 ssl http2;
  server_name sizning.uz;

  location /_nuxt/ {                  # file names contain a hash — cached for a year
    proxy_pass http://nuxt;
    expires 1y;
    add_header Cache-Control "public, immutable";
  }
  location / {
    proxy_pass http://nuxt;
    proxy_http_version 1.1;
    proxy_set_header Connection "";
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_set_header X-Forwarded-Proto $scheme;

    proxy_cache site;
    proxy_cache_valid 200 60s;        # pages the site marked with `Cache-Control` (cabinet, search) are not cached
    proxy_cache_lock on;              # 1000 requests to the same page — one reaches Node
    proxy_cache_background_update on;
    proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    add_header X-Cache $upstream_cache_status;   # HIT/MISS/STALE — for checking
  }
}
```

For the backend (gunicorn): with `WEB_CONCURRENCY` empty — automatically cores × 2 + 1 (at most 9), `WEB_THREADS` defaults to 4. Total database connections ≈ processes × threads (9 × 4 = 36) — keep it below PostgreSQL `max_connections` (default 100). For a shared cache, production needs **Redis** (`REDIS_URL`); otherwise each gunicorn process keeps its own cache and its own rate-limit counter.

**Checking in production** (1–2 minutes after start): `curl -sI https://sizning.uz/ | grep -i x-cache` must say `HIT` the second time; `hey -n 1000 -c 200 https://sizning.uz/` (or `ab`) should give 0 errors and p95 below ~100 ms.

## Site SEO (search and social networks)

| Check | How |
|---|---|
| `https://sizning.uz/robots.txt` ends with `Sitemap: https://sizning.uz/sitemap.xml` | browser / `curl` |
| `/sitemap.xml` has 4 languages (`/ru/…`, `/en/…`, `/zh/…`) and news, faculties, staff | `curl -s https://sizning.uz/sitemap.xml \| grep -c "<url>"` |
| The page source has `<link rel="canonical">` and `hreflang` with the domain | “View page source” |
| Telegram preview | send the link to yourself (refresh the cache via `@WebpageBot`) |
| Google Search Console / Yandex Webmaster | add `sitemap.xml` |

Nginx must pass `Host` and `X-Forwarded-Proto` to the site — when `NUXT_PUBLIC_SITE_URL` is empty, the domain is taken from them.

## Update procedure

1. **Backup**: `docker compose exec backend python manage.py backup` (for a big change — `backup --pin FILE`).
2. `git pull` (only a tested branch).
3. `docker compose up -d --build backend nightly frontend admin` (or the build system on the server).
4. Migrations are applied automatically when the backend starts (`docker-entrypoint.sh`).
5. Check: `docker compose ps` (all `healthy`), `curl https://api.sizning.uz/healthz`, sign in to the admin panel, open a news item on the site.

## Rollback

| Situation | Action |
|---|---|
| The new code fails, the database did not change | go back to the previous `git` version and run `up -d --build` again |
| A migration broke the database / data was lost | `python manage.py restore --yes` (the latest backup) or `restore 2026-08-15 --yes` — [07-zaxira](07-zaxira.md) |
| Only media was lost | restore `media/` from the backup archive ([07-zaxira](07-zaxira.md)) |

`restore` first takes a safety copy of the current state, so a rollback can itself be rolled back.

## Daily monitoring

| What | How |
|---|---|
| Is the server alive | `/healthz` (hook it up to an uptime monitor: UptimeRobot etc.) |
| Is the backup fresh | `backup --status` (0 — fresh, 1 — stale; suits cron/monitoring) |
| Is HEMIS fresh | Admin panel → Dashboard (HEMIS card) |
| Errors | `docker compose logs --since 1h backend` |
| Disk | `df -h`, `docker system df` — `backups/` and `media/` grow |
| Library vulnerabilities | monthly `pip-audit`, `npm audit` (CI does it too) |

## Next step

If something goes wrong: [11-muammolar](11-muammolar.md). Backups: [07-zaxira](07-zaxira.md).

### A ready production setup: `docker-compose.prod.yml` (nginx + Redis + gunicorn)

All the advice above is ready in the repository and can be tried locally (the local `docker-compose.yml` is for dev and has no nginx or Redis):

| Service | Role |
|---|---|
| `nginx` (`deploy/nginx/`) | site cache (`proxy_cache`, `proxy_cache_lock` = single-flight, `background_update` + `use_stale` = stale-while-revalidate), API and admin (static) |
| `frontend` (`frontend/Dockerfile`) | Nuxt build, Node server — in several processes (`node-cluster`, `NITRO_CLUSTER_WORKERS` = `FRONTEND_WORKERS` in the root `.env`, default 4; each process ~150–240 MB), internal cache in Redis (`NUXT_REDIS_URL=redis://redis:6379/2`) |
| `backend` | gunicorn, `DEBUG=false`, `REDIS_URL=redis://redis:6379/1`, `NUM_PROXIES=1` |
| `redis` | shared cache and rate-limit counters; `volatile-lru` (when memory is full only expiring cache entries are evicted, the `content_ver` counter stays) |
| `db`, `nightly` | PostgreSQL, nightly jobs (backup, HEMIS) |

```bash
cp .env.docker.example .env.docker; cp backend/.env.example backend/.env; cp frontend/.env.example frontend/.env
# backend/.env: SECRET_KEY, SUPERADMIN_PASSWORD, API_TOKEN;  frontend/.env: NUXT_API_TOKEN (the same)
echo "EDGE_REFRESH_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')" >> .env
docker compose -f docker-compose.prod.yml up -d --build
curl -sI http://localhost:8080/ | grep -i x-cache      # 1st request MISS, the next HIT
```

Domains come from the root `.env` (`SITE_HOST`, `ADMIN_HOST`, `API_HOST`, `HTTP_PORT`) and are passed to the backend’s `ALLOWED_HOSTS`/`TRUSTED_ORIGINS`/`PUBLIC_SERVER_URL` automatically. **Over http** (no HTTPS, local testing) put `COOKIE_SECURE=false` in the root `.env` to sign in to the admin panel; do not set it on a real (HTTPS) server.

`EDGE_REFRESH_TOKEN` is mandatory: if it were empty, nginx would let every request bypass the cache, so compose refuses to start without it (CI checks this). TLS (HTTPS) sits in front of this setup (certbot, Cloudflare or a load balancer). Then put the previous proxy addresses into the root `.env` — **`REAL_IP_FROM`** (CIDR, separated by spaces or commas; nginx/certbot on the same host → usually `172.16.0.0/12`, Cloudflare → its IP ranges). Only for requests from these addresses does nginx take the client’s real IP from `X-Forwarded-For` and trust `X-Forwarded-Proto: https`; the backend still gets a single value, so in this setup **`NUM_PROXIES=1` stays**. With `REAL_IP_FROM` empty, every user appears with the proxy IP (one IP) and as `http`. If the port is open directly to the internet, do not write a wide range — a forged `X-Forwarded-For` would be trusted.

**Where Redis is needed:** (1) the backend public response cache and the stampede lock (`cache.add`) shared by all gunicorn processes; (2) rate-limit counters (`throttle`) shared between processes/servers; (3) `content_ver` (content version) seen identically by every process. Without Redis a file cache works (enough for one server, slower). (4) the site server’s internal cache (`/2`) shared by all Node processes: when an admin saves, `/api/_purge` clears it all at once. **If Redis goes down the site keeps working:** the site server bypasses its internal cache (`frontend/server/plugins/cache-redis.ts`), and the backend (`apps/core/cache.py`, `ResilientRedisCache`) stops calling Redis on an error (no retries — redis-py 6 used to try 3 times by default), switches to a fallback cache in process memory and checks **in the background** every 15 s with `PING` whether Redis is back — the public API, locks, rate limits and sign-in lockout counters keep working (only per gunicorn process). Connect/response time is capped at 1 s; once Redis is back, the backend returns to it by itself. Measurement (local): the first few seconds after Redis goes down (looking up the Redis address in DNS ~4 s) are slow — the site server may treat the backend as “down” and show “Sayt vaqtinça yangilanmoqda” for up to 15 s on pages without an old copy; after that ~35 pages/s without cache, p95 ~1 s. With Redis: ~26–31 pages/s without cache, ~2,000 requests/s from cache, no errors.

**The “last good response” store is in Redis too** (`lastgood`, `/2`): when the backend is down, the old copy is found even if another Node process opened the page or the site server restarted. Whether the backend is back is checked in the background, users do not wait (only the very first request of each process waits for the backend timeout — 8 s).

**Load test (local, 8-core computer, 2026-11-29):** from cache — 10,000 requests in 5.3 s (~1,900 requests/s, no errors, p99 52 ms). Bypassing the cache (every request renders the page on the server) — ~13 pages/s with 1 process (p50 1.4 s), ~27 pages/s with 4 processes (p50 0.6 s); thanks to the shared cache backend load went 79% → 11% CPU. On a server with many cores, raise `FRONTEND_WORKERS` (memory: processes × ~240 MB).

### Use from many devices: compression and shared IPs

The site is opened at the same time from many computers, phones and slow networks. So in nginx:

- **gzip is on and compresses once:** the home page HTML is ~152 KB uncompressed, ~21 KB compressed (7 times less). On a real link, size is the limit (at 1 Gbit/s uncompressed ≈ 800 requests/s). But **compressing on every request is very expensive**: measured with `wrk` it dropped from 10,232 to 1,106 requests/s (CPU-bound). So compression is done once, when writing to the cache: an internal nginx server (`127.0.0.1:8081`) compresses the response from Nuxt, the site server **caches the compressed copy** and serves it directly; a rare client without compression support gets it unpacked by `gunzip on`. `/_nuxt/*` (JS, CSS) is cached the same way. `proxy_ignore_headers Vary` — so the cache is not split by browsers’ different `Accept-Encoding` lines. `gzip_proxied any` — clients behind operator/company proxies get compressed responses too.
- **Real IP:** nginx **overwrites** `X-Forwarded-For` with `$remote_addr`, so a fake header cannot get around the rate limit. Behind a TLS proxy/Cloudflare, fill in `REAL_IP_FROM` (above; `deploy/nginx/15-real-ip.sh` builds `set_real_ip_from` + `real_ip_header` from it), otherwise every user looks like one IP.
- **Upload size:** `client_max_body_size 25m` on the site domain (applications 3×5 MB, appeals and cabinet 10–20 MB go through Nuxt `/api/*`; the nginx default of 1 MB would reject them with `413`). Exact limits are set by Nuxt (`assertUploadSize`) and the backend.
- **Security headers** (`deploy/nginx/security_headers.conf`): `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy` on site and admin HTML; `X-Frame-Options` — `SAMEORIGIN` on the site, `DENY` on the admin panel (clickjacking). Django sets the headers on API responses itself.
- **Admin panel cache:** `assets/*` (hash in the name) — a year, `immutable`, a missing file is `404`; `index.html` — `no-cache` (so after a deployment the browser does not request deleted JS with an old `index.html`).
- **Shared IPs (university network, mobile operator NAT):** thousands of students may come from one IP. That is why nginx deliberately has no per-IP `limit_req` (requests per second) (one page load is ~40 requests, a shared IP would be blocked quickly). Only the number of **concurrently processed** requests is limited (`limit_conn`, below) — a cached page finishes in milliseconds, so ordinary users never reach that limit. Protection comes from the backend rate limits (`THROTTLE_*`, stricter for search and sign-in) and an outer layer (Cloudflare).
- **Rejecting overload immediately (`limit_conn`, 2026-11-25):** a request over the limit does not wait 40 s in a queue to get a 504 — it gets `429` at once. Values in the root `.env`: `LIMIT_CONN_PER_IP` (pages and `/_nuxt`, default 100), `LIMIT_CONN_API_PER_IP` (`/api/`, API and admin, default 30), `LIMIT_CONN_BACKEND` (total concurrent to the backend, default 300). nginx does not accept values above 65,535. If 429s grow behind a NAT (for example campus Wi-Fi), raise `LIMIT_CONN_API_PER_IP` or check that `REAL_IP_FROM` is set correctly (otherwise every client appears with the proxy IP).
- **Cache-busting protection (`limit_req`, 2026-12-01):** the nginx cache key is the path plus the query string, so different random queries (`/?r=1`, `/?r=2`…) are served by Node rather than from cache. In testing, 60 such parallel requests from one IP saturated Node and slowed uncached pages to 2–4 s. Now **only page requests with a query string** are rate-limited per IP by `LIMIT_REQ_QUERY_RATE` (default `10r/s`, plus 60 for short bursts); the excess gets `429`. Pages without a query are not limited. If 429s appear for pagination/filters behind a NAT, raise the value (for example `20r/s`).
- **Browser cache:** `/_nuxt/*` for a year (the file name contains a hash), the page itself is not stored in the browser (every visit gets a fresh copy from the nginx cache).

Check: `curl.exe -sI -H "Accept-Encoding: gzip" http://localhost:8080/` — the response must have `Content-Encoding: gzip` and `Vary: Accept-Encoding`. Measure speed not with `ab` (it sends HTTP/1.0, nginx does not compress) but with `wrk`: `docker run --rm --network uzswlu-prod_default williamyeh/wrk -t4 -c200 -d15s --latency -H "Accept-Encoding: gzip" http://nginx/`.

### Load test script

`scripts/loadtest.ps1` (PowerShell 7+, `pwsh`) sends many parallel requests and shows how many seconds it took, the throughput, the latency (p50/p95/p99), HTTP statuses and the nginx cache (`X-Cache`: HIT/MISS/STALE):

```powershell
pwsh scripts/loadtest.ps1                         # 10,000 requests, 100 in parallel, home page
pwsh scripts/loadtest.ps1 -Concurrency 200 -Warmup
pwsh scripts/loadtest.ps1 -Urls http://localhost:8080/,http://localhost:8080/ru,http://localhost:8080/en,http://localhost:8080/zh
```

This script is for **checking** the cache and errors: PowerShell itself is slow (~150–250 requests/s), so it measures its own limit, not the server’s (the throughput comes out low even with 1–2 ms latency). Measure the server’s real speed with `ab` inside the Docker network (the client connects to nginx directly):

```powershell
docker network ls                       # the name should be uzswlu-prod_default
docker run --rm --network uzswlu-prod_default httpd:2.4-alpine ab -k -n 20000 -c 200 http://nginx/
```

The result shows `Requests per second`, `Time per request` and a percentile latency table (50%, 95%, 99%).

**Test with 10,000 concurrent requests (2026-11-25, local: 8 CPU, 4 GB, client in the Docker network).** Sent from Windows to `localhost:8080`, the Docker Desktop port proxy itself drops everything above ~2,000 — run the test from inside the Docker network. Bottlenecks found and fixed:

| Problem | Fix | Before → after |
|---|---|---|
| nginx `worker_connections 1024` filled up, connections were closed without a response | `deploy/nginx/nginx.conf`: 16,384, `worker_rlimit_nofile 65535`, `backlog=4096`, internal `keepalive 256` | home page: 7,442 → **10,000** / 10,000 responses (4.7 s) |
| backend defaulted to 3 × 2 = 6 workers (8 CPUs unused) | gunicorn by CPU (9 × 4), `--backlog 2048` | backend without cache (9 × 4): **10,000** / 10,000 responses, 10.7 s, no 504 (the earlier measurement was in `DEBUG`/runserver mode, so not comparable) |
| excess load waited in a queue | `limit_conn` → 429 at once | 10,000 API requests from one IP: 429 in ~2 s, the server stays free |

The remaining limit: the site API (`/api/home` etc.) passes through one Node process (~400 requests/s) — Nuxt’s in-memory cache is tied to one process (a purge request does not reach every instance), so it is not clustered; `LIMIT_CONN_BACKEND` stops the excess with 429. `reuseport` was tried — ~13% of connections were dropped, so it was not added. When the test and the server share one machine, the numbers may be lower than on a real server. Only send load to your own server.

### Refreshing the cache when an admin changes data

The backend cache goes stale at once through `content_ver`. For the layers in front (`backend/apps/api/edge.py`), after a save, in the background (consecutive saves merge into one refresh, a save is never blocked):

1. **The Nuxt cache is cleared:** `POST EDGE_PURGE_URL` (`http://frontend:3000/api/_purge`, `Authorization: Bearer <API_TOKEN>`). The endpoint returns 401 without a token and 404 if no token is configured; nginx does not expose it.
2. **The nginx cache is refreshed:** open-source nginx has no `purge`, so the home pages (`EDGE_REFRESH_URLS`, 4 languages) **and every page opened in the last 11 minutes** (Nuxt remembers them in Redis — `frontend/server/utils/hot-pages.ts`; returned in the `/api/_purge` response, at most 400, 50 with `?query`) are requested, 6 in parallel, with an `X-Cache-Refresh: <EDGE_REFRESH_TOKEN>` header — nginx bypasses the cache and stores a fresh copy. **Important:** the nginx cache key is `$scheme$host$request_uri`, so the refresh request is sent with `Host: <SITE_URL domain>` (even to the `http://nginx/` address) — otherwise the fresh copy would be written under another key and real visitors would get the old page after a change.

Result (measured on local prod, 2026-12-02): after an admin save the home page updates in **2–3 s**, other opened pages (news, event, documents, contacts…) in **~3–12 s** (previously they stayed old for ~31 s, `proxy_cache_valid`). A page not in the nginx cache is rendered fresh by Node on first open. The internal Nuxt cache is shared in Redis — the purge reaches every Node process. With the settings empty (local), this mechanism is off.

### Protecting UUIDs, tokens and resources

- **A UUID in the file name** (`appeals/2026/11/<uuid>.pdf`) makes the address unguessable, but it is **not a permission check**. The protection is the endpoint’s permission: private files (`/api/cms/private/…`) are superadmin-only, served with `safe_join` (`../` does not pass), always `attachment`, `nosniff`, `no-store`; they are not under the public `/media/`.
- **Cabinet documents** are tied to their owner: even knowing another staff member’s document id (`pk`), you cannot delete/view it (the `StaffDocument` query is filtered by `hemis_id`; test: `CabinetOwnershipTests`).
- **`API_TOKEN`** lives only between the Nuxt server and the backend (`Authorization: Bearer`) and never reaches the browser (`runtimeConfig.apiToken` — not `public`). Rotation without downtime: `API_TOKEN=new,old`. Requests with the token skip the `public` limit, so **never write it to logs, error messages or `NUXT_PUBLIC_*` variables**.
- No personal data goes into a cache key: the cabinet, search and `/api/**` are `Cache-Control: no-store`, nginx does not store them.
