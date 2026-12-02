# 10. Выкладка на сервер

> Текущий `docker-compose.yml` — для **локальной** среды (код подключается к контейнеру, `runserver`/dev server). В production `DEBUG=false`: backend работает через gunicorn, сайт и админка обслуживаются в собранном виде, перед ними стоит nginx (HTTPS).

## Чек-лист перед выкладкой

| # | Проверка | Как | Зачем |
|---|---|---|---|
| 1 | `DEBUG=false` | `backend/.env` | debug-страница выдаёт секреты |
| 2 | `SECRET_KEY` — длинный случайный (≥ 50 символов) | `uzswlu.W003` | на нём держатся JWT и сессии |
| 3 | `ALLOWED_HOSTS` — только ваш домен | `uzswlu.W004` | атака через заголовок Host |
| 4 | `TRUSTED_ORIGINS` — только домены `https://` (без localhost) | `uzswlu.W007` | адреса, отправляющие запросы с cookie/токеном |
| 5 | `API_TOKEN` ≥ 24 символов, на frontend совпадает с `NUXT_API_TOKEN` | `uzswlu.W001/W002` | открытое API только с сайта |
| 6 | `NUM_PROXIES=1` (nginx), с Cloudflare — `2` | `uzswlu.W005` | иначе все пользователи станут одним IP |
| 7 | `API_DOCS_PUBLIC=false` | `uzswlu.W006` | Swagger только для вошедших в админку |
| 8 | `BACKUP_ENABLED=true`, `BACKUP_DIR` на отдельном диске, `BACKUP_COPY_TO` заполнен | `uzswlu.W008/W009` | чтобы при поломке диска не пропало всё |
| 9 | `SUPERADMIN_PASSWORD` сильный (≥ 12 символов) | — | с ним создаётся первый superadmin |
| 10 | `REQUIRE_2FA_ROLES=superadmin` (рекомендуется) | — | защита учётной записи админа от кражи |
| 11 | `COOKIE_SECURE=true` (по умолчанию), HTTPS работает | значок замка в браузере | cookie только по HTTPS |
| 12 | `PUBLIC_SERVER_URL=https://api.ваш.uz` | `.env` | чтобы ссылки на медиа были правильными |
| 12a | **`NUXT_PUBLIC_SITE_URL=https://ваш.uz`** (`frontend/.env`) | `curl https://ваш.uz/sitemap.xml \| head` — адреса должны начинаться с домена, не с `localhost` | отсюда canonical, hreflang, sitemap и превью Telegram; иначе поисковикам показывается `localhost` |
| 12b | `SWAGGER_SERVER_URL=https://api.uzswlu.uz` (по умолчанию) | Swagger → список «Servers» | «Try it out» и примеры curl всегда идут в production API ([05-swagger](05-swagger.md)) |
| 13 | HEMIS: `HEMIS_API_URL`, `HEMIS_API_TOKEN` | [08-hemis-kesh](08-hemis-kesh.md) | если пусто — примерные данные |
| 14 | `pgdata`, `media`, `private`, `backups` — постоянные volume | `docker volume ls` | чтобы данные сохранились при удалении контейнера |

Всё проверяется одной командой:

```bash
docker compose exec backend python manage.py check --deploy
docker compose exec backend python manage.py check        # предупреждения uzswlu.W00x
docker compose exec backend python manage.py backup --status
```

Если результат **без предупреждений** — настройки верны.

## Устройство сервера (рекомендация)

```
Internet ─► nginx :443 (HTTPS)
              ├─ ваш.uz          ─► Nuxt server   127.0.0.1:3000
              ├─ admin.ваш.uz    ─► статические файлы (admin/dist) + /api/ ─► backend
              └─ api.ваш.uz      ─► backend       127.0.0.1:8000  (+ /media/ напрямую)
Backend ─► PostgreSQL (закрыт снаружи)
```

- Порт базы (`5433`) **не открывайте наружу** (привязан к `127.0.0.1`).
- Папка `private/` (документы сотрудников) через nginx **не открывается** — её отдаёт только backend (с проверкой прав).

## Пример nginx (api и admin)

