# 11. Проблемы: ошибка → причина → решение

Сначала посмотрите **лог**: `docker compose logs --tail=100 backend` (или `nightly`, `frontend`, `admin`, `db`). Состояние: `docker compose ps`.

## Админ изменил, а на сайте старые данные

Обычно причиной был кэш nginx: ответы `/api/…` (данные сайта, блоки главной) хранились в nginx. Теперь `/api/` работает без кэша nginx (`deploy/nginx/uzswlu.conf.template`); для новой настройки один раз `docker compose -f docker-compose.prod.yml up -d --build nginx`. Если всё ещё старое: `docker compose -f docker-compose.prod.yml exec nginx sh -c "rm -rf /var/cache/nginx/site/* && nginx -s reload"`, затем в браузере `Ctrl+Shift+R`. Как разделить слои: `curl.exe -s -D - -o NUL "http://localhost:8080/api/site?lang=uz"` — если `X-Cache: HIT`, это кэш nginx.

## `502 Bad Gateway` (после пересборки backend или frontend)

Старая настройка nginx запоминала IP backend/frontend **один раз** при запуске: если `docker compose up -d --build backend` пересоздавал контейнер и IP менялся, nginx шёл на старый адрес и отдавал `502`. В текущей настройке (`deploy/nginx/uzswlu.conf.template`) имена заново определяются через Docker DNS каждые 5 секунд, поэтому это проходит само. Если ещё работает старый контейнер nginx (новая настройка не подхвачена): `docker compose -f docker-compose.prod.yml up -d --build nginx` или `restart nginx`. Проверка: `curl -i http://api.localhost:8080/healthz` → `200`.

## Запуск

| Признак | Причина | Решение |
|---|---|---|
| `ports are not available: ... 8000` | порт занят (часто `netsh portproxy` или другая программа) | `netstat -ano \| findstr ":8000"`; в корневой `.env` — `BACKEND_PORT=3001`, в `backend/.env` — `PUBLIC_SERVER_URL=http://localhost:3001` |
| `docker-entrypoint.sh: no such file or directory` | Windows CRLF | файлы `.sh` должны быть LF (есть `.gitattributes`); `git add --renormalize .` и пересборка |
| `backend` всегда `unhealthy` | ошибка миграции/БД | `docker compose logs backend`; выровняйте пароль базы в `.env.docker` и `backend/.env` (`DATABASE_URL`) |
| `password authentication failed` | `pgdata` создан со старым паролем | верните пароль или (если данные не нужны) `docker compose down -v` ⚠️ — **сначала копия!** |
| Сайт открывается, но данные примерные | `NUXT_API_BASE` пуст → mock | в `frontend/.env` `NUXT_API_BASE=http://backend:8000` |
| Мой изменённый код не виден | контейнер старый; или изменились библиотеки | `docker compose up -d --build <сервис>` |

## SEO сайта

| Признак | Причина | Решение |
|---|---|---|
| `localhost` в canonical/sitemap | не задан `NUXT_PUBLIC_SITE_URL`, и nginx не передаёт `Host` | в `frontend/.env` — `NUXT_PUBLIC_SITE_URL=https://домен`, в nginx — `proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto $scheme;`; перезапустите контейнер сайта |
| `sitemap.xml` пуст или мал | backend был выключен (при ошибке этот источник пропускается), кэш 1 час | проверьте backend; обновится через 1 час; лог: `[sitemap]` |
| Превью в Telegram старое/нет | Telegram хранит свой кэш | отправьте ссылку `@WebpageBot` |

## Язык сайта

| Признак | Причина | Решение |
|---|---|---|
| После смены языка страница остаётся на старом, меняется только после обновления | старая версия или кэш браузера (bfcache) | кнопка языка загружает страницу целиком (`LangSwitcher.vue`); `plugins/locale-guard.client.ts` один раз перезагружает, если префикс адреса и язык не совпадают. Если на сервере старая сборка — задеплойте новую |
| Смена языка медленная | страницы нет в кэше, SSR | при открытии меню/наведении на кнопку другие языки предзагружаются (Speculation Rules, `LangSwitcher.vue: warm`) |
| Внешний сайт (lex.uz, hemis, student) открывается на другом языке | внешний сайт сам выбирает язык | `app/utils/externalLang.ts` (`PREFIX_SITES`) — ссылка подстраивается под текущий язык; если новый сайт принимает язык в адресе, добавьте его в список. Сайты, которые берут язык только из языка браузера (например, philmatt.uzswlu.uz), с нашей стороны не исправить — их админы должны сделать язык по умолчанию `uz` |

## Админ-панель

| Признак | Причина | Решение |
|---|---|---|
| Окно «Срок сессии истёк» | JWT истекает через 8 часов | **Написанное сохранено.** «Войти снова» → войдите в новом окне → вернитесь в это окно и нажмите «Сохранить» |
| «Сервер временно не отвечает (502/504)» | backend/nginx не работает | `docker compose ps`, `logs backend` |
| «Сервер не ответил (время вышло)» | запрос дольше 30 с (загрузка 2 мин) | интернет/нагрузка backend; уменьшите размер картинки |

