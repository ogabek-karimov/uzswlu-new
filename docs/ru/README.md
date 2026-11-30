# Проект УзГУМЯ — руководство

Это **единая точка входа** по проекту: «где что найти», «чем запускать / проверять / управлять». Для поиска откройте [index.html](../index.html) в браузере (`/` или `Ctrl+K` — поиск; варианты написания `o‘`/`o'`/`ö`, `ch`/`ç` считаются одинаковыми, опечатки исправляются, ↑ ↓ и Enter — переход к результату, ссылкой можно поделиться через `?q=слово`; язык — кнопки UZ / RU / EN).

> Проект состоит из трёх частей: **сайт** (`frontend/`, Nuxt), **админ-панель** (`admin/`, Vue) и **backend** (`backend/`, Django + DRF + PostgreSQL). Всё запускается одной командой через Docker Compose.

| Что | Адрес (локально) | Папка |
|---|---|---|
| Сайт (4 языка: uz, ru, en, zh) | http://localhost:3000 | `frontend/` |
| Админ-панель | http://localhost:5173 (вход: `/kirish`) | `admin/` |
| Backend API | http://localhost:8000/api/ | `backend/` |
| Swagger (документация API) | http://localhost:8000/api/docs/ (production: https://api.uzswlu.uz/api/docs/) | `backend/apps/api/swagger.py` |
| PostgreSQL | `localhost:5433` | Docker volume `pgdata` |

## Быстрый поиск: «я хочу …»

### Запуск и повседневная работа

| Цель | Команда / место | Подробнее |
|---|---|---|
| Запустить всё | `docker compose up -d` | [01-boshlash](01-boshlash.md) |
| Посмотреть, что работает | `docker compose ps` | [01-boshlash](01-boshlash.md) |
| Искать ошибку (логи) | `docker compose logs -f backend` | [11-muammolar](11-muammolar.md) |
| Остановить (данные сохраняются) | `docker compose down` | [01-boshlash](01-boshlash.md) |
| Порт занят, сайт не открывается | корневой `.env` → `BACKEND_PORT=3001` | [11-muammolar](11-muammolar.md) |
| Забыл пароль суперадмина | `docker compose exec backend python manage.py changepassword superadmin` | [11-muammolar](11-muammolar.md) |

### Вход, роли, права

| Цель | Где | Подробнее |
|---|---|---|
| Кто что может (таблица ролей) | `docs/reference.md` → «Rol × kolleksiya» | [03-ruxsatlar](03-ruxsatlar.md) |
| Добавить сотрудника/редактора | Админ-панель → Пользователи | [03-ruxsatlar](03-ruxsatlar.md) |
| Разблокировать пользователя | Пользователи → «Разблокировать» | [11-muammolar](11-muammolar.md) |
| Включить/сделать обязательной 2FA | Профиль; `REQUIRE_2FA_ROLES` | [03-ruxsatlar](03-ruxsatlar.md) |
| Привязать админа факультета к одному факультету | Пользователь → «область доступа» (`scope`) | [03-ruxsatlar](03-ruxsatlar.md) |
| Типы токенов (JWT, API_TOKEN, сессия сотрудника) | `apps/panel/jwt.py`, `apps/api/common.py` | [03-ruxsatlar](03-ruxsatlar.md) |

### API и Swagger

| Цель | Где | Подробнее |
|---|---|---|
| Проверить API в браузере | http://localhost:8000/api/docs/ | [05-swagger](05-swagger.md) |
| Видеть только операции своей роли | Swagger → выбор роли (`?role=editor`) | [05-swagger](05-swagger.md) |
| Войти в админ-API из Swagger | `/api/cms/users/login` → токен → **Authorize** | [05-swagger](05-swagger.md) |
| Контракт API сайта (frontend ↔ backend) | `frontend/docs/openapi.yaml` | [05-swagger](05-swagger.md) |
| Список всех адресов | `docs/reference.md` → «Manzillar» | [reference](../reference.md) |

### Тесты и качество

| Цель | Команда | Подробнее |
|---|---|---|
| Все тесты (backend + frontend + admin) | `scripts/test.sh` (Windows: `scripts\test.ps1`) | [06-testlar](06-testlar.md) |
| Только backend, быстро | `cd backend && python manage.py test --parallel --exclude-tag=slow` | [06-testlar](06-testlar.md) |
| Тесты безопасности | `python manage.py test tests.security` | [04-xavfsizlik](04-xavfsizlik.md) |
| Проверка на PostgreSQL | `TEST_DATABASE_URL=postgres://… python manage.py test` | [06-testlar](06-testlar.md) |
| Верны ли настройки production | `python manage.py check` | [04-xavfsizlik](04-xavfsizlik.md) |
| Уязвимые библиотеки | `pip-audit -r requirements.txt`, `npm audit` | [04-xavfsizlik](04-xavfsizlik.md) |

### Резервные копии (backup)