```nginx
# /etc/nginx/conf.d/uzswlu.conf — подгоните под свой домен
server {
  listen 443 ssl http2;
  server_name api.sizning.uz;
  # ssl_certificate / ssl_certificate_key — Let's Encrypt (certbot)

  client_max_body_size 25m;                 # лимит загрузки согласован с BODY_LIMITS/UPLOAD_LIMITS в backend

  location /media/ {                        # загруженные открытые картинки
    alias /srv/uzswlu/media/;
    expires 7d;
    add_header X-Content-Type-Options nosniff;
  }
  location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;   # на это опирается NUM_PROXIES=1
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
  location / { try_files $uri /index.html; }    # маршруты SPA
}
```

> `X-Forwarded-For` **перезаписывайте** (`$remote_addr`), а не `$proxy_add_x_forwarded_for` — иначе пользователь пришлёт поддельный IP и обойдёт лимит запросов.

## Нагрузка и скорость (1000+ одновременных пользователей)

**Результат теста (sandbox, 2 ядра, SQLite — приблизительно):** API backend даёт ~500 запросов/с; даже если 1000 запросов приходят разом, все получают ответ за ~3 секунды без ошибок (средний запрос — 5 мс). Сторона сайта (Nuxt, отрисовка страницы на сервере) не тестировалась — это самая тяжёлая часть, поэтому нужны слои ниже.

Путь запроса и кэш на каждом слое — пользователь почти никогда не доходит до базы или HEMIS:

| Слой | Что делает | Срок |
|---|---|---|
| nginx `proxy_cache` | готовый HTML страницы, запрос не идёт в Node | 30–60 с (+ устаревшая копия при ошибке); при сохранении админом обновляется сразу |
| Nuxt `routeRules` (`frontend/nuxt.config.ts`) | заголовок `s-maxage=30, stale-while-revalidate=30` для страниц (отдельного кэша страниц в Node нет — последовательное «отдать старое и обновить» задерживало контент до 2 минут) | 30 с (+30 с) |
| кэш Nuxt `server/api` | `/api/home`, `/api/site` и др.; очищается при сохранении админом (`/api/_purge`); устаревшая копия **не отдаётся** (`swr: false`) — основной кэш в backend | 5 с |
| nginx `/api/` | **не кэшируется** (`proxy_cache off`, браузеру `no-cache`) | — |
| «Последний удачный ответ» | сохранённая копия при падении backend | 3 часа |
| Кэш открытых ответов backend (`PUBLIC_CACHE_SECONDS`) | не ходит в базу повторно, при изменении контента обновляется сразу; **защита от толпы**: когда срок истёк (или кэш пуст), в базу идёт один запрос, остальные тысячи получают старую копию или ждут результата (`PUBLIC_CACHE_STALE_SECONDS`) | 60 с (+ 300 с старая копия) |

**Влияние HEMIS:** запрос открытой страницы **не идёт** в HEMIS — данные студентов/сотрудников читаются из копии в базе (`HEMIS_CACHE_SECONDS`), а копия обновляется отдельной синхронизацией. Если HEMIS медленный или выключен, сайт показывает старую копию и не зависает (выключатель: `backend/apps/hemis/guard.py`). В HEMIS идёт только **вход** через HEMIS (OAuth) — он ограничен отдельно (`THROTTLE_HEMIS_AUTH`).

### Nginx: кэш для сайта и несколько экземпляров Node

```nginx
proxy_cache_path /var/cache/nginx/uzswlu levels=1:2 keys_zone=site:50m max_size=1g inactive=10m use_temp_path=off;

upstream nuxt {                       # Node работает на одном ядре — запускайте экземпляры по числу ядер
  least_conn;
  server 127.0.0.1:3000;
  server 127.0.0.1:3001;              # PORT=3001 node .output/server/index.mjs
  keepalive 64;
}

server {
  listen 443 ssl http2;
  server_name sizning.uz;

  location /_nuxt/ {                  # в имени файла есть хеш — кэшируется на год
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
    proxy_cache_valid 200 60s;        # страницы, для которых сайт дал `Cache-Control` (кабинет, поиск), не кэшируются
    proxy_cache_lock on;              # 1000 запросов к одной странице — в Node идёт один
    proxy_cache_background_update on;
    proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    add_header X-Cache $upstream_cache_status;   # HIT/MISS/STALE — для проверки
  }
}
```

