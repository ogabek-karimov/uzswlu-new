# 1. Начало: установка и повседневные команды

## Что нужно

| Программа | Зачем |
|---|---|
| Docker Desktop (Compose) | backend, база, nightly, сайт и админка — всё в контейнерах |
| Node.js 22 | только при работе без контейнеров или для тестов/`typecheck` |
| Python 3.13 | только если запускаете backend без контейнера (локально) или для тестов |
| Git | — |

## Первый запуск

```bash
cp .env.docker.example .env.docker        # пользователь/пароль PostgreSQL
cp backend/.env.example backend/.env      # настройки backend
cp frontend/.env.example frontend/.env    # настройки сайта
```

В файлах `.env` **измените**:

1. `.env.docker` → `POSTGRES_PASSWORD`; пароль в `backend/.env` → `DATABASE_URL` должен **точно совпадать** с ним.
2. `backend/.env` → `SECRET_KEY` (длинный случайный), `SUPERADMIN_PASSWORD` (пароль первого суперадмина).
3. `API_TOKEN` (backend) = `NUXT_API_TOKEN` (frontend) — одинаковые в обоих. Если локально оставить пустым — не проверяется.

Случайный ключ: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

```bash
docker compose up -d
```

Первый запуск занимает **1–2 минуты**: контейнер `backend` применяет миграции, собирает статику, в **пустой базе** создаёт демо-контент и суперадмина (`seed_demo --first-run`), выводит предупреждения `manage.py check`. При следующих запусках удалённый админом контент не возвращается.

| Сервис | Назначение |
|---|---|
| `db` | PostgreSQL 17 (данные в volume `pgdata`) |
| `backend` | Django API (в Docker при `DEBUG=true` — `runserver`, иначе gunicorn). Проверка здоровья: `/healthz` |
| `nightly` | ночные задачи: резервная копия, синхронизация HEMIS, очистка ([08-hemis-kesh](08-hemis-kesh.md)) |
| `frontend` | сайт на Nuxt (:3000) |
| `admin` | админ-панель на Vue (:5173) |

## Вход

- Админ-панель: http://localhost:5173 → логин `superadmin` (или `SUPERADMIN_USERNAME`), пароль — `SUPERADMIN_PASSWORD`.
- Сайт: http://localhost:3000 · Swagger: http://localhost:8000/api/docs/ (production: https://api.uzswlu.uz/api/docs/)

> Суперадмин создаётся, только когда пользователей **нет**. В production (`DEBUG=false`) с паролем короче 12 символов или простым паролем он не создаётся.

## Повседневные команды

| Что сделать | Команда |
|---|---|
| Посмотреть состояние | `docker compose ps` |
| Логи (в реальном времени) | `docker compose logs -f backend` (или `nightly`, `frontend`, `admin`, `db`) |
| Перезапустить | `docker compose restart backend` |
| Изменился код (Python) | папка `backend/` подключена к контейнеру — dev-сервер перезагрузится сам |
| Изменились библиотеки (`requirements.txt`) | `docker compose up -d --build backend nightly` |
| Команда Django | `docker compose exec backend python manage.py <команда>` |
| Оболочка базы | `docker compose exec backend python manage.py shell` |
| SQL-оболочка | `docker compose exec db psql -U uzswlu uzswlu` |
| Остановить (данные сохраняются) | `docker compose down` |
| ⚠️ **Полностью удалить** базу | `docker compose down -v` — volume `pgdata` пропадёт! Сначала сделайте `backup` |

Все команды `manage.py`: [reference → команды](../reference.md).

## Без контейнеров (локально, без Postgres)

```bash
cd backend && pip install -r requirements.txt
export DEBUG=true DATABASE_URL=sqlite:///db.sqlite3 SUPERADMIN_PASSWORD=...
python manage.py migrate && python manage.py seed_demo && python manage.py runserver 8000
```

С SQLite не работают статистика (`/panel/stats`) и перенос из Payload — они только для PostgreSQL. Админка: `cd admin && npm install && npm run dev`, сайт: `cd frontend && npx npm@11 install && npm run dev`.

## Что важно знать на Windows

- Файлы `.sh` должны сохраняться с **LF** (это обеспечивает `.gitattributes`). Иначе в Docker: `docker-entrypoint.sh: no such file or directory`.
- Если порт занят (`ports are not available`): причину покажет `netstat -ano | findstr ":8000"` (часто правило `netsh interface portproxy`). Запишите в корневой `.env` `BACKEND_PORT=3001` и в `backend/.env` укажите `PUBLIC_SERVER_URL=http://localhost:3001`.
- Изменения в папке Windows передаются в контейнер через `CHOKIDAR_USEPOLLING` (настроено).
- Тесты: в PowerShell `.\scripts\test.ps1`.

## Следующий шаг

[02-tuzilma](02-tuzilma.md) — познакомьтесь с папками и архитектурой, затем переходите к нужному разделу (таблица на [главной](README.md)).
