# 5. Swagger и контракт API

## Где

| Адрес | Что |
|---|---|
| http://localhost:8000/api/docs/ | Swagger UI (оформление: `SWAGGER_THEME=modern` или `classic`) |
| http://localhost:8000/api/redoc/ | ReDoc |
| http://localhost:8000/api/schema/ | OpenAPI 3.1 JSON/YAML |
| `/api/schema/?role=editor` | только действия, разрешённые этой роли |
| http://localhost:8000/api/docs/handbook/ | **Руководство проекта** (раздел «Loyiha qo‘llanmasi» на странице Swagger показывает эту страницу во фрейме) |

В строке разделов вверху страницы Swagger есть **«Loyiha qo‘llanmasi»**: это само руководство `docs/` (с поиском и кнопками UZ / RU / EN). Оно собирается командой `python manage.py build_docs` и копируется в `backend/apps/api/handbook.html` (в Docker есть только `backend/`), поэтому после правки руководства запустите `build_docs` и закоммитьте результат (CI проверяет `--check`). Руководство доступно с теми же правами, что и Swagger: при `API_DOCS_PUBLIC=false` — только вошедшим в админ-панель.

В production `API_DOCS_PUBLIC=false`: документ видит только сотрудник, вошедший в админ-панель.

**Сервер — всегда production.** «Try it out», панель «Sinash uchun kirish» и примеры curl в Swagger отправляются на `SWAGGER_SERVER_URL` независимо от того, где открыта страница (по умолчанию: `https://api.uzswlu.uz`, `backend/config/settings.py`). Чтобы проверять через Swagger локальный backend, укажите в `backend/.env` `SWAGGER_SERVER_URL=http://localhost:8000`.

## Проверка в Swagger (API админки)

1. Введите логин и пароль в панели **«Sinash uchun kirish»** вверху страницы (и код, если включена 2FA). Токен автоматически подставляется в **Authorize → `panelJwt`**.
2. Вручную: `POST /api/cms/users/login` → «Try it out» → `token` из ответа введите в **Authorize**.
3. Действия, не разрешённые вашей роли, бледнеют; есть фильтр «только разрешённые мне».
4. Для открытого API сайта: **Authorize → `bearerAuth`** — введите `API_TOKEN` (если `API_TOKEN` пуст — не нужно). Кабинет сотрудника (`/api/me*`): `userSession` (cookie) или `staffBearer` (токен: `manage.py issue_staff_session <hemis_id>`).
5. В описании каждого действия админки: какие роли могут его выполнять (`x-roles`) и правила на уровне объекта («Qoida: …»).

## Как собирается документ

| Часть | Источник | Код |
|---|---|---|
| Открытое API сайта (`/api/home`, `/api/posts`…) | **контракт** `frontend/docs/openapi.yaml` (подключён в Docker; иначе копия `backend/apps/api/contract/openapi.yaml`) | `apps/api/swagger.py: merge_contract` |
| API админки (`/api/cms/*`) | **автоматически** из кода коллекций (ручного списка нет) | `apps/api/swagger_fields.py`, `swagger.py: _expand_admin` |
| Роли (`x-roles`) и раздел «Rollar» | **из ролей в базе** (админка → Роли и права: роли и наборы прав): для каждой роли вызывается настоящий `can()`; новая или изменённая роль видна сразу (`x-role-catalog`), `?role=` принимает эти же роли | `swagger.py: _probe`, `_tag_roles` |
| Фильтр роли `?role=` | postprocessing схемы | `swagger.py: filter_by_role` |
| Оформление страницы и панель входа | `backend/apps/api/templates/api/swagger_modern.html` | — |

Копия вручную не обновляется: `cd backend && python manage.py build_docs` переносит её из контракта, а версию в заголовке Swagger берёт из версии проекта (`admin/package.json` → `backend/apps/api/contract/VERSION`). Если копия или версия устарели, падает `backend/tests/core/test_docs.py` (и `build_docs --check` в CI) — Swagger на сервере никогда не устаревает.

## Кто гарантирует, что документ и код совпадают

- `tests/api/test_swagger.py` — **каждый** работающий в коде endpoint/действие есть в документе (добавить новый и забыть документ нельзя).
- `tests/security/test_role_matrix.py` — роли в Swagger сравниваются с реальными ответами (если документ говорит «разрешено», сервер не отдаёт 403, и наоборот).
- `tests/api/test_contract.py` — реальные ответы API соответствуют схеме `openapi.yaml` (4 языка × все endpoint’ы) — с тегом `slow`.

## Как сделать …

| Цель | Путь |
|---|---|
| Чтобы новая коллекция админки появилась в Swagger | добавьте её в `collections.py` — появится сама; проверяет `tests.api.test_swagger` |
| Изменить описание открытого endpoint’а | правьте `frontend/docs/openapi.yaml` (единый контракт для frontend и backend), затем `build_docs` |
| Изменить вид Swagger | `SWAGGER_THEME=classic` или `swagger_modern.html` |
| Увидеть все адреса таблицей | [reference → Manzillar](../reference.md) |