## Вход и права

| Признак | Причина | Решение |
|---|---|---|
| Не могу войти в админ-панель, «заблокирован» | 5 неверных попыток → блок на 15 минут | подождите 15 минут или superadmin: Пользователи → «Разблокировать» |
| Забыл пароль superadmin | — | `docker compose exec backend python manage.py changepassword superadmin` |
| Потеряно устройство 2FA | нет ни телефона, ни резервных кодов | superadmin: Пользователи → кнопка «2FA» в строке пользователя (отключает, он настраивает заново). Если это сам superadmin — на сервере: `manage.py shell -c "from apps.accounts.models import User; u=User.objects.get(username='NOM'); u.totp_enabled=False; u.totp_secret=''; u.recovery_hashes=[]; u.save()"` |
| `401` в открытом API | `API_TOKEN` не совпадает | backend `API_TOKEN` = frontend `NUXT_API_TOKEN` |
| `401` в API админки | JWT истёк (8 часов) или выход выполнен | войдите снова |
| `403` + «Origin» | запрос с адреса, которого нет в `TRUSTED_ORIGINS` | добавьте домен в `TRUSTED_ORIGINS` (`https://…` точно, без `/` в конце) |
| `403` на данные другого факультета | пользователь ограничен `scope` | [03-ruxsatlar](03-ruxsatlar.md): измените scope |
| Редактор не видит раздел «Пользователи» | это только роль `superadmin` | нормально; таблица ролей — [reference](../reference.md) |

## Запросы и нагрузка

| Признак | Причина | Решение |
|---|---|---|
| `429 Too Many Requests` сразу у всех | `NUM_PROXIES=0`, за nginx все — один IP | `NUM_PROXIES=1` |
| `429` у одного пользователя | действительно много запросов | увеличьте `THROTTLE_*` ([08-hemis-kesh](08-hemis-kesh.md)) или очистите кэш |
| `413` | больше лимита тела/файла | `DATA_UPLOAD_MAX_MEMORY_SIZE`, `BODY_LIMITS`/`UPLOAD_LIMITS`, nginx `client_max_body_size` |
| `415` | неразрешённый `Content-Type` | отправляйте JSON/multipart |
| Ответы медленные | кэш выключен или один процесс | `PUBLIC_CACHE_SECONDS`, `REDIS_URL`, `WEB_CONCURRENCY` |

Очистка кэша: `docker compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.clear()"`.

## HEMIS

| Признак | Причина | Решение |
|---|---|---|
| Данные устарели | ночью синхронизация не прошла | Панель управления (карточка HEMIS); `docker compose logs nightly`; `sync_hemis --force` |
| `sync_hemis` даёт ошибку | неверный URL/токен или HEMIS не работает | `HEMIS_API_URL`, `HEMIS_API_TOKEN`; сайт продолжает работать со старой копией |
| Список факультетов/кафедр пуст | не подходят `HEMIS_FACULTY_TYPES`/`HEMIS_CHAIR_TYPES` | проверьте коды типов подразделений HEMIS |
| Деканат факультета пуст | данные HEMIS ещё не синхронизированы | после ближайшей синхронизации заполнится сам (`sync_hemis --force`) |
| `nightly` не работает | контейнер упал | `docker compose up -d nightly`; запустите `run_nightly` вручную |

## Резервные копии

| Признак | Причина | Решение |
|---|---|---|
| `backup --status` ≠ 0 | последняя копия старше `BACKUP_MAX_AGE_HOURS` (36 ч) | `docker compose logs nightly`; вручную `backup`; не заполнен ли диск (`df -h`) |
| `pg_dump: not found` | в контейнере нет `postgresql-client` | `docker compose build backend` (есть в Dockerfile) |
| `restore` отказал | нет `--yes` или архив повреждён | `--yes`; проверьте целостность файла в `backup --list` |
| Диск заполнен | вырос `backups/` | `backup --plan` (что удалится), уменьшите `BACKUP_KEEP_*`, `backup --prune` |

Подробно: [07-zaxira](07-zaxira.md).

## Тесты

| Признак | Решение |
|---|---|
| Упал `test_docs`: «reference.md устарел» | `cd backend && python manage.py build_docs` и закоммитьте результат |
| `test_docs`: «ссылка/путь не найден» | исправьте имя файла/якоря в документе |
| `test_docs`: «нет перевода» | у каждого руководства `docs/NN-*.md` должна быть копия в `docs/ru/` и `docs/en/` |
| Тесты PostgreSQL не подключаются | проверьте `TEST_DATABASE_URL=postgres://…` ([06-testlar](06-testlar.md)) |
| Тест `/panel/stats` пропущен на SQLite | нормально: он только для PostgreSQL |

## Если ничего не помогает

1. `docker compose logs --since 30m backend > log.txt` — точный текст ошибки.
2. `docker compose exec backend python manage.py check` — предупреждения настроек.
3. `python manage.py showmigrations | grep "\[ \]"` — есть ли непримененные миграции.
4. Вернуться к последнему рабочему состоянию: `restore` через [07-zaxira](07-zaxira.md).
