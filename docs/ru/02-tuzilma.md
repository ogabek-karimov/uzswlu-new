# 2. Структура: папки, архитектура, поток данных

## Карта репозитория

| Папка / файл | Что | Точка входа |
|---|---|---|
| `backend/` | Django 5.2 + DRF: API, API админ-панели, HEMIS, резервные копии | `backend/manage.py`, `backend/config/settings.py` |
| `frontend/` | сайт на Nuxt 4 (Tailwind 4, 4 языка) + серверный слой Nuxt | `frontend/nuxt.config.ts`, `frontend/app/pages/` |
| `admin/` | админ-панель на Vue 3 (Vite, Tailwind 4, редактор TipTap) | `admin/src/router.ts`, `admin/src/pages/` |
| `docs/` | это руководство | `docs/README.md`, `docs/index.html` |
| `scripts/` | все тесты одной командой: `test.sh`, `test.ps1` | — |
| `docker-compose.yml` | локальная среда: db, backend, nightly, frontend, admin | — |
| `.github/workflows/ci.yml` | CI: backend (SQLite+PostgreSQL), frontend, admin, аудит, документация | — |
| `.env.docker.example`, `backend/.env.example`, `frontend/.env.example` | образцы настроек | — |
| `backend/seed_data/` | начальный контент и образец снимка HEMIS | команда `seed_demo` |

## Архитектура

```
Браузер ──► Nuxt-сервер (frontend :3000) ──► Backend /api/…  ──► PostgreSQL
              │   токен (API_TOKEN) только здесь                   ▲
              │   кэш «последнего удачного ответа», кэш /media     │
              ▼                                                    │
        HTML в браузер                                  Админ-панель (:5173) ──► Backend /api/cms/…
                                                         (cookie или JWT)
Ночью:  контейнер nightly ──► резервная копия → синхронизация HEMIS → очистка
                                       └──► HEMIS REST API (только в тихое окно; запросы пользователей в HEMIS не идут)
```

Основные правила:

- **Браузер не обращается к backend напрямую** (для сайта): `браузер → Nuxt-сервер → backend`. `API_TOKEN` хранится только на Nuxt-сервере.
- **Админ-панель** обращается к backend через `/api/cms/*`; dev-сервер Vite проксирует `/api` на backend (чтобы cookie работали с одного адреса). На сервере это делает nginx.
- **HEMIS** — только чтение, копия снимается только ночью. Сайт и админка читают копию из базы ([08-hemis-kesh](08-hemis-kesh.md)).
- Изменился **контент** в админке → база → версия кэша открытого API растёт (`bump_content_version`) → сайт получает новые данные.

## Поток данных: «админ добавил новость → она появилась на сайте»

1. Админ-панель (`admin/src/pages/PostEditPage.vue`) отправляет `POST /api/cms/posts` (JWT/cookie + проверка `Origin`).
2. `backend/apps/panel/views.py` → права по роли/объекту (`collections.py: can()`), очистка HTML (`core/html.py`), перевод картинки в WebP (`core/uploads.py`), запись версии и журнала активности (`core/activity.py`).
3. `purge_site_cache()` → растёт версия кэша открытого API (если задан `SITE_PURGE_URL`, уведомляется и сервер сайта; необязательно).
4. Сайт запрашивает `GET /api/posts` (`frontend/server/api/posts/…`) → `backend/apps/api/views.py` → `builders.py` собирает ответ в форме контракта.

## Слои кэша (полезно при поиске проблем)

| Слой | Где | Срок | Как очищается |
|---|---|---|---|
| Кэш открытого API backend | `apps/api/common.py` (`CachedGetMixin`), Redis или файловый кэш | `PUBLIC_CACHE_SECONDS` (60 с) | сам, когда админ что-то меняет (`bump_content_version`) |
| Копия HEMIS (в памяти) | `apps/hemis/cache.py` | `HEMIS_CACHE_SECONDS` (300 с) | сама после синхронизации |
| Nuxt «последний удачный ответ» | `frontend/server/utils/last-good.ts` | при падении backend — старый ответ до 3 часов | `NUXT_STALE_IF_ERROR_SECONDS` |
| Медиа-кэш Nuxt | `frontend/server/utils/media-cache.ts` | временный | при перезапуске сервера |
| Браузер | `Cache-Control` API | ≤ 30 с (защищено токеном — `private`) | — |
| Счётчик лимита запросов | `core/throttles.py` | окно `THROTTLE_*` | `cache.clear()` |