Для backend (gunicorn): если `WEB_CONCURRENCY` пуст — автоматически число ядер × 2 + 1 (не более 9), `WEB_THREADS` по умолчанию 4. Всего соединений с базой ≈ процессы × потоки (9 × 4 = 36) — должно быть меньше `max_connections` PostgreSQL (по умолчанию 100). Чтобы кэш был общим, в production нужен **Redis** (`REDIS_URL`), иначе каждый процесс gunicorn ведёт свой кэш и свой счётчик лимитов.

**Проверка в production** (через 1–2 минуты после запуска): `curl -sI https://sizning.uz/ | grep -i x-cache` во второй раз должен дать `HIT`; `hey -n 1000 -c 200 https://sizning.uz/` (или `ab`) — 0 ошибок и p95 ниже ~100 мс.

## SEO сайта (поиск и соцсети)

| Проверка | Как |
|---|---|
| В конце `https://sizning.uz/robots.txt` — `Sitemap: https://sizning.uz/sitemap.xml` | браузер / `curl` |
| В `/sitemap.xml` 4 языка (`/ru/…`, `/en/…`, `/zh/…`) и новости, факультеты, сотрудники | `curl -s https://sizning.uz/sitemap.xml \| grep -c "<url>"` |
| В исходнике страницы `<link rel="canonical">` и `hreflang` с доменом | «Просмотр кода страницы» |
| Превью Telegram | отправьте ссылку себе (кэш обновляется через `@WebpageBot`) |
| Google Search Console / Яндекс Вебмастер | добавьте `sitemap.xml` |

Nginx должен передавать сайту `Host` и `X-Forwarded-Proto` — если `NUXT_PUBLIC_SITE_URL` пуст, домен берётся из них.

## Порядок обновления

1. **Копия**: `docker compose exec backend python manage.py backup` (при большом изменении — `backup --pin ФАЙЛ`).
2. `git pull` (только проверенная ветка).
3. `docker compose up -d --build backend nightly frontend admin` (или система сборки на сервере).
4. При запуске backend миграции применяются автоматически (`docker-entrypoint.sh`).
5. Проверка: `docker compose ps` (всё `healthy`), `curl https://api.sizning.uz/healthz`, вход в админку, открытие новости на сайте.

## Откат

| Ситуация | Действие |
|---|---|
| Новый код с ошибками, база не менялась | вернитесь к прежней версии в `git` и снова `up -d --build` |
| Миграция испортила базу / пропали данные | `python manage.py restore --yes` (последняя копия) или `restore 2026-08-15 --yes` — [07-zaxira](07-zaxira.md) |
| Пропало только медиа | восстановите `media/` из архива копии ([07-zaxira](07-zaxira.md)) |

`restore` сначала делает страховочную копию текущего состояния, поэтому и откат можно откатить.

## Ежедневный мониторинг

| Что | Как |
|---|---|
| Жив ли сервер | `/healthz` (подключите к uptime-монитору: UptimeRobot и т. п.) |
| Свежая ли копия | `backup --status` (0 — свежая, 1 — устарела; подходит для cron/мониторинга) |
| Свежий ли HEMIS | Админ-панель → Панель управления (карточка HEMIS) |
| Ошибки | `docker compose logs --since 1h backend` |
| Диск | `df -h`, `docker system df` — растут `backups/` и `media/` |
| Уязвимости библиотек | раз в месяц `pip-audit`, `npm audit` (CI тоже делает) |

## Следующий шаг

Если возникла проблема: [11-muammolar](11-muammolar.md). Копии: [07-zaxira](07-zaxira.md).

### Готовая production-схема: `docker-compose.prod.yml` (nginx + Redis + gunicorn)

Все рекомендации выше уже есть в репозитории и их можно попробовать локально (локальный `docker-compose.yml` — для dev, в нём нет nginx и Redis):