| Цель | Команда | Подробнее |
|---|---|---|
| Сделать копию сейчас | `docker compose exec backend python manage.py backup` | [07-zaxira](07-zaxira.md) |
| Список копий и что будет удалено | `backup --list` / `backup --plan` | [07-zaxira](07-zaxira.md) |
| Закрепить копию перед большим изменением | `backup --pin ФАЙЛ` | [07-zaxira](07-zaxira.md) |
| Найти и восстановить состояние на дату | `backup --find 2026-08-15` → `restore 2026-08-15 --yes` | [07-zaxira](07-zaxira.md) |
| Свежая ли копия (мониторинг) | `backup --status` | [07-zaxira](07-zaxira.md) |

### HEMIS, кэш, нагрузка

| Цель | Где | Подробнее |
|---|---|---|
| Подключить HEMIS | `backend/.env` → `HEMIS_API_URL`, `HEMIS_API_TOKEN` | [08-hemis-kesh](08-hemis-kesh.md) |
| Когда HEMIS обновлялся последний раз | Админ-панель → Панель управления (карточка HEMIS) | [08-hemis-kesh](08-hemis-kesh.md) |
| Обновить HEMIS вручную | `python manage.py sync_hemis --force` | [08-hemis-kesh](08-hemis-kesh.md) |
| Изменить лимиты запросов | `.env` → `THROTTLE_*` | [08-hemis-kesh](08-hemis-kesh.md) |
| Очистить кэш | `python manage.py shell -c "from django.core.cache import cache; cache.clear()"` | [08-hemis-kesh](08-hemis-kesh.md) |

### Написание кода

| Цель | Где | Подробнее |
|---|---|---|
| Какой файл что делает | `docs/reference.md` → «Backend fayllar xaritasi» | [02-tuzilma](02-tuzilma.md) |
| Добавить коллекцию, поле, endpoint, язык, роль | — | [12-qanday-qilaman](12-qanday-qilaman.md) |
| Добавить страницу сайта или админки | `frontend/app/pages/`, `admin/src/pages/` | [09-front-admin](09-front-admin.md) |
| Что делает настройка (`.env`) | `docs/reference.md` → «Sozlamalar» | [reference](../reference.md) |

### Выкладка на сервер

| Цель | Где | Подробнее |
|---|---|---|
| Чек-лист перед выкладкой | — | [10-server](10-server.md) |
| Настройка nginx (media, заголовки) | — | [10-server](10-server.md) |
| Порядок обновления и отката | — | [10-server](10-server.md) |

## Карта документов

1. [01-boshlash](01-boshlash.md) — установка, первый вход, повседневные команды
2. [02-tuzilma](02-tuzilma.md) — папки, архитектура, поток данных, слои кэша
3. [03-ruxsatlar](03-ruxsatlar.md) — роли, виды входа, 2FA, как проверить права
4. [04-xavfsizlik](04-xavfsizlik.md) — угроза → защита → код → тест, проверки, реагирование на инциденты
5. [05-swagger](05-swagger.md) — Swagger, представление по ролям, контракт
6. [06-testlar](06-testlar.md) — запуск тестов, карта, CI
7. [07-zaxira](07-zaxira.md) — резервные копии, восстановление, сценарии
8. [08-hemis-kesh](08-hemis-kesh.md) — HEMIS, ночные задачи, кэш, защита от нагрузки
9. [09-front-admin](09-front-admin.md) — код сайта и админ-панели
10. [10-server](10-server.md) — выкладка на сервер
11. [11-muammolar](11-muammolar.md) — ошибка → причина → решение
12. [12-qanday-qilaman](12-qanday-qilaman.md) — рецепты расширения кода
13. [13-yangiliklar](../13-yangiliklar.md) — **что изменилось** (по датам, пишется после каждого изменения; только на узбекском)
14. [reference](../reference.md) — **автоматически из кода**: таблица ролей, адреса, команды, настройки, тесты, карта файлов (только на узбекском)

Старые подробные документы: [`backend/README.md`](../../backend/README.md) (HEMIS, безопасность, файлы), [`backend/tests/README.md`](../../backend/tests/README.md), [`frontend/README.md`](../../frontend/README.md).

## Как обновляется этот документ

- **После каждого изменения** добавляется запись в [13-yangiliklar](../13-yangiliklar.md) (правило: корневой `CLAUDE.md`).
- `docs/*.md` — пишутся вручную (основной язык — узбекский); переводы — `docs/ru/` и `docs/en/` с теми же именами файлов. Новое руководство: `NN-nom.md` (номер задаёт порядок) во всех трёх папках и в карте выше.
- `docs/reference.md` и `docs/index.html` — **автоматически**: `cd backend && python manage.py build_docs`.
- Актуальность документации гарантируется тестами (`backend/tests/core/test_docs.py`): проверяются ссылки, команды `manage.py`, существование путей `backend/…`, соответствие `reference.md` коду и наличие перевода каждого руководства. Если изменили код и забыли запустить `build_docs` — CI упадёт.
