# 10. Serverga chiqarish

> Hozirgi `docker-compose.yml` — **lokal** muhit uchun (kod konteynerga ulanadi, `runserver`/dev server). Productionda `DEBUG=false` bo‘ladi: backend gunicorn bilan ishlaydi, sayt va admin esa build qilingan holda xizmat qiladi, oldida nginx (HTTPS) turadi.

## Chiqishdan oldin tekshiruv ro‘yxati

| # | Tekshiruv | Qanday | Nega |
|---|---|---|---|
| 1 | `DEBUG=false` | `backend/.env` | debug sahifasi sirni chiqarib yuboradi |
| 2 | `SECRET_KEY` — uzun tasodifiy (≥ 50 belgi) | `uzswlu.W003` | JWT va sessiyalar shunga tayanadi |
| 3 | `ALLOWED_HOSTS` — faqat o‘z domeningiz | `uzswlu.W004` | Host-sarlavha hujumi |
| 4 | `TRUSTED_ORIGINS` — faqat `https://` domenlar (localhost yo‘q) | `uzswlu.W007` | cookie/token bilan so‘rov yuboriladigan manzillar |
| 5 | `API_TOKEN` ≥ 24 belgi, frontendda `NUXT_API_TOKEN` bilan bir xil | `uzswlu.W001/W002` | ochiq API faqat saytdan |
| 6 | `NUM_PROXIES=1` (nginx), Cloudflare bilan — `2` | `uzswlu.W005` | aks holda hamma foydalanuvchi bitta IP bo‘lib qoladi |
| 7 | `API_DOCS_PUBLIC=false` | `uzswlu.W006` | Swagger faqat admin kirganlarga |
| 8 | `BACKUP_ENABLED=true`, `BACKUP_DIR` alohida diskda, `BACKUP_COPY_TO` to‘ldirilgan | `uzswlu.W008/W009` | disk buzilsa hammasi yo‘qolmasin |
| 9 | `SUPERADMIN_PASSWORD` kuchli (≥ 12 belgi) | — | birinchi superadmin shu bilan yaratiladi |
| 10 | `REQUIRE_2FA_ROLES=superadmin` (tavsiya) | — | admin hisobini o‘g‘irlashdan himoya |
| 11 | `COOKIE_SECURE=true` (sukut), HTTPS ishlayapti | brauzerda qulf belgisi | cookie faqat HTTPS orqali |
| 12 | `PUBLIC_SERVER_URL=https://api.sizning.uz` | `.env` | media havolalari to‘g‘ri chiqishi uchun |
| 12a | **`NUXT_PUBLIC_SITE_URL=https://sizning.uz`** (`frontend/.env`) | `curl https://sizning.uz/sitemap.xml \| head` — manzillar `localhost` emas, domen bilan boshlansin | canonical, hreflang, sitemap va Telegram preview shundan; aks holda qidiruv tizimlariga `localhost` ko‘rsatiladi |
| 12b | `SWAGGER_SERVER_URL=https://api.uzswlu.uz` (sukut) | Swagger → «Servers» ro‘yxati | «Try it out» va curl misollari doim production API'ga boradi ([05-swagger](05-swagger.md)) |
| 13 | HEMIS: `HEMIS_API_URL`, `HEMIS_API_TOKEN` | [08-hemis-kesh](08-hemis-kesh.md) | bo‘sh bo‘lsa — namuna ma’lumot |
| 14 | `pgdata`, `media`, `private`, `backups` — doimiy volume | `docker volume ls` | konteyner o‘chsa ma’lumot saqlansin |

Hammasini bitta buyruq tekshiradi:

```bash
docker compose exec backend python manage.py check --deploy
docker compose exec backend python manage.py check        # uzswlu.W00x ogohlantirishlari
docker compose exec backend python manage.py backup --status
```

Natija **ogohlantirishsiz** bo‘lsa — sozlamalar to‘g‘ri.

## Server tuzilmasi (tavsiya)

```
Internet ─► nginx :443 (HTTPS)
              ├─ sizning.uz          ─► Nuxt server   127.0.0.1:3000
              ├─ admin.sizning.uz    ─► statik fayllar (admin/dist) + /api/ ─► backend
              └─ api.sizning.uz      ─► backend       127.0.0.1:8000  (+ /media/ to‘g‘ridan-to‘g‘ri)
Backend ─► PostgreSQL (tashqaridan yopiq)
```

