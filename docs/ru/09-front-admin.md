# 9. Код сайта (frontend) и админ-панели

## Сайт — `frontend/` (Nuxt 4)

### Запуск

```bash
cd frontend && npx npm@11 install && npm run dev      # http://localhost:3000
npm run build                                          # production build (и в CI)
npm test                                               # серверная логика + SEO + правила страниц
```

В Docker сервис `frontend` сам выполняет `npm install && npm run dev`. Версия Node: Nuxt зафиксирован на `4.4.8` (для Node 22).

### Подключение к backend (`frontend/.env`)

| Переменная | Что |
|---|---|
| `NUXT_CMS_BASE` | адрес `/api/site` backend (`http://localhost:8000/api/site`); в Docker compose сам ставит `http://backend:8000/api/site` |
| `NUXT_API_BASE`, `NUXT_API_TOKEN` | полный адрес API и **`API_TOKEN`** (тот же, что в `.env` backend). Если `NUXT_API_BASE` пуст — mock-данные |
| `NUXT_STALE_IF_ERROR_SECONDS` | при падении backend последний ответ показывается столько секунд (3 часа; `0` — выключено) |
| `NUXT_REDIS_URL` | Redis для внутреннего кэша сайта (`useStorage('cache')`); пусто — память процесса (локальный dev). Обязателен в многопроцессном production |
| `NITRO_CLUSTER_WORKERS` | число процессов Node в production (build `node-cluster`); пусто — число ядер CPU |
| `NUXT_BACKEND_COOLDOWN_SECONDS` | столько секунд после падения backend к нему не обращаемся (15) |
| `NUXT_PUBLIC_SITE_URL` | **публичный адрес сайта** (`https://uzswlu.uz`): из него строятся canonical, hreflang, `sitemap.xml`, `robots.txt`, og:url. Заполните в production; если пусто, берётся адрес запроса (nginx должен передавать `Host`/`X-Forwarded-Proto`) |
| `NUXT_MEDIA_PUBLIC_ORIGIN` | адрес backend, видимый браузеру (`PUBLIC_SERVER_URL`) — чтобы заменить ссылки на картинки на `/media/…` сайта |

Токен хранится **только на сервере Nuxt** (`runtimeConfig`) и в браузер не попадает.

### Где что

Полный список маршрутов и серверных endpoint’ов: [reference → Frontend](../reference.md). Кратко:

| Задача | Файл |
|---|---|
| Новая страница | `app/pages/<имя>.vue` (префикс языка автоматически). Вызовите **`useSeo({ title, description, image })`** — для превью в Telegram/Facebook и поиска (проверяет `test:pages`) |
| SEO: canonical, hreflang, og:*, twitter | `app/composables/useSeo.ts` (общая часть в `app.vue`); картинка по умолчанию `public/og-default.jpg` (1200×630) |
| `sitemap.xml`, `robots.txt` | `server/routes/` + `shared/utils/seo.ts`; при новом типе страниц добавьте его в `FIXED` в `sitemap.xml.ts` или в меню |
| Меню | `app/utils/navigation.ts` и меню `site` из backend |
| Тексты интерфейса (4 языка) | `i18n/locales/{uz,ru,en,zh}.json` — добавляйте **во все четыре** |
| Переключение языка | `app/components/LangSwitcher.vue` (полная загрузка страницы + предзагрузка других языков), `app/plugins/locale-guard.client.ts` (язык = префикс адреса) |
| Язык внешних сайтов | `app/utils/externalLang.ts`, `app/plugins/external-lang.client.ts` — ссылки на lex.uz, hemis, student, studyin получают текущий язык |
| Блоки главной | `app/components/home/` |
| Endpoint, получающий данные из backend | `server/api/<имя>.get.ts` → `server/utils/backend.ts` |
| Типы данных | `shared/types/api.ts` (и `frontend/docs/openapi.yaml` — должны совпадать) |
| Кабинет сотрудника | `app/components/cabinet/`, `server/api/me/` |
| Страница факультета и деканат | `app/pages/faculty/[slug]/index.vue`, `app/pages/faculty/[slug]/dekanat.vue` (данные HEMIS) |
| Факультет: «История и деятельность», «Дисциплины» | `app/components/InfoSections.vue` (информационные разделы — сворачиваемые блоки; админка → Факультеты → «Fakultet haqida — bölimlar»), `app/components/faculty/FacultySubjects.vue` (дисциплины из HEMIS: поиск, фильтр, по 12 на страницу) |
| Страница кафедры | `app/pages/faculty/[slug]/kafedra/[id].vue` — название, заведующий, сотрудники (HEMIS) + краткое описание, фото, контакты, информационные разделы (админка → Кафедры); API `GET /faculties/{slug}/departments/{id}` |

**Информационные разделы (шаблон).** Сведения о факультете и кафедре, которых нет в HEMIS, — не один текст, а разделы шаблона: факультет — история, учебная и научная деятельность, международное сотрудничество, достижения, стажировки, материально-техническая база, поступление; кафедра — о кафедре, цели и задачи, научная деятельность, учебно-методическая работа и публикации, сотрудничество, достижения, духовно-просветительская работа. Шаблон (названия на 4 языках, порядок, подсказки) в одном месте — `backend/apps/structure/info.py`; админка получает его из `GET /api/cms/panel/info-templates`. В админке (общий `InfoSectionsEditor.vue`) — список разделов: заполненные языки отмечены, открыт один раздел, «+ Свой раздел» (тема вне шаблона, узбекское название обязательно). Пустой раздел на сайте не выводится, HTML очищается на бэкенде. Текст со старого сайта (uzswlu.uz) перенесён по разделам: факультеты — миграцией (`seed_data/faculty_sections.json`), кафедры — по названию кафедры в HEMIS (`seed_data/department_sections.json`, `python manage.py fill_department_info`; запускается при старте контейнера и после синхронизации HEMIS, каждая кафедра один раз — удалённое админом не возвращается).