| Сервис | Назначение |
|---|---|
| `nginx` (`deploy/nginx/`) | кэш сайта (`proxy_cache`, `proxy_cache_lock` = single-flight, `background_update` + `use_stale` = stale-while-revalidate), API и админка (статика) |
| `frontend` (`frontend/Dockerfile`) | сборка Nuxt, сервер Node — в нескольких процессах (`node-cluster`, `NITRO_CLUSTER_WORKERS` = `FRONTEND_WORKERS` из корневого `.env`, по умолчанию 4; каждый процесс ~150–240 МБ), внутренний кэш в Redis (`NUXT_REDIS_URL=redis://redis:6379/2`) |
| `backend` | gunicorn, `DEBUG=false`, `REDIS_URL=redis://redis:6379/1`, `NUM_PROXIES=1` |
| `redis` | общий кэш и счётчики лимитов; `volatile-lru` (при заполнении памяти удаляется только кэш со сроком, счётчик `content_ver` сохраняется) |
| `db`, `nightly` | PostgreSQL, ночные задачи (копия, HEMIS) |

```bash
cp .env.docker.example .env.docker; cp backend/.env.example backend/.env; cp frontend/.env.example frontend/.env
# backend/.env: SECRET_KEY, SUPERADMIN_PASSWORD, API_TOKEN;  frontend/.env: NUXT_API_TOKEN (тот же)
echo "EDGE_REFRESH_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')" >> .env
docker compose -f docker-compose.prod.yml up -d --build
curl -sI http://localhost:8080/ | grep -i x-cache      # 1-й запрос MISS, следующий HIT
```

Домены берутся из корневого `.env` (`SITE_HOST`, `ADMIN_HOST`, `API_HOST`, `HTTP_PORT`) и автоматически передаются в `ALLOWED_HOSTS`/`TRUSTED_ORIGINS`/`PUBLIC_SERVER_URL` backend. **По http** (без HTTPS, локальная проверка) для входа в админку запишите в корневой `.env` `COOKIE_SECURE=false`; на настоящем сервере (HTTPS) не пишите.

`EDGE_REFRESH_TOKEN` обязателен: если он пуст, nginx пропускал бы все запросы мимо кэша, поэтому compose без ключа не запускается (CI это проверяет). TLS (HTTPS) стоит перед этой схемой (certbot, Cloudflare или балансировщик). Тогда запишите в корневой `.env` адреса предыдущего прокси — **`REAL_IP_FROM`** (CIDR через пробел или запятую; nginx/certbot на этом же хосте → обычно `172.16.0.0/12`, Cloudflare → его диапазоны IP). Только для запросов с этих адресов nginx берёт настоящий IP клиента из `X-Forwarded-For` и доверяет `X-Forwarded-Proto: https`; в backend всё равно уходит одно значение, поэтому в этой схеме **остаётся `NUM_PROXIES=1`**. Если `REAL_IP_FROM` пуст, все пользователи видны с IP прокси (один IP) и как `http`. Если порт открыт прямо в интернет, не пишите широкий диапазон — иначе станут доверять поддельному `X-Forwarded-For`.

**Где нужен Redis:** (1) кэш открытых ответов backend и замок защиты от толпы (`cache.add`) — один на все процессы gunicorn; (2) счётчики лимитов (`throttle`) общие для процессов/серверов; (3) `content_ver` (версия контента) одинаков во всех процессах. Без Redis работает файловый кэш (для одного сервера хватает, медленнее). (4) внутренний кэш сервера сайта (`/2`) — один на все процессы Node: при сохранении админом `/api/_purge` очищает всё сразу. **При падении Redis сайт продолжает работать:** сервер сайта обходит внутренний кэш (`frontend/server/plugins/cache-redis.ts`), а backend (`apps/core/cache.py`, `ResilientRedisCache`) при ошибке Redis не обращается к нему (без повторов — redis-py 6 по умолчанию пробовал 3 раза), переходит на резервный кэш в памяти процесса и **в фоне** каждые 15 с проверяет возврат Redis через `PING` — открытое API, замки, лимиты и счётчики блокировки входа продолжают работать (только отдельно для каждого процесса gunicorn). Время соединения/ответа ограничено 1 с; когда Redis возвращается, backend сам переходит обратно. Замер (локально): первые несколько секунд после падения Redis (поиск адреса Redis в DNS ~4 с) медленные — сервер сайта может посчитать backend «выключенным» и до 15 с показывать «Sayt vaqtinça yangilanmoqda» на страницах без старой копии; после этого без кэша ~35 страниц/с, p95 ~1 с. С Redis: без кэша ~26–31 страниц/с, из кэша ~2 000 запросов/с, без ошибок.