## Приложения backend (`backend/apps/`)

| Приложение | Назначение | Основные модели |
|---|---|---|
| `core` | общее: медиа, настройки, активность, безопасность файлов, middleware, ночные задачи, резервные копии, лимиты запросов | `Media`, `SiteSettings`, `Activity`, `Hit` |
| `accounts` | пользователи админки и сессии кабинета сотрудника | `User`, `StaffSession` |
| `content` | посты (новость/объявление/событие), слайды, руководство, документы, видео, быстрые сервисы, символы | `Post`, `Slide`, `Document`, `Video`, `QuickLink`, … |
| `structure` | факультеты, кафедры, профили сотрудников, программы, приём, обращения | `Faculty`, `Department`, `StaffProfile`, `Appeal` |
| `pages` | статические страницы и ЦУР (цели устойчивого развития) | `Page`, `SdgGoal` |
| `hemis` | клиент HEMIS, снимок, вход через OAuth, расписание | `HemisSnapshot` |
| `api` | **открытое** API сайта, кабинет (`/me`), Swagger | — |
| `panel` | API **админ-панели** (`/api/cms/*`), JWT, 2FA, история входов, версии | `LoginEvent`, `Version`, `RevokedToken` |

Что делает каждый файл — автоматическая таблица: [reference → карта файлов](../reference.md).

## Frontend (`frontend/`)

| Место | Что |
|---|---|
| `app/pages/` | страницы (имя файла = маршрут); префикс языка: `/ru`, `/en`, `/zh` |
| `app/components/` | `home/*` блоки главной, `staff/*`, `cabinet/*`, `The*.vue` (шапка, подвал) |
| `app/composables/` | `useSiteData`, `useTrack` (статистика), `useA11y` (для слабовидящих) … |
| `i18n/locales/*.json` | тексты интерфейса: `uz`, `ru`, `en`, `zh` |
| `server/api/` | серверный слой Nuxt: браузер обращается сюда, а он — к backend |
| `server/utils/backend.ts` | запрос к backend + последний удачный ответ + замена ссылок на медиа |
| `server/utils/mock-*.ts` | если `NUXT_API_BASE` пуст — демо-данные |
| `shared/types/api.ts` | типы API (совпадают с `frontend/docs/openapi.yaml`) |
| `shared/utils/seo.ts` | sitemap/robots/построение ссылок (чистые функции; проверяет `frontend/scripts/test-seo.mts`) |
| `server/routes/sitemap.xml.ts`, `robots.txt.ts` | `/sitemap.xml` (4 языка) и `/robots.txt` — динамические |
| `scripts/test-*.mts` | тесты frontend (`npm test`) |

## Админка (`admin/`)

| Место | Что |
|---|---|
| `src/router.ts` | маршруты и доступ по ролям (`roles`, `superOnly`) |
| `src/pages/*Page.vue` | разделы: Посты, Медиа, Пользователи, Статистика, ЦУР … |
| `src/lib/api.ts` | запросы к backend (`/api/cms/*`) |
| `src/lib/auth.ts` | состояние входа, `me()`, проверка роли |
| `src/components/` | `RichEditor` (TipTap), `MediaPicker`, `ImageField`, `LangTabs` (4 языка) … |
| `vite.config.ts` | прокси `/api` (`BACKEND_URL`), порт (`ADMIN_PORT`) |

## Следующий шаг

Роли и вход: [03-ruxsatlar](03-ruxsatlar.md). Расширение кода: [12-qanday-qilaman](12-qanday-qilaman.md).