### Что происходит при падении backend

`server/utils/last-good.ts` — «последний удачный ответ»: при падении backend сайт показывает последний успешный GET-ответ в течение `NUXT_STALE_IF_ERROR_SECONDS` и после падения `NUXT_BACKEND_COOLDOWN_SECONDS` не обращается к backend. В это время данные без старой копии (ни разу не открытая страница) сразу возвращают 503, не дожидаясь, — страница не зависает, область содержимого пуста; это только когда backend совсем недоступен (сеть/timeout, 502/503/504), ошибка 500/429 одного endpoint’а не блокирует другие запросы. При таком 503 вверху страницы появляется сообщение «Sayt vaqtinça yangilanmoqda» и кнопка «Qayta yuklaş» (`components/MaintenanceNotice.vue`, `composables/useMaintenance.ts`), сама страница тоже возвращается с 503 + `Retry-After: 60` + `no-store` (`plugins/maintenance.server.ts`) — если у nginx в кэше есть полная копия этой страницы, он отдаёт её, неполная страница не кэшируется. Страница ошибки (`error.vue`) при 503 показывает тот же текст. Медиа (`/media/…`) отдаётся через сайт с кэшированием (`media-cache.ts`).

### Если меняется контракт API

`frontend/docs/openapi.yaml` — **единый контракт** для frontend и backend. После изменения: подгоните `shared/types/api.ts`, обновите копию backend (`cd backend && python manage.py build_docs`) и запустите `python manage.py test tests.api` ([05-swagger](05-swagger.md)).

## Админ-панель — `admin/` (Vue 3 + Vite)

### Запуск

```bash
cd admin && npm install && npm run dev      # http://localhost:5173
npm run typecheck                           # vue-tsc --noEmit
npm run build                               # typecheck + vite build (и в CI)
```

| Переменная | Что |
|---|---|
| `BACKEND_URL` | адрес прокси Vite (по умолчанию `http://localhost:8000`; в Docker `http://backend:8000`) |
| `ADMIN_PORT` | порт админки (по умолчанию 5173) |
| `VITE_MEDIA_BASE`, `VITE_SITE_URL` | откуда браузер открывает картинки и сайт |

Запросы `/api` идут в backend через Vite (чтобы cookie работали с одного адреса). Если админка на другом адресе, он **обязан** быть в `TRUSTED_ORIGINS` в `.env` backend.

### Где что

Страницы и кто их видит: [reference → Admin panel sahifalari](../reference.md).

| Задача | Файл |
|---|---|
| Новая страница | `src/pages/XxxPage.vue` + маршрут в `src/router.ts` (`meta.roles` или `superOnly`) + пункт меню в `components/AppSidebar.vue` |
| Запрос к backend | `src/lib/api.ts` (`api.get/post/patch`) — **только через него** (прямого `fetch` нет). Timeout 30 с (загрузка файла 2 мин), ответ HTML/502 превращается в понятное сообщение, 401 ведёт к окончанию сессии |
| Окончание сессии, несохранённая работа | `src/lib/session.ts`, `components/SessionExpiredModal.vue`: если пользователь ничего не вводил — на страницу входа; если вводил (`trackUnsaved(dirty)` или писал в поле) — страница не меняется, «Войти снова» открывается в новом окне, после входа снова нажимается «Сохранить» |
| Состояние входа, проверка роли | `src/lib/auth.ts` |
| Поле на 4 языках | `components/I18nFields.vue`, `LangTabs.vue` |
| Текстовый редактор | `components/RichEditor.vue` (TipTap) |
| Время публикации поста (сейчас / дата из текста / заданное время) | `pages/PostEditPage.vue`; поиск даты в тексте — `src/lib/textdate.ts` (`detectPostDate`): узбекский (латиница, кириллица), русский, английский, китайский и записи `20.10.2026`, `2026-10-20`; нет года → текущий год (если выходит в будущее — прошлый), нет времени → 09:00, нет дня → 1-е число. Время в будущем — планирование (`Post.visible`: `published_at <= сейчас`; когда время наступает, `nightly` обновляет кэш сайта за ~15 с ([08](08-hemis-kesh.md))). Тесты: `admin/scripts/test-api.mts` (раздел 11) |
| Уведомление «Сохранено» | `src/lib/toast.ts`, `components/AppToaster.vue` — вызывается из `api.ts` после успешного сохранения/удаления |
| Выбор картинки/файла | `MediaPicker.vue`, `ImageField.vue`, `PdfAttachments.vue` |
| Стили | `src/styles.css` (Tailwind 4; здесь же глобальное правило `cursor: pointer` для кнопок) |

> **Скрытие по роли — только удобство.** Скрыть страницу из меню — не безопасность; настоящие права в backend (`apps/panel/collections.py`). Добавляя раздел, согласуйте оба места ([03-ruxsatlar](03-ruxsatlar.md)).
