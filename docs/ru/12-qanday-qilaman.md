# 12. Как сделать: рецепты расширения кода

Каждый рецепт: **что меняете → в каком файле → что проверяете**. В конце всегда: `cd backend && python manage.py test` и (если затронута документация) `python manage.py build_docs`.

## Новая коллекция админки (например, «Новый раздел»)

1. **Модель**: в нужном приложении (`backend/apps/<приложение>/models.py`); для текстов — 4-язычный `JSONField` (`apps/core/fields.py`, `LANGS`). Затем `python manage.py makemigrations`.
2. **Класс коллекции**: `backend/apps/panel/collections.py` — наследуйтесь от `Collection`: `slug`, `model`, `access` (кто что может), `out()` (модель → JSON), `write()` (JSON → модель), при необходимости `can()`/`scope()` (правило на уровне объекта) и `rules` (текст для Swagger).
3. **Добавьте в реестр**: `REGISTRY` в конце того же файла. URL отдельно не пишется — `/api/cms/<slug>` работает автоматически.
4. **Страница админки**: `admin/src/pages/<Имя>Page.vue`, `admin/src/router.ts` (`roles`/`superOnly`) и меню.
5. **Тест**: добавьте пример в `backend/tests/panel/test_collections.py` и для прав — в `tests/security/test_access_control.py`.
6. **Проверка**: таблица ролей (`docs/reference.md`) обновится сама — запустите `build_docs`; в Swagger (`/api/docs/?role=editor`) появятся новые действия.

## Добавить поле в существующую модель

1. Поле в модель → `makemigrations` → `migrate`.
2. Добавьте в методы коллекции `out()` и `write()` (`apps/panel/collections.py`). Если это текст — очистка HTML через `core/html.py`.
3. Если нужно на открытом сайте: `apps/api/builders.py` (форма ответа) и `frontend/docs/openapi.yaml` + `frontend/shared/types/api.ts` (контракт). Тест контракта: `tests/api/test_contract.py`.
4. Форма админки: соответствующий `admin/src/pages/*Page.vue`.

## Новый открытый endpoint API

1. View: `backend/apps/api/views.py` (или `staff.py` — для кабинета). Для списка/GET кэш даёт `CachedGetMixin` (`apps/api/common.py`).
2. Адрес: `backend/apps/api/urls.py`.
3. Задайте `throttle_scope` (`public`, `search`, `appeals`, …) — список в `settings.py → DEFAULT_THROTTLE_RATES`. Если нужна новая категория, добавьте её туда и `THROTTLE_<ИМЯ>` в `.env.example`.
4. Описание в Swagger через `@extend_schema` (`tags`, `summary`).
5. Сторона сайта: `frontend/server/api/…` (сюда обращается браузер) и типы в `frontend/shared/types/api.ts`.
6. Тест: `tests/api/test_flows.py` (сценарий), `tests/api/test_swagger.py` (есть ли в документе).
7. **Безопасность**: если объект отдаётся по ID — добавьте тест «чужая запись», как в `tests/security/test_data_theft.py`.

## Новая страница сайта

1. `frontend/app/pages/<имя>.vue` — внутри **`useSeo({ title: () => t('…'), description: () => t('…') })`** (если есть картинка — `image`). Для закрытой страницы — `noindex: true`.
2. Тексты — в `i18n/locales/{uz,ru,en,zh}.json`, **во все четыре** (проверяет `npm run test:pages`).
3. Если выводится в меню — меню backend; внутренние ссылки меню сами попадают в `sitemap.xml`. Если в меню нет — добавьте в `FIXED` в `server/routes/sitemap.xml.ts`.
4. `cd frontend && npm test`.

## Новый язык (например, `kk`)

1. Backend: `apps/core/fields.py` → `LANGS`.
2. Сайт: `frontend/nuxt.config.ts` → `i18n.locales` и `frontend/i18n/locales/kk.json` (копия `uz.json`).
3. Админка: 4-язычные поля (`admin/src/components/LangTabs.vue`) берут список языков — проверьте этот файл.
4. В существующих записях новый язык будет пуст; `HIDE_UNTRANSLATED_POSTS` скрывает посты без перевода.

## Новая роль

1. `backend/apps/accounts/models.py` → `ROLES` (+ миграция; длина поля `role` — 12 символов).
2. `backend/apps/panel/collections.py` → набор ролей (как `EDITORS`, `SDG`) и `access` нужных коллекций.
3. `admin/src/router.ts` — в `roles` страницы; видимость меню.
4. Тесты: `tests/security/test_access_control.py`, `tests/security/test_jwt_roles.py`.
5. `build_docs` — обновится таблица роль × коллекция.

## Изменить лимит запросов

В `.env` — `THROTTLE_<ИМЯ>=число/период` (`sec`, `min`, `hour`, `day`), затем перезапустите backend: `docker compose restart backend`. Список: [reference → Sozlamalar](../reference.md).

## Восстановить пароль superadmin

```bash
docker compose exec backend python manage.py changepassword superadmin
```

Если superadmin пропал (например, всё удалено): только когда пользователей **нет**, `seed_demo --first-run` создаёт нового из настроек `SUPERADMIN_*`; иначе через `manage.py shell` поставьте существующему пользователю `role` = `superadmin`.

## Новая команда (`manage.py`)

`backend/apps/<приложение>/management/commands/<имя>.py` — `BaseCommand`, текст `help` писать **обязательно**: из него автоматически строится таблица команд в `reference.md`. Затем `build_docs`.

## Новая ночная задача

В список `TASKS` в `backend/apps/core/nightly.py` (порядок важен: копия первой). Проверьте, что ошибка задачи не останавливает остальные (примеры в `tests/hemis/…`, `tests/core/test_backup.py`).

## Новая настройка `.env`

1. В `settings.py` — `env('ИМЯ', 'умолчание')` (или `env_bool`, `env_list`).
2. Добавьте в `backend/.env.example` с комментарием.
3. `build_docs` — таблица «Sozlamalar» обновится сама.

## Новый тест

- Файл: `backend/tests/<область>/test_<имя>.py`; базовые классы — `tests/support.py` (`Base`, `SeededTestCase`, `jwt_for`, `api`, `loose`).
- Медленный тест — `@tag('slow')`.
- Только один тест: `python manage.py test tests.panel.test_collections.NomTest.test_x`.
- Подробно: [06-testlar](06-testlar.md).

## Новая страница руководства

Напишите `docs/NN-nom.md`, положите перевод с тем же именем в `docs/ru/` и `docs/en/` → добавьте в «Карту документов» всех трёх `README.md` → `cd backend && python manage.py build_docs`. Ссылки, пути к файлам и наличие перевода проверяются тестом. Меняете существующий раздел руководства — обновите и ru/en-копию.

## Следующий шаг

Если возникла проблема: [11-muammolar](11-muammolar.md).