- Baza porti (`5433`) **tashqariga ochilmasin** (`127.0.0.1` ga bog‘langan).
- `private/` papkasi (xodim hujjatlari) nginx orqali **ochilmaydi** — faqat backend (ruxsat tekshiruvi bilan) beradi.

## nginx namunasi (api va admin)

```nginx
# /etc/nginx/conf.d/uzswlu.conf — o‘zingizning domeningizga moslang
server {
  listen 443 ssl http2;
  server_name api.sizning.uz;
  # ssl_certificate / ssl_certificate_key — Let's Encrypt (certbot)

  client_max_body_size 25m;                 # yuklash chegarasi backenddagi BODY_LIMITS/UPLOAD_LIMITS bilan mos

  location /media/ {                        # yuklangan ochiq rasmlar
    alias /srv/uzswlu/media/;
    expires 7d;
    add_header X-Content-Type-Options nosniff;
  }
  location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;   # NUM_PROXIES=1 shunga tayanadi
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
  location / { try_files $uri /index.html; }    # SPA marshrutlari
}
```

> `X-Forwarded-For` ni **ustiga yozing** (`$remote_addr`), `$proxy_add_x_forwarded_for` emas — aks holda foydalanuvchi soxta IP yuborib so‘rov cheklovini aylanib o‘tadi.

## Yuklama va tezlik (1000+ bir vaqtdagi foydalanuvchi)

**Sinov natijasi (sandbox, 2 yadro, SQLite — taxminiy):** backend API ~500 so‘rov/soniya beradi, 1000 so‘rov bir lahzada kelsa ham hammasi ~3 soniyada, xatosiz javob oladi (o‘rtacha so‘rov — 5 ms). Sayt tomoni (Nuxt, sahifani serverda chizish) sinalmagan — u eng og‘ir qism, shuning uchun quyidagi qatlamlar kerak.

So‘rov yo‘li va har qatlamdagi kesh — foydalanuvchi baza yoki HEMIS’gacha deyarli yetib bormaydi:

| Qatlam | Nima qiladi | Muddat |
|---|---|---|
| nginx `proxy_cache` | tayyor sahifa HTML’i, Node’ga so‘rov bormaydi | 30–60 s (+ eskirgan nusxa xatoda); admin saqlasa darrov yangilanadi |
| Nuxt `routeRules` (`frontend/nuxt.config.ts`) | sahifalarga `s-maxage=30, stale-while-revalidate=30` sarlavhasi (Node'da alohida sahifa keshi yo‘q — ketma-ket «eskisini berib yangilash» kontentni 2 daqiqagacha kechiktirardi) | 30 s (+30 s) |
| Nuxt `server/api` kesh | `/api/home`, `/api/site` va boshqalar; admin saqlasa tozalanadi (`/api/_purge`); eskirgan nusxa **berilmaydi** (`swr: false`) — asosiy kesh backendda | 5 s |
| nginx `/api/` | **keshlanmaydi** (`proxy_cache off`, brauzerga `no-cache`) | — |
| «Oxirgi yaxshi javob» | backend o‘chsa, saqlangan nusxa | 3 soat |
| Backend ochiq javob keshi (`PUBLIC_CACHE_SECONDS`) | bazaga qayta bormaydi, kontent o‘zgarsa darhol yangilanadi; **to‘dan himoya**: muddati tugaganda (yoki kesh bo‘shaganda) bazaga bitta so‘rov boradi, qolgan minglablari eski nusxani oladi yoki natijani kutadi (`PUBLIC_CACHE_STALE_SECONDS`) | 60 s (+ 300 s eski nusxa) |

**HEMIS ta’siri:** ochiq sahifa so‘rovi HEMIS’ga **bormaydi** — talaba/xodim ma’lumotlari bazadagi nusxadan o‘qiladi (`HEMIS_CACHE_SECONDS`), nusxa esa alohida sinxronlash bilan yangilanadi. HEMIS sekin yoki o‘chiq bo‘lsa, sayt eski nusxani ko‘rsatadi, qotmaydi (o‘chirgich: `backend/apps/hemis/guard.py`). Faqat HEMIS orqali **kirish** (OAuth) HEMIS’ga boradi — u alohida cheklangan (`THROTTLE_HEMIS_AUTH`).

### Nginx: sayt uchun kesh va bir nechta Node nusxasi

```nginx
proxy_cache_path /var/cache/nginx/uzswlu levels=1:2 keys_zone=site:50m max_size=1g inactive=10m use_temp_path=off;

upstream nuxt {                       # Node bitta yadroda ishlaydi — yadro soniga qarab nusxa ishga tushiring
  least_conn;
  server 127.0.0.1:3000;
  server 127.0.0.1:3001;              # PORT=3001 node .output/server/index.mjs
  keepalive 64;
}

server {
  listen 443 ssl http2;
  server_name sizning.uz;

  location /_nuxt/ {                  # fayl nomida xesh bor — bir yil keshlanadi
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
    proxy_cache_valid 200 60s;        # sayt `Cache-Control` bergan sahifalar (kabinet, qidiruv) keshlanmaydi
    proxy_cache_lock on;              # bir xil sahifaga 1000 ta so‘rov — Node’ga bittasi boradi
    proxy_cache_background_update on;
    proxy_cache_use_stale error timeout updating http_500 http_502 http_503 http_504;
    add_header X-Cache $upstream_cache_status;   # HIT/MISS/STALE — tekshirish uchun
  }
}
```

Backend (gunicorn) uchun: `WEB_CONCURRENCY` bo‘sh bo‘lsa — avtomatik yadro soni × 2 + 1 (ko‘pi bilan 9), `WEB_THREADS` sukut 4. Jami bazaga ulanish ≈ jarayon × oqim (9 × 4 = 36) — PostgreSQL `max_connections` (sukut 100) dan kam bo‘lsin. Kesh umumiy bo‘lishi uchun productionda **Redis** (`REDIS_URL`) bo‘lsin, aks holda har gunicorn jarayoni alohida kesh va alohida so‘rov-cheklov hisoblagichi yuritadi.

**Production’da tekshirish** (ishga tushirgach, 1–2 daqiqa): `curl -sI https://sizning.uz/ | grep -i x-cache` ikkinchi marta `HIT` bo‘lishi kerak; `hey -n 1000 -c 200 https://sizning.uz/` (yoki `ab`) natijasida xato 0 va p95 ~100 ms dan past bo‘lishi kerak.

## Sayt SEO (qidiruv va ijtimoiy tarmoq)

| Tekshiruv | Qanday |
|---|---|
| `https://sizning.uz/robots.txt` oxirida `Sitemap: https://sizning.uz/sitemap.xml` | brauzer / `curl` |
| `/sitemap.xml` ichida 4 til (`/ru/…`, `/en/…`, `/zh/…`) va yangiliklar, fakultetlar, xodimlar | `curl -s https://sizning.uz/sitemap.xml \| grep -c "<url>"` |
| Sahifa manbasida `<link rel="canonical">` va `hreflang` domen bilan | «Sahifa manbasini ko‘rish» |
| Telegram preview | havolani o‘zingizga yuboring (kesh uchun `@WebpageBot` orqali yangilanadi) |
| Google Search Console / Yandex Webmaster | `sitemap.xml` ni qo‘shing |

Nginx saytga `Host` va `X-Forwarded-Proto` ni uzatsin — `NUXT_PUBLIC_SITE_URL` bo‘sh bo‘lsa domen shulardan olinadi.

## Yangilash tartibi

1. **Zaxira**: `docker compose exec backend python manage.py backup` (katta o‘zgarishda — `backup --pin FAYL`).
2. `git pull` (faqat tekshirilgan filial).
3. `docker compose up -d --build backend nightly frontend admin` (yoki serverdagi build tizimi).
4. Backend ishga tushganda migratsiyalar avtomatik qo‘llanadi (`docker-entrypoint.sh`).
5. Tekshiruv: `docker compose ps` (hammasi `healthy`), `curl https://api.sizning.uz/healthz`, admin panelga kirish, saytda yangilik ochilishi.

## Orqaga qaytarish

| Holat | Amal |
|---|---|
| Yangi kod xato beryapti, baza o‘zgarmagan | oldingi `git` versiyasiga qaytib, qayta `up -d --build` |
| Migratsiya bazani buzdi / ma’lumot yo‘qoldi | `python manage.py restore --yes` (oxirgi zaxira) yoki `restore 2026-08-15 --yes` — [07-zaxira](07-zaxira.md) |
| Faqat media yo‘qoldi | zaxira arxividan `media/` ni tiklash ([07-zaxira](07-zaxira.md)) |

`restore` avval joriy holatning xavfsizlik nusxasini oladi, shuning uchun qaytarishni ham qaytarish mumkin.

## Kundalik monitoring

| Nima | Qanday |
|---|---|
| Server tirikmi | `/healthz` (uptime-monitorga ulang: UptimeRobot va h.k.) |
| Zaxira yangimi | `backup --status` (0 — yangi, 1 — eskirgan; cron/monitoringga mos) |
| HEMIS yangimi | Admin panel → Boshqaruv paneli (HEMIS kartasi) |
| Xatolar | `docker compose logs --since 1h backend` |
| Disk | `df -h`, `docker system df` — `backups/` va `media/` o‘sadi |
| Kutubxona zaifliklari | oyiga bir marta `pip-audit`, `npm audit` (CI ham bajaradi) |

## Keyingi qadam

Muammo chiqsa: [11-muammolar](11-muammolar.md). Zaxira: [07-zaxira](07-zaxira.md).

### Tayyor production tuzilmasi: `docker-compose.prod.yml` (nginx + Redis + gunicorn)

Yuqoridagi tavsiyalarning hammasi repoda tayyor va lokalda sinab ko‘rish mumkin (lokal `docker-compose.yml` dev uchun, bunda nginx va Redis yo‘q):

| Xizmat | Vazifasi |
|---|---|
| `nginx` (`deploy/nginx/`) | sayt keshi (`proxy_cache`, `proxy_cache_lock` = single-flight, `background_update` + `use_stale` = stale-while-revalidate), API va admin (statik) |
| `frontend` (`frontend/Dockerfile`) | Nuxt build, Node serveri — bir nechta jarayonda (`node-cluster`, `NITRO_CLUSTER_WORKERS` = ildiz `.env` dagi `FRONTEND_WORKERS`, standart 4; har jarayon ~150–240 MB), ichki kesh Redis'da (`NUXT_REDIS_URL=redis://redis:6379/2`) |
| `backend` | gunicorn, `DEBUG=false`, `REDIS_URL=redis://redis:6379/1`, `NUM_PROXIES=1` |
| `redis` | umumiy kesh va so‘rov-cheklov hisobi; `volatile-lru` (xotira to‘lsa faqat muddatli kesh o‘chadi, `content_ver` hisoblagichi saqlanadi) |
| `db`, `nightly` | PostgreSQL, kechki vazifalar (zaxira, HEMIS) |

```bash
cp .env.docker.example .env.docker; cp backend/.env.example backend/.env; cp frontend/.env.example frontend/.env
# backend/.env: SECRET_KEY, SUPERADMIN_PASSWORD, API_TOKEN;  frontend/.env: NUXT_API_TOKEN (xuddi shu)
echo "EDGE_REFRESH_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')" >> .env
docker compose -f docker-compose.prod.yml up -d --build
curl -sI http://localhost:8080/ | grep -i x-cache      # 1-so‘rov MISS, keyingisi HIT
```

Domenlar ildiz `.env` dan olinadi (`SITE_HOST`, `ADMIN_HOST`, `API_HOST`, `HTTP_PORT`) va backendning `ALLOWED_HOSTS`/`TRUSTED_ORIGINS`/`PUBLIC_SERVER_URL` ga avtomatik beriladi. **http da** (HTTPS siz, lokal sinov) admin panelga kirish uchun ildiz `.env` ga `COOKIE_SECURE=false` yozing; haqiqiy serverda (HTTPS) yozmang.

`EDGE_REFRESH_TOKEN` majburiy: u bo‘sh bo‘lsa nginx hamma so‘rovni keshdan chetlab o‘tkazardi, shuning uchun compose kalitsiz ishga tushmaydi (CI buni tekshiradi). TLS (HTTPS) shu tuzilma oldida turadi (certbot, Cloudflare yoki yuk balansirovchi). Shunda ildiz `.env` ga oldingi proksi manzillarini yozing — **`REAL_IP_FROM`** (CIDR, bo‘sh joy yoki vergul bilan; shu hostdagi nginx/certbot → odatda `172.16.0.0/12`, Cloudflare → uning IP diapazonlari). Faqat shu manzillardan kelgan so‘rovda nginx mijozning haqiqiy IP’sini `X-Forwarded-For` dan oladi va `X-Forwarded-Proto: https` ga ishonadi; backendga baribir bitta qiymat boradi, shuning uchun bu tuzilmada **`NUM_PROXIES=1` qoladi**. `REAL_IP_FROM` bo‘sh bo‘lsa, hamma foydalanuvchi proksi IP’si bilan (bitta IP) va `http` bo‘lib ko‘rinadi. Port to‘g‘ridan-to‘g‘ri internetga ochiq bo‘lsa, keng diapazon yozmang — soxta `X-Forwarded-For` ga ishonilib qoladi.

**Redis kerak bo‘lgan joylar:** (1) backend ochiq javob keshi va to‘dan himoya qulfi (`cache.add`) barcha gunicorn jarayonlari uchun bitta bo‘lishi; (2) so‘rov cheklovi (`throttle`) hisobi jarayonlar/serverlar orasida umumiy bo‘lishi; (3) `content_ver` (kontent versiyasi) hamma jarayonda bir xil ko‘rinishi. Redis bo‘lmasa fayl keshi ishlaydi (bitta server uchun yetadi, sekinroq). (4) sayt serverining ichki keshi (`/2`) barcha Node jarayonlari uchun bitta: admin saqlaganda `/api/_purge` hammasini birdan tozalaydi. **Redis o‘chsa sayt ishlayveradi:** sayt serveri ichki keshni chetlab o‘tadi (`frontend/server/plugins/cache-redis.ts`), backend esa (`apps/core/cache.py`, `ResilientRedisCache`) Redis xatosida unga bormay (qayta urinishsiz — redis-py 6 standart 3 marta urinardi), jarayon xotirasidagi zaxira keshga o‘tadi va Redis qaytganini **fonda** har 15 s `PING` bilan tekshiradi — ochiq API, qulflar, so‘rov cheklovi va login bloklash hisoblari ishlashda davom etadi (faqat har gunicorn jarayoni uchun alohida). Ulanish/javob vaqti 1 s bilan cheklangan; Redis qaytgach o‘zi unga qaytadi. O‘lchov (lokal): Redis o‘chgandan keyingi dastlabki bir necha soniya (Redis manzilini DNS’da qidirish ~4 s) sekin — sayt serveri backendni «o‘chiq» deb hisoblab, eski nusxasi yo‘q sahifalarda 15 s gacha «Sayt vaqtinça yangilanmoqda» ko‘rsatishi mumkin; shundan keyin keshsiz ~35 sahifa/s, p95 ~1 s. Redis bor: keshsiz ~26–31 sahifa/s, keshdan ~2 000 so‘rov/s, xatosiz.

**«Oxirgi yaxshi javob» zaxirasi ham Redis’da** (`lastgood`, `/2`): backend o‘chsa, sahifani boshqa Node jarayoni ochgan bo‘lsa ham yoki sayt serveri qayta ishga tushgan bo‘lsa ham eski nusxa topiladi. Backend o‘chiq paytda u qaytdimi — fonda tekshiriladi, foydalanuvchi kutmaydi (faqat har jarayonning eng birinchi so‘rovi backend timeout’ini — 8 s — kutadi).

**Yuklama sinovi (lokal, 8 yadroli kompyuter, 2026-11-29):** keshdan — 10 000 so‘rov 5,3 s (~1 900 so‘rov/s, xatosiz, p99 52 ms). Keshni chetlab (har so‘rovda sahifa serverda chiziladi) — 1 jarayonda ~13 sahifa/s (p50 1,4 s), 4 jarayonda ~27 sahifa/s (p50 0,6 s); backend yuklamasi umumiy kesh tufayli 79% → 11% CPU. Server yadrolari ko‘p bo‘lsa `FRONTEND_WORKERS` ni oshiring (xotira: jarayon × ~240 MB).

### Ko‘p qurilmadan foydalanish: siqish va umumiy IP

Sayt bir vaqtda ko‘plab kompyuter, telefon va sekin tarmoqdan ochiladi. Shuning uchun nginx’da:

- **gzip yoqilgan va bir marta siqiladi:** bosh sahifa HTML’i ~152 KB (siqilmagan), siqilgach ~21 KB (7 baravar kam). Real kanalda aynan hajm chegara bo‘ladi (1 Gbit/s da siqilmasa ≈ 800 so‘rov/s). Lekin **har so‘rovda siqish juda qimmat**: o‘lchovda `wrk` bilan 10 232 → 1 106 so‘rov/s ga tushdi (CPU to‘siq). Shuning uchun siqish keshga yozishda bir marta bajariladi: nginx ichki serveri (`127.0.0.1:8081`) Nuxtdan olgan javobni siqadi, sayt serveri **siqilgan nusxani keshlaydi** va to‘g‘ridan-to‘g‘ri beradi; siqishni bilmaydigan kam uchraydigan mijozga `gunzip on` ochib beradi. `/_nuxt/*` (JS, CSS) ham xuddi shunday keshlanadi. `proxy_ignore_headers Vary` — brauzerlarning `Accept-Encoding` qatori har xil bo‘lgani uchun kesh bo‘linib ketmasin. `gzip_proxied any` — operator/kompaniya proksilari ortidagi mijozlarga ham siqilgan javob beriladi.
- **Real IP:** nginx `X-Forwarded-For` ni `$remote_addr` bilan **ustiga yozadi**, soxta sarlavha bilan so‘rov cheklovini aylanib o‘tib bo‘lmaydi. Oldingi TLS proksi/Cloudflare orqasida `REAL_IP_FROM` ni to‘ldiring (yuqorida; `deploy/nginx/15-real-ip.sh` undan `set_real_ip_from` + `real_ip_header` yasaydi), aks holda hamma foydalanuvchi bitta IP bo‘lib ko‘rinadi.
- **Yuklash hajmi:** sayt domenida `client_max_body_size 25m` (ariza 3×5 MB, murojaat va kabinet 10–20 MB Nuxt `/api/*` orqali o‘tadi; nginx standarti 1 MB ularni `413` bilan rad etardi). Aniq cheklovni Nuxt (`assertUploadSize`) va backend qo‘yadi.
- **Xavfsizlik sarlavhalari** (`deploy/nginx/security_headers.conf`): sayt va admin HTML’ida `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`; `X-Frame-Options` — saytda `SAMEORIGIN`, admin panelda `DENY` (clickjacking). API javoblariga sarlavhalarni Django o‘zi qo‘yadi.
- **Admin panel keshi:** `assets/*` (nomida xesh) — bir yil `immutable`, yo‘q fayl `404`; `index.html` — `no-cache` (deploy’dan keyin brauzer eski `index.html` bilan o‘chirilgan JS’ni so‘ramasin).
- **Umumiy IP (universitet tarmog‘i, mobil operator NAT):** minglab talaba bitta IP’dan chiqishi mumkin. Shuning uchun nginx’da IP bo‘yicha `limit_req` (soniyadagi so‘rovlar) ataylab qo‘yilmagan (bitta sahifa ochilishi ~40 so‘rov, umumiy IP tez bloklanib qolardi). Faqat **bir vaqtda ishlanayotgan** so‘rovlar soni cheklanadi (`limit_conn`, quyida) — keshdan beriladigan sahifa millisekundlarda tugagani uchun bu chegaraga oddiy foydalanuvchilar yetmaydi. Himoya backenddagi so‘rov cheklovi (`THROTTLE_*`, qidiruv va login qattiqroq) va tashqi qatlam (Cloudflare) bilan.
- **Ortiqcha yukni darhol rad etish (`limit_conn`, 2026-11-25):** chegaradan oshgan so‘rov navbatda 40 s kutib 504 olmaydi — darhol `429` oladi. Qiymatlar ildiz `.env` da: `LIMIT_CONN_PER_IP` (sahifa va `/_nuxt`, sukut 100), `LIMIT_CONN_API_PER_IP` (`/api/`, API va admin, sukut 30), `LIMIT_CONN_BACKEND` (backendga jami bir vaqtda, sukut 300). nginx 65 535 dan kattasini qabul qilmaydi. NAT ortida (masalan, kampus Wi-Fi) 429 ko‘paysa — `LIMIT_CONN_API_PER_IP` ni oshiring yoki `REAL_IP_FROM` to‘g‘ri sozlanganini tekshiring (aks holda hamma mijoz proksi IP’sida ko‘rinadi).
- **Keshni chetlab o‘tishga qarshi (`limit_req`, 2026-12-01):** nginx kesh kaliti manzil + query-string, shuning uchun har xil tasodifiy query (`/?r=1`, `/?r=2`…) keshdan emas, Node’dan beriladi. Sinovda bitta IP’dan 60 parallel shunday so‘rov Node’ni to‘ldirib, keshda yo‘q sahifalarni 2–4 s ga sekinlatdi. Endi **faqat query-string’li** sahifa so‘rovlari bitta IP’dan `LIMIT_REQ_QUERY_RATE` (sukut `10r/s`, qisqa to‘lqin uchun +60) bilan cheklanadi, ortig‘i — `429`. Query’siz sahifalar cheklanmaydi. NAT ortida sahifalash/filtrlarda 429 ko‘rinsa — qiymatni oshiring (masalan `20r/s`).
- **Brauzer keshi:** `/_nuxt/*` bir yil (fayl nomida xesh bor), sahifaning o‘zi brauzerda saqlanmaydi (har tashrif yangi nusxani nginx keshidan oladi).

Tekshirish: `curl.exe -sI -H "Accept-Encoding: gzip" http://localhost:8080/` — javobda `Content-Encoding: gzip` va `Vary: Accept-Encoding` bo‘lishi kerak. Tezlikni `ab` bilan emas (u HTTP/1.0 yuboradi, nginx siqmaydi), `wrk` bilan o‘lchang: `docker run --rm --network uzswlu-prod_default williamyeh/wrk -t4 -c200 -d15s --latency -H "Accept-Encoding: gzip" http://nginx/`.

### Yuk sinovi skripti

`scripts/loadtest.ps1` (PowerShell 7+, `pwsh`) ko‘p parallel so‘rov yuboradi va necha soniya ketganini, tezlikni, kechikishni (p50/p95/p99), HTTP holatlarini va nginx keshini (`X-Cache`: HIT/MISS/STALE) ko‘rsatadi:

```powershell
pwsh scripts/loadtest.ps1                         # 10 000 so‘rov, 100 parallel, bosh sahifa
pwsh scripts/loadtest.ps1 -Concurrency 200 -Warmup
pwsh scripts/loadtest.ps1 -Urls http://localhost:8080/,http://localhost:8080/ru,http://localhost:8080/en,http://localhost:8080/zh
```

Bu skript kesh va xatolarni **tekshirish** uchun: PowerShell’ning o‘zi sekin (~150–250 so‘rov/s), shuning uchun u serverning chegarasini emas, o‘zining chegarasini o‘lchaydi (kechikish 1–2 ms bo‘lsa ham tezlik past chiqadi). Serverning haqiqiy tezligini Docker tarmog‘ida `ab` bilan o‘lchang (klient nginx’ga to‘g‘ridan-to‘g‘ri ulanadi):

```powershell
docker network ls                       # nomi uzswlu-prod_default bo‘lishi kerak
docker run --rm --network uzswlu-prod_default httpd:2.4-alpine ab -k -n 20000 -c 200 http://nginx/
```

Natijada `Requests per second`, `Time per request` va foizli kechikish jadvali (50%, 95%, 99%) chiqadi.

**10 000 ta bir vaqtdagi so‘rov sinovi (2026-11-25, lokal: 8 CPU, 4 GB, klient Docker tarmog‘ida).** Windows’dan `localhost:8080` ga yuborilsa Docker Desktop port-proksisi ~2 000 tadan ortig‘ini o‘zi tashlaydi — sinovni Docker tarmog‘i ichidan o‘tkazing. Topilgan va tuzatilgan tor joylar:

| Muammo | Tuzatish | Oldin → keyin |
|---|---|---|
| nginx `worker_connections 1024` to‘lib, ulanishlar javobsiz yopilardi | `deploy/nginx/nginx.conf`: 16 384, `worker_rlimit_nofile 65535`, `backlog=4096`, ichki `keepalive 256` | bosh sahifa: 7 442 → **10 000** / 10 000 javob (4.7 s) |
| backend sukut 3 × 2 = 6 ishchi (8 CPU’dan foydalanmaydi) | gunicorn CPU bo‘yicha (9 × 4), `--backlog 2048` | keshsiz backend (9 × 4): **10 000** / 10 000 javob, 10.7 s, 504 yo‘q (oldingi o‘lchov `DEBUG`/runserver rejimida bo‘lgani uchun taqqoslanmaydi) |
| ortiqcha yuk navbatda kutardi | `limit_conn` → darhol 429 | bitta IP’dan 10 000 ta API so‘rovi: ~2 s da 429, server band bo‘lmaydi |

Qolgan chegara: sayt API’si (`/api/home` va h.k.) bitta Node jarayonidan o‘tadi (~400 so‘rov/s) — Nuxt’ning xotiradagi keshi bitta jarayonga bog‘liq (tozalash so‘rovi hamma nusxaga yetmaydi), shuning uchun klaster qilinmagan; ortiqchasini `LIMIT_CONN_BACKEND` 429 bilan to‘xtatadi. `reuseport` sinab ko‘rildi — ulanishlarning ~13% i uzildi, qo‘shilmagan. Sinov va server bir mashinada bo‘lsa raqamlar haqiqiy serverdan past bo‘lishi mumkin. Faqat o‘z serveringizga yuboring.

### Admin ma’lumotni o‘zgartirganda keshni yangilash

Backend keshi `content_ver` bilan darrov eskiradi. Oldindagi qatlamlar uchun (`backend/apps/api/edge.py`) saqlashdan keyin fonda (ketma-ket saqlashlar bitta yangilanishga birlashadi, saqlash hech qachon to‘xtamaydi):

1. **Nuxt keshi tozalanadi:** `POST EDGE_PURGE_URL` (`http://frontend:3000/api/_purge`, `Authorization: Bearer <API_TOKEN>`). Endpoint tokensiz 401, token sozlanmagan bo‘lsa 404; nginx uni tashqariga ochmaydi.
2. **nginx keshi yangilanadi:** ochiq nginx’da `purge` yo‘q, shuning uchun bosh sahifalar (`EDGE_REFRESH_URLS`, 4 til) **va so‘nggi 11 daqiqada ochilgan barcha sahifalar** (Nuxt ularni Redis’da eslab qoladi — `frontend/server/utils/hot-pages.ts`; `/api/_purge` javobida qaytaradi, eng ko‘pi 400 ta, `?query`’lilar 50 ta) 6 tadan parallel `X-Cache-Refresh: <EDGE_REFRESH_TOKEN>` sarlavhasi bilan so‘raladi — nginx keshni chetlab o‘tib yangi nusxani saqlaydi. **Muhim:** nginx kesh kaliti `$scheme$host$request_uri`, shuning uchun yangilash so‘rovi `Host: <SITE_URL domeni>` bilan yuboriladi (`http://nginx/` manzili bo‘lsa ham) — aks holda yangi nusxa boshqa kalitga yozilib, haqiqiy mehmonlarga bir o‘zgarish eski sahifa berilardi.

Natija (lokal prod o‘lchovi, 2026-12-02): admin saqlagach bosh sahifa **2–3 s**, boshqa ochilgan sahifalar (yangilik, tadbir, hujjatlar, aloqa…) **~3–12 s** ichida yangilanadi (avval ular `proxy_cache_valid` — ~31 s eski turardi). Nginx keshida bo‘lmagan sahifa birinchi ochilishda Node’dan yangisi olinadi. Ichki Nuxt keshi Redis’da umumiy — tozalash barcha Node jarayonlariga yetadi. Sozlamalar bo‘sh bo‘lsa (lokal) bu mexanizm o‘chiq.

### UUID, token va resurslarni himoya qilish

- **UUID fayl nomida** (`appeals/2026/11/<uuid>.pdf`) manzilni taxmin qilib bo‘lmasligi uchun, lekin **ruxsat tekshiruvi emas**. Himoya — endpoint huquqi: yopiq fayllar (`/api/cms/private/…`) faqat superadmin uchun, `safe_join` bilan (`../` o‘tmaydi), har doim `attachment`, `nosniff`, `no-store`; ochiq `/media/` da ular yo‘q.
- **Kabinet hujjatlari** egasiga bog‘langan: boshqa xodimning hujjat identifikatorini (`pk`) bilsa ham o‘chirib/ko‘rib bo‘lmaydi (`StaffDocument` so‘rovi `hemis_id` bo‘yicha filtrlanadi; test: `CabinetOwnershipTests`).
- **`API_TOKEN`** faqat Nuxt serveri ↔ backend orasida (`Authorization: Bearer`), brauzerga chiqmaydi (`runtimeConfig.apiToken` — `public` emas). Almashtirish uzluksiz: `API_TOKEN=yangi,eski`. Token bilan kelgan so‘rovlar `public` limitidan o‘tadi, shuning uchun uni **loglarga, xato xabarlariga va `NUXT_PUBLIC_*` o‘zgaruvchilariga yozmang**.
- Kesh kalitiga shaxsiy ma’lumot kirmaydi: kabinet, qidiruv va `/api/**` — `Cache-Control: no-store`, nginx ularni saqlamaydi.
