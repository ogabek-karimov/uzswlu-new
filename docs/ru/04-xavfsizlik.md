# 4. Безопасность: что защищено, где и как проверяется

## Угроза → защита → код → тест

| Угроза | Защита | Код | Тест |
|---|---|---|---|
| Подбор пароля | 5 ошибок → блок на 15 минут; логин — 10/мин; несуществующие логины тоже блокируются (логин не подобрать) | `apps/panel/auth.py`, `core/throttles.py` | `tests/security/test_auth.py`, `test_hardening.py` |
| Получение чужих данных подменой id (IDOR) | кабинет — только по HEMIS ID из сессии; область факультета; владелец поста | `api/views_staff.py`, `panel/collections.py` | `test_access_control.py`, `test_data_theft.py` |
| Поиск хеша пароля через `where`/`sort` | только собственные открытые поля модели; переход по связанным таблицам отклоняется | `apps/panel/query.py` | `test_query_injection.py` |
| Кража/повторное использование токена | `jti` в JWT; отзыв при logout/обновлении/смене пароля/закрытии учётной записи | `apps/panel/jwt.py` | `test_jwt_roles.py` |
| Обход 2FA | TOTP, один код дважды не работает, ошибки кода блокируются | `apps/panel/twofactor.py` | `test_auth.py` |
| CSRF (с cookie) | записывающие запросы — по `Origin` (`TRUSTED_ORIGINS`) | `apps/panel/auth.py` | `test_auth.py` |
| Загрузка вредоносного файла (PDF/Office/картинка) | magic bytes, картинка пересобирается, активное содержимое PDF/OOXML отклоняется, лимиты zip-бомбы | `apps/core/filesafe.py`, `core/uploads.py` | `test_files.py` |
| Открытый доступ к файлам обращений граждан | вне открытого `/media/` (`PRIVATE_ROOT`), скачивает только superadmin | `apps/core/storage.py` | `test_files.py` |
| Выполнение скрипта из скачанного файла в браузере | строгий Content-Type, `nosniff`, CSP `sandbox`, опасный тип → `attachment` | `apps/core/middleware.py` | `test_files.py` |
| Вредоносный HTML в тексте (XSS) | HTML редактора очищается `nh3` | `apps/core/html.py` | `test_files.py` |
| Поддельное/большое тело запроса | JSON только объект, лимит глубины, байты NUL удаляются, размер ограничен по пути | `apps/core/parsers.py`, `core/middleware.py` | `test_hardening.py` |
| Скрапинг и слишком много запросов | `THROTTLE_*` (по IP/пользователю), `NUM_PROXIES` | `apps/core/throttles.py` | `test_throttling_cache.py` |
| Заполнение кэша (cache-busting) | в ключ кэша входят только известные параметры | `apps/api/common.py` (`CACHE_PARAMS`) | `test_cache_pressure.py` |
| Частный ответ остаётся в кэше | ответы админки/кабинета/входа — `private, no-store`; защищённые токеном — `private` | `apps/core/middleware.py`, `api/common.py` | `test_hardening.py`, `test_cache_pressure.py` |
| Подделка статистики | повторы `/hit` — раз в 10 с, скачивания — раз в час (по IP) | `apps/api/hits.py`, `api/views.py` | `test_cache_pressure.py` |
| Лишняя нагрузка на HEMIS | только ночью, паузы, бюджет запросов, circuit breaker, глобальный лимит OAuth | `apps/hemis/guard.py`, `hemis/schedule.py` | `tests/hemis/test_load_control.py` |
| Неверная настройка в production | при запуске предупреждает `manage.py check` | `apps/core/checks.py` | `test_production_checks.py` |
| Документ о правах расходится с кодом | роли в Swagger сравниваются с реальными 403 | `apps/api/swagger.py` | `test_role_matrix.py`, `tests/api/test_swagger.py` |

Всё вместе: `cd backend && python manage.py test tests.security` (≈10 с).

## Регулярные проверки (вручную или в CI)