**Запас «последнего удачного ответа» тоже в Redis** (`lastgood`, `/2`): при падении backend старая копия находится, даже если страницу открывал другой процесс Node или сервер сайта перезапускался. Вернулся ли backend — проверяется в фоне, пользователь не ждёт (только самый первый запрос каждого процесса ждёт timeout backend — 8 с).

**Нагрузочный тест (локально, 8-ядерный компьютер, 2026-11-29):** из кэша — 10 000 запросов за 5,3 с (~1 900 запросов/с, без ошибок, p99 52 мс). В обход кэша (каждый запрос отрисовывает страницу на сервере) — в 1 процессе ~13 страниц/с (p50 1,4 с), в 4 процессах ~27 страниц/с (p50 0,6 с); нагрузка на backend благодаря общему кэшу 79% → 11% CPU. Если у сервера много ядер, увеличьте `FRONTEND_WORKERS` (память: процессы × ~240 МБ).

### Использование с многих устройств: сжатие и общий IP

Сайт одновременно открывают с множества компьютеров, телефонов и медленных сетей. Поэтому в nginx:

- **gzip включён и сжимает один раз:** HTML главной ~152 КБ (без сжатия), после сжатия ~21 КБ (в 7 раз меньше). В реальном канале ограничением становится именно объём (на 1 Гбит/с без сжатия ≈ 800 запросов/с). Но **сжатие на каждый запрос очень дорогое**: в замере с `wrk` упало с 10 232 до 1 106 запросов/с (упор в CPU). Поэтому сжатие выполняется один раз при записи в кэш: внутренний сервер nginx (`127.0.0.1:8081`) сжимает ответ от Nuxt, сервер сайта **кэширует сжатую копию** и отдаёт её напрямую; редкому клиенту без поддержки сжатия распаковывает `gunzip on`. `/_nuxt/*` (JS, CSS) кэшируется так же. `proxy_ignore_headers Vary` — чтобы кэш не дробился из-за разных строк `Accept-Encoding` у браузеров. `gzip_proxied any` — сжатый ответ получают и клиенты за прокси операторов/компаний.
- **Настоящий IP:** nginx **перезаписывает** `X-Forwarded-For` значением `$remote_addr`, обойти лимит поддельным заголовком нельзя. За TLS-прокси/Cloudflare заполните `REAL_IP_FROM` (выше; `deploy/nginx/15-real-ip.sh` строит из него `set_real_ip_from` + `real_ip_header`), иначе все пользователи видны как один IP.
- **Размер загрузки:** на домене сайта `client_max_body_size 25m` (заявка 3×5 МБ, обращение и кабинет 10–20 МБ идут через Nuxt `/api/*`; стандартный 1 МБ nginx отклонял бы их с `413`). Точные лимиты ставят Nuxt (`assertUploadSize`) и backend.
- **Заголовки безопасности** (`deploy/nginx/security_headers.conf`): в HTML сайта и админки `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`; `X-Frame-Options` — на сайте `SAMEORIGIN`, в админке `DENY` (clickjacking). В ответы API заголовки ставит сам Django.
- **Кэш админ-панели:** `assets/*` (с хешем в имени) — год `immutable`, отсутствующий файл — `404`; `index.html` — `no-cache` (чтобы после деплоя браузер со старым `index.html` не запрашивал удалённый JS).
- **Общий IP (сеть университета, NAT мобильного оператора):** тысячи студентов могут выходить с одного IP. Поэтому в nginx намеренно нет `limit_req` по IP (запросы в секунду) (одно открытие страницы — ~40 запросов, общий IP быстро блокировался бы). Ограничено только число **одновременно обрабатываемых** запросов (`limit_conn`, ниже) — страница из кэша завершается за миллисекунды, поэтому обычные пользователи до этого предела не доходят. Защита — лимиты запросов в backend (`THROTTLE_*`, поиск и вход строже) и внешний слой (Cloudflare).
- **Немедленный отказ при перегрузке (`limit_conn`, 2026-11-25):** запрос сверх предела не ждёт в очереди 40 с ради 504 — он сразу получает `429`. Значения в корневом `.env`: `LIMIT_CONN_PER_IP` (страницы и `/_nuxt`, по умолчанию 100), `LIMIT_CONN_API_PER_IP` (`/api/`, API и админка, по умолчанию 30), `LIMIT_CONN_BACKEND` (всего одновременно к backend, по умолчанию 300). nginx не принимает значения больше 65 535. Если за NAT (например, Wi-Fi кампуса) растёт число 429 — увеличьте `LIMIT_CONN_API_PER_IP` или проверьте настройку `REAL_IP_FROM` (иначе все клиенты видны с IP прокси).
- **Защита от обхода кэша (`limit_req`, 2026-12-01):** ключ кэша nginx — адрес + query-string, поэтому разные случайные query (`/?r=1`, `/?r=2`…) отдаются не из кэша, а из Node. В тесте 60 параллельных таких запросов с одного IP перегружали Node, и некэшированные страницы замедлялись до 2–4 с. Теперь **только запросы страниц с query-string** ограничиваются по IP значением `LIMIT_REQ_QUERY_RATE` (по умолчанию `10r/s`, плюс 60 на короткий всплеск), сверх — `429`. Страницы без query не ограничиваются. Если за NAT при пагинации/фильтрах появляются 429 — увеличьте значение (например, `20r/s`).
- **Кэш браузера:** `/_nuxt/*` на год (в имени файла хеш), сама страница в браузере не хранится (каждый визит берёт новую копию из кэша nginx).

