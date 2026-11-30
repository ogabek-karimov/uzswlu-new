# 8. HEMIS, ночные задачи, кэш и защита от нагрузки

## Главная идея

**Запрос пользователя никогда не идёт в HEMIS.** Копия HEMIS снимается **ночью**, в тихое окно, и записывается в базу (`HemisSnapshot`); сайт и админ-панель читают только эту копию. Единственное исключение — вход через HEMIS (OAuth), и он тоже ограничен.

## Ночные задачи (сервис `nightly`)

Контейнер `nightly` в `docker compose` постоянно запускает `python manage.py run_nightly` (cron/Celery не нужны). Каждый день в `HEMIS_SYNC_AT` (+ случайная задержка), внутри тихого окна, выполняет **по порядку** (если одна упала, остальные продолжаются):

| Задача | Что делает |
|---|---|
| `backup` | резервная копия → проверка → удаление старых ([07-zaxira](07-zaxira.md)) |
| `hemis` | синхронизация HEMIS (пропускается, если `HEMIS_API_URL` пуст) |
| `sessions` | очистка просроченных сессий сотрудников и отозванных JWT |
| `login_events` | история входов старше `LOGIN_EVENT_RETENTION_DAYS` (365) |
| `hits` | статистика сайта старше `HIT_RETENTION_DAYS` (730) |

| Цель | Команда |
|---|---|
| Всё один раз прямо сейчас | `python manage.py run_nightly --once` |
| Одна задача | `python manage.py run_nightly --once --only backup` (`hemis`, `sessions`, …) |
| Принудительно вне окна | `… --force` |
| Только HEMIS | `python manage.py sync_hemis` (днём отказывает; с `--force` можно) |
| Посмотреть результат | `docker compose logs nightly` |

Правила: после перезапуска синхронизация **не начинается сразу**; работа не начинается вне тихого окна; если HEMIS упал, до конца окна повторяется раз в 20 минут, не более 3 раз; две синхронизации одновременно не идут (блокировка в базе); при ошибке сохраняется прежняя копия.

## Подключение HEMIS

`backend/.env`:

```
HEMIS_API_URL=https://hemis.<universitet>.uz/rest/v1
HEMIS_API_TOKEN=...
HEMIS_FACULTY_TYPES=11     # department-list → structureType.code (проверьте в своём университете)
HEMIS_CHAIR_TYPES=12
```

Пока не подключено, используется `backend/seed_data/hemis-snapshot.json` (примерные данные) — в админ-панели видно «HEMIS hali ulanmagan — namuna ma’lumot».

Правила нагрузки (всё в `.env`, значения по умолчанию — [reference → Sozlamalar](../reference.md)):

| Переменная | Смысл |
|---|---|
| `HEMIS_SYNC_AT` / `HEMIS_SYNC_JITTER_MINUTES` | каждый день начиная с этого времени, + случайная задержка (каждый день другая минута) |
| `HEMIS_SYNC_WINDOW` | обращения к HEMIS только в этом окне (по `TIME_ZONE`) |
| `HEMIS_REQUEST_DELAY` | пауза между двумя запросами |
| `HEMIS_MAX_REQUESTS` | бюджет запросов на одну синхронизацию |
| `HEMIS_MAX_CONSECUTIVE_FAILURES` | после стольких ошибок подряд — остановка (при `429/503` ждём `Retry-After`) |
| `HEMIS_OAUTH_GLOBAL_PER_MIN` | вход через HEMIS: общий лимит для всех IP |
| `HEMIS_CACHE_SECONDS` | как часто перечитывать копию из базы в память |

Код: `apps/hemis/` (`api.py` — клиент, `guard.py` — circuit breaker, `schedule.py` — окно, `sync.py`, `cache.py`). Тесты: `tests/hemis/test_load_control.py`.

**Деканат факультета** тоже берётся из HEMIS: `sync.py: deanery_of` — сотрудники, работающие в самом подразделении факультета (кроме декана), сначала заместители. На сайте: блок «Деканат» на странице факультета и страница `/faculty/<slug>/dekanat`; вручную ничего не вводится. E-mail и внутренний телефон на карточке — из кабинета сотрудника, часы работы — админка → Факультеты → «Dekanat ish vaqti» (HEMIS их не отдаёт). Тесты: `tests/hemis/test_sync_deanery.py`.

### Вход через HEMIS (OAuth2)

`.env`: `HEMIS_OAUTH_URL`, `HEMIS_OAUTH_CLIENT_ID`, `HEMIS_OAUTH_CLIENT_SECRET`. Адрес возврата в OAuth client: `<PUBLIC_SERVER_URL>/api/auth/hemis/callback`.

- Админ-панель: `/api/auth/hemis/login?next=admin` — входит только сотрудник, которому superadmin привязал HEMIS ID.
- Кабинет сотрудника: `/api/auth/hemis/login?next=cabinet`.
- Состояние: `GET /api/auth/hemis/status`. Проверка кабинета: `python manage.py issue_staff_session <hemis_id>`.

## Где посмотреть состояние HEMIS

- Админ-панель → **Панель управления** → карточка HEMIS: последняя успешная синхронизация, устарела ли (`stale`), последняя ошибка.
- API backend: `GET /api/cms/panel/hemis` (superadmin/редактор).
- Лог: `docker compose logs nightly`.

## Кэш

Карта слоёв: [02-tuzilma → Слои кэша](02-tuzilma.md).

| Вопрос | Ответ |
|---|---|
| Админ изменил, а на сайте не видно | кэш открытого API обновляется сам (`bump_content_version`); на стороне Nuxt старый ответ `NUXT_STALE_IF_ERROR_SECONDS` показывается только **при падении backend**. Обновите браузер `Ctrl+F5` |
| Очистить кэш вручную | `docker compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.clear()"` |
| Выключить кэш (для проверки) | `.env` → `PUBLIC_CACHE_SECONDS=0` |
| Несколько процессов/серверов | задайте `REDIS_URL` (иначе файловый кэш: `CACHE_DIR`) — блокировки и счётчики лимитов станут общими |

## Ограничения запросов (rate limit)

`apps/core/throttles.py`; значения в `.env` (`THROTTLE_*`, формат: `число/период` — `sec`, `min`, `hour`, `day`). По умолчанию:

| Адрес | Лимит | Учёт |
|---|---|---|
| Вход в админку / обновление токена | 10/мин | IP |
| Открытое API (без `API_TOKEN`) | 300/мин | IP (сервер сайта с верным `API_TOKEN` не ограничивается) |
| Поиск | 40/мин | IP |
| Отправка обращения | 20/час (+ один email — 3 в день) | IP |
| API админки | чтение 1200/мин, запись 180/мин | пользователь |
| Кабинет / загрузка файлов | 180/мин / 30 в час | сотрудник |
| Вход через HEMIS | 20/мин | IP |
| Swagger/схема | 60/мин | IP/пользователь |

**Правильно задайте `NUM_PROXIES`** (за nginx `1`): иначе все пользователи видны как один IP, и после первых 300 запросов `429` начнётся у всех. Сервер сайта (Nuxt) должен передавать IP посетителя в `X-Forwarded-For`.

Получили `429`: подождите или (для проверки) увеличьте `THROTTLE_*`; при очистке кэша счётчики тоже обнуляются.

## Gunicorn (production)

`WEB_CONCURRENCY` (процессы, 3), `WEB_THREADS` (потоки, 2), `WEB_TIMEOUT` (30 с). Каждые 1000 запросов процесс перезапускается (против утечек памяти). При росте нагрузки увеличьте `WEB_CONCURRENCY` и задайте `REDIS_URL`.
