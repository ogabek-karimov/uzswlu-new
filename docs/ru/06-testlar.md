# 6. Тесты

## Самый быстрый путь

| Цель | Команда |
|---|---|
| **Все** тесты (backend + frontend + проверка типов admin) | `scripts/test.sh` · Windows: `.\scripts\test.ps1` |
| Быстрый набор (без медленных) | `scripts/test.sh --fast` · `.\scripts\test.ps1 -Fast` |
| Только backend | `cd backend && python manage.py test --parallel` (≈ 30 с) |
| Backend, быстро | `python manage.py test --parallel --exclude-tag=slow` (≈ 7 с) |
| Один пакет / файл / тест | `python manage.py test tests.security` · `tests.security.test_files` · `tests.security.test_files.PdfTests.test_active_content_rejected` |
| Frontend (всё) | `cd frontend && npm test` = `test:last-good` (старый ответ при падении backend, медиа-кэш) + `test:seo` (sitemap, robots, ссылки) + `test:pages` (на каждой странице `useSeo`, `<img alt>`, ключи 4 языков совпадают) + `test:external-lang` (язык внешних сайтов) |
| Admin (слой API + правила кода) | `cd admin && npm test` (timeout, 401, HTML-ошибка; нет `console.log`/`any`, маршруты, ≤ 500 строк) |
| Admin (проверка типов + сборка) | `cd admin && npm run typecheck` · `npm run build` |

Тесты **герметичны**: `manage.py test` сам берёт `config.settings_test` — `.env` не читается, база — SQLite в памяти, кэш внутри процесса, `MEDIA_ROOT`/`PRIVATE_ROOT`/`BACKUP_DIR` — временная папка (настоящие файлы не трогаются), автоматическое резервное копирование выключено.

## С PostgreSQL

`/panel/stats` работает только на PostgreSQL, поэтому CI проверяет обе базы.

```bash
cd backend
TEST_DATABASE_URL=postgres://uzswlu:parol@localhost:5432/uzswlu python manage.py test --parallel
```

Внутри Docker: `requirements-dev.txt` (PyYAML, coverage, pip-audit) в image нет — сначала `docker compose exec backend pip install -r requirements-dev.txt`.

## Покрытие (coverage)

```bash
cd backend && pip install -r requirements-dev.txt
coverage run manage.py test && coverage report --skip-empty --show-missing --include='apps/*'
```

## Карта тестов

Что проверяет каждый файл и сколько в нём тестов — автоматическая таблица: [reference → Backend testlari xaritasi](../reference.md). Кратко:

| Папка | Что |
|---|---|
| `backend/tests/api/` | открытое API: контракт (`openapi.yaml`), сценарии, полнота Swagger |
| `backend/tests/panel/` | API админки: каждая коллекция (чтение → PATCH → копия → удаление), пагинация, запросы SPA |
| `backend/tests/security/` | безопасность: матрица ролей, IDOR, JWT, 2FA, файлы, имитация атак, давление на кэш |
| `backend/tests/hemis/` | контроль нагрузки HEMIS (расписание, пауза, circuit breaker, блокировка) |
| `backend/tests/core/` | резервные копии/восстановление/политика хранения, **документация** (`test_docs.py`) |
| `frontend/scripts/test-*.mts` | «последний удачный ответ», медиа-кэш, SEO, страницы, внешние ссылки (Node, без фреймворка) |

Тесты с тегом `slow` (>2 с или очень много запросов) пропускаются с `--exclude-tag=slow`.

## Как написать новый тест

- Хватает пустой базы: `tests.support.Base` (2 пользователя, 2 факультета, 2 кафедры — очень быстро).
- Нужны примерные данные: `SeededTestCase` (один раз на класс; есть `self.superadmin`).
- Вход в панель: `jwt_for('ed')` (заголовок Bearer) или `self.client.force_login(user)`; запрос: `api('get', url, headers)`.
- Если тест с большим числом логинов упирается в лимит (429) — `@loose('login')`.
- На медленный класс ставьте `@tag('slow')`.
- В тестах файлов создавайте образцы в коде (`tests/security/test_files.py`: `pdf()`, `ooxml()`, `png()`).
- Для теста, который пишет в базу и проверяет файлы или копии, — `TransactionTestCase` (пример: `tests/core/test_backup.py`).
- Вместо `time.sleep` управляйте временем (параметр `now=` или `override_settings`).

Подробно: [`backend/tests/README.md`](../../backend/tests/README.md).

## CI (GitHub Actions)

`.github/workflows/ci.yml` — при push в ветку `azik` и каждом pull request:

| Job | Что делает |
|---|---|
| `backend` | `makemigrations --check` (миграции соответствуют моделям), тесты + покрытие — в матрице **SQLite и PostgreSQL 16**, `build_docs --check` (документация не устарела) |
| `frontend` | `npm ci`, `npm test`, `npm run build` |
| `admin` | `npm ci`, `npm test`, `npm run build` (`vue-tsc` + `vite build`) |
| `audit` | `pip-audit`, `npm audit` — для информации (не роняет сборку) |

Если CI красный, сначала посмотрите, **какой job** упал: миграции → вы изменили модель и не сделали `makemigrations`; документация → `cd backend && python manage.py build_docs` и commit; ошибка типов → `cd admin && npm run typecheck`.