| Что | Команда | Когда |
|---|---|---|
| Настройки production | `python manage.py check` (с `DEBUG=false`) — [reference → проверки](../reference.md) | при каждом деплое |
| Уязвимые библиотеки Python | `pip install pip-audit && pip-audit -r backend/requirements.txt` | минимум раз в месяц (есть и в CI, для информации) |
| Уязвимые библиотеки Node | `cd frontend && npm audit --audit-level=high` · `cd admin && npm audit --audit-level=high` | так же |
| Тесты безопасности | `python manage.py test tests.security` | при каждом изменении |
| История входов и активность | Админ-панель → «История входов», «Журнал активности» (только superadmin) | при подозрении |

## Обязательные настройки для production

| Переменная | Значение | Зачем |
|---|---|---|
| `DEBUG` | `false` | иначе Swagger открыт и видны ошибки |
| `SECRET_KEY` | ≥ 50 символов, случайный | на нём держатся JWT и сессии (`W003`) |
| `API_TOKEN` | ≥ 24 символов, случайный (на frontend совпадает с `NUXT_API_TOKEN`) | открытое API открывает только сервер сайта (`W001`, `W002`) |
| `ALLOWED_HOSTS` | только ваш домен | не `*` (`W004`) |
| `TRUSTED_ORIGINS` | только домены админки и сайта (**без localhost**) | адреса, отправляющие запросы с cookie (`W007`) |
| `NUM_PROXIES` | за nginx `1`, за Cloudflare + nginx `2` | иначе все пользователи видны как один IP и лимиты не работают (`W005`) |
| `API_DOCS_PUBLIC` | `false` | Swagger только для вошедших в админ-панель (`W006`) |
| `SWAGGER_SERVER_URL` | `https://api.uzswlu.uz` (по умолчанию) | «Try it out» в Swagger всегда идёт в production API |
| `SUPERADMIN_PASSWORD` | ≥ 12 символов, не простой | иначе superadmin не создаётся |
| `REQUIRE_2FA_ROLES` | `superadmin,editor` | обязательная двухэтапная проверка |
| `REDIS_URL` | обязателен при нескольких процессах/серверах | чтобы блокировки и счётчики лимитов были общими |
| `BACKUP_COPY_TO` | другой диск/сетевая папка | чтобы при поломке диска не пропала и копия (`W009`) |

Сторона nginx (HTTPS, `X-Forwarded-Proto`, правила `/media/`, закрытый `/private/`): [10-server](10-server.md).

## Реагирование на инциденты (что делать)

| Ситуация | Шаги |
|---|---|
| Сотрудник ушёл или учётная запись взломана | Админ-панель → Пользователи → статус **«Закрыт»** (токены сразу умирают); смените пароль |
| Утёк пароль superadmin | `docker compose exec backend python manage.py changepassword <login>`; просмотрите «Историю входов»; включите 2FA |
| Утёк `API_TOKEN` | `API_TOKEN=новый,старый` → обновите `NUXT_API_TOKEN` на frontend → `API_TOKEN=новый` (замена без простоя) |
| Утёк `SECRET_KEY` | поставьте новый, перезапустите backend — все сессии и JWT отзываются, все входят заново |
| Подозрительная нагрузка (DoS/скрапинг) | `docker compose logs backend`; понизьте `THROTTLE_*`; заблокируйте IP на уровне nginx |
| Данные повреждены/удалены | [07-zaxira](07-zaxira.md): `backup --find <дата>` → `restore <дата> --yes` |
| Утёк токен кабинета сотрудника | удалите записи `StaffSession` (`manage.py shell`) или дождитесь окончания срока (12 часов) |

## Намеренно оставленные места (знайте о них)

- Docker image работает от `root` (для локального/простого деплоя; в более строгой среде добавьте `USER`).
- `?trash=true` открыт ролям, которые могут читать посты (просмотр корзины).
- Перенаправление HTTP → HTTPS делает nginx (`SECURE_SSL_REDIRECT` не включён, чтобы не ломать healthcheck Docker).
- `/api/site/*` (совместим с Payload) открыт без `API_TOKEN` — для frontend; секретных данных не отдаёт.
- Ключ TOTP хранится в базе открыто (стандартный способ), в API никогда не показывается.
- Проверка файлов — не антивирус (zero-day не исключает) — [`backend/README.md`](../../backend/README.md), раздел «Fayllar xavfsizligi».