Проверка: `curl.exe -sI -H "Accept-Encoding: gzip" http://localhost:8080/` — в ответе должны быть `Content-Encoding: gzip` и `Vary: Accept-Encoding`. Скорость меряйте не `ab` (он шлёт HTTP/1.0, nginx не сжимает), а `wrk`: `docker run --rm --network uzswlu-prod_default williamyeh/wrk -t4 -c200 -d15s --latency -H "Accept-Encoding: gzip" http://nginx/`.

### Скрипт нагрузочного теста

`scripts/loadtest.ps1` (PowerShell 7+, `pwsh`) отправляет много параллельных запросов и показывает, сколько секунд ушло, скорость, задержку (p50/p95/p99), HTTP-статусы и кэш nginx (`X-Cache`: HIT/MISS/STALE):

```powershell
pwsh scripts/loadtest.ps1                         # 10 000 запросов, 100 параллельно, главная страница
pwsh scripts/loadtest.ps1 -Concurrency 200 -Warmup
pwsh scripts/loadtest.ps1 -Urls http://localhost:8080/,http://localhost:8080/ru,http://localhost:8080/en,http://localhost:8080/zh
```

Этот скрипт — для **проверки** кэша и ошибок: сам PowerShell медленный (~150–250 запросов/с), поэтому он меряет свой предел, а не предел сервера (даже при задержке 1–2 мс скорость выходит низкой). Настоящую скорость сервера меряйте `ab` в сети Docker (клиент подключается к nginx напрямую):

```powershell
docker network ls                       # имя должно быть uzswlu-prod_default
docker run --rm --network uzswlu-prod_default httpd:2.4-alpine ab -k -n 20000 -c 200 http://nginx/
```

В результате — `Requests per second`, `Time per request` и таблица задержек по процентилям (50%, 95%, 99%).

**Тест 10 000 одновременных запросов (2026-11-25, локально: 8 CPU, 4 ГБ, клиент в сети Docker).** Если слать из Windows на `localhost:8080`, порт-прокси Docker Desktop сам отбрасывает всё сверх ~2 000 — проводите тест изнутри сети Docker. Найденные и исправленные узкие места:

| Проблема | Исправление | До → после |
|---|---|---|
| `worker_connections 1024` в nginx переполнялся, соединения закрывались без ответа | `deploy/nginx/nginx.conf`: 16 384, `worker_rlimit_nofile 65535`, `backlog=4096`, внутренний `keepalive 256` | главная: 7 442 → **10 000** / 10 000 ответов (4.7 с) |
| backend по умолчанию 3 × 2 = 6 воркеров (не использует 8 CPU) | gunicorn по CPU (9 × 4), `--backlog 2048` | backend без кэша (9 × 4): **10 000** / 10 000 ответов, 10.7 с, без 504 (прежний замер был в режиме `DEBUG`/runserver, сравнивать нельзя) |
| лишняя нагрузка ждала в очереди | `limit_conn` → сразу 429 | 10 000 API-запросов с одного IP: 429 за ~2 с, сервер не занят |

Оставшийся предел: API сайта (`/api/home` и т. п.) проходит через один процесс Node (~400 запросов/с) — кэш Nuxt в памяти привязан к одному процессу (запрос очистки не доходит до всех экземпляров), поэтому он не кластеризован; избыток останавливает `LIMIT_CONN_BACKEND` с 429. `reuseport` пробовали — обрывалось ~13% соединений, не добавлен. Если тест и сервер на одной машине, цифры могут быть ниже, чем на настоящем сервере. Отправляйте только на свой сервер.

### Обновление кэша при изменении данных админом

Кэш backend сразу устаревает через `content_ver`. Для передних слоёв (`backend/apps/api/edge.py`) после сохранения в фоне (последовательные сохранения сливаются в одно обновление, сохранение никогда не блокируется):

1. **Очищается кэш Nuxt:** `POST EDGE_PURGE_URL` (`http://frontend:3000/api/_purge`, `Authorization: Bearer <API_TOKEN>`). Endpoint без токена — 401, если токен не настроен — 404; наружу nginx его не открывает.
2. **Обновляется кэш nginx:** в открытом nginx нет `purge`, поэтому главные страницы (`EDGE_REFRESH_URLS`, 4 языка) **и все страницы, открытые за последние 11 минут** (Nuxt запоминает их в Redis — `frontend/server/utils/hot-pages.ts`; возвращает в ответе `/api/_purge`, не более 400, с `?query` — 50) запрашиваются по 6 параллельно с заголовком `X-Cache-Refresh: <EDGE_REFRESH_TOKEN>` — nginx обходит кэш и сохраняет новую копию. **Важно:** ключ кэша nginx — `$scheme$host$request_uri`, поэтому запрос обновления отправляется с `Host: <домен SITE_URL>` (даже на адрес `http://nginx/`) — иначе новая копия записалась бы под другим ключом, и настоящие посетители после изменения получали бы старую страницу.

Результат (замер на локальном prod, 2026-12-02): после сохранения в админке главная обновляется за **2–3 с**, остальные открытые страницы (новость, событие, документы, контакты…) — за **~3–12 с** (раньше они оставались старыми ~31 с, `proxy_cache_valid`). Страница, которой нет в кэше nginx, при первом открытии берётся из Node свежей. Внутренний кэш Nuxt общий в Redis — очистка доходит до всех процессов Node. Если настройки пусты (локально), механизм выключен.

### Защита UUID, токенов и ресурсов

- **UUID в имени файла** (`appeals/2026/11/<uuid>.pdf`) — чтобы адрес нельзя было угадать, но это **не проверка прав**. Защита — права endpoint’а: закрытые файлы (`/api/cms/private/…`) только для superadmin, через `safe_join` (`../` не проходит), всегда `attachment`, `nosniff`, `no-store`; в открытом `/media/` их нет.
- **Документы кабинета** привязаны к владельцу: даже зная идентификатор (`pk`) документа другого сотрудника, его нельзя удалить/посмотреть (запрос `StaffDocument` фильтруется по `hemis_id`; тест: `CabinetOwnershipTests`).
- **`API_TOKEN`** — только между сервером Nuxt и backend (`Authorization: Bearer`), в браузер не попадает (`runtimeConfig.apiToken` — не `public`). Замена без простоя: `API_TOKEN=новый,старый`. Запросы с токеном минуют лимит `public`, поэтому **не пишите его в логи, сообщения об ошибках и переменные `NUXT_PUBLIC_*`**.
- В ключ кэша личные данные не попадают: кабинет, поиск и `/api/**` — `Cache-Control: no-store`, nginx их не сохраняет.
