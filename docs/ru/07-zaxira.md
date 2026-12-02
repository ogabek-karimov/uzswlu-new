# 7. Резервные копии (backup) и восстановление

## Что копируется

Один архив `backend/backups/uzswlu-YYYYMMDD-HHMMSS.tar.gz` (+ рядом `.json`: размер, sha256, тип базы, закреплён ли):

| Внутри | Что |
|---|---|
| `db.pgdump` / `db.sqlite3` / `db.jsonl` | база (PostgreSQL → `pg_dump`; SQLite → встроенный API; `BACKUP_DB_FORMAT=json` → переносимый) |
| `media/` | картинки и файлы, загруженные админом |
| `private/` | вложения обращений граждан (закрытые) |
| `manifest.json` | когда, какая база, сколько файлов |

**В копию не входит**: `.env` (ключи) — храните его отдельно, в надёжном месте. Код — в git.

## Как работает автоматически

Сервис `nightly` каждый день (**до** HEMIS) делает копию → **перечитывает и проверяет** её (sha256, целостность архива, `integrity_check` / `pg_restore --list`) → по политике удаляет старые → если задан `BACKUP_COPY_TO`, копирует во второе место (sha256 сравнивается).

Даже если копирование упало, синхронизация HEMIS и другие ночные задачи продолжаются (ошибка в логе: `docker compose logs nightly`).

## Политика хранения

| Окно | Что остаётся | Настройка |
|---|---|---|
| последние 14 дней | всё (и сделанные вручную) | `BACKUP_KEEP_DAYS` |
| 14 дней – 8 недель | самая поздняя за каждую неделю | `BACKUP_KEEP_WEEKS` |
| 8 недель – 12 месяцев | самая поздняя за каждый месяц | `BACKUP_KEEP_MONTHS` |
| старше 12 месяцев | самая поздняя за каждый год, навсегда (`0`) | `BACKUP_KEEP_YEARS` |

Всегда остаются: **закреплённые** копии и `BACKUP_KEEP_MIN` (3) самых новых. `BACKUP_KEEP_DAYS=0` — ничего не удаляется. Даже через годы ≈ 40 копий.

## Команды

В Docker: `docker compose exec backend python manage.py …`

| Цель | Команда |
|---|---|
| Сделать копию сейчас | `backup` |
| Только база (без медиа) | `backup --no-media` |
| Список (в каком окне каждая) | `backup --list` |
| Заранее посмотреть, что удалится | `backup --plan` (ничего не удаляет) |
| Удалить лишние сейчас | `backup --prune` |
| Проверить целостность | `backup --verify latest` (или имя файла) |
| Закрепить / открепить | `backup --pin ФАЙЛ` / `backup --unpin ФАЙЛ` |
| Копии, ближайшие к дате | `backup --find 2026-08-15` |
| Свежая ли копия? (мониторинг) | `backup --status` — код ошибки, если устарела (≥ 36 часов: `BACKUP_MAX_AGE_HOURS`) |
| Восстановить | `restore latest --yes` · `restore 2026-08-15 --yes` · `restore ФАЙЛ --yes` |
| Восстановить только базу / только файлы | `restore … --db-only` / `--media-only` |

## Ситуации

### A) Перед большим изменением (обновление, массовая правка)

```bash
docker compose exec backend python manage.py backup --label oldin
docker compose exec backend python manage.py backup --pin uzswlu-YYYYMMDD-HHMMSS-oldin.tar.gz
```

### B) Кто-то удалил пост/страницу (вчера ещё была)

1. `backup --find 2026-11-09` — посмотрите копию, ближайшую к этой дате.
2. **Возможно, возвращать всю базу не нужно**: сначала проверьте в админ-панели «Корзину» и «Версии» (версии постов и настроек).
3. Если всё же нужно восстановить — см. раздел (C). Изменения, внесённые после копии, **пропадут** — поэтому сначала делается копия `pre-restore`.

### C) Восстановление

```bash
docker compose stop backend nightly                                   # чтобы открытые соединения не блокировали базу
docker compose run --rm backend python manage.py restore 2026-08-15 --yes   # или latest / имя файла
docker compose up -d
```

Перед восстановлением из текущего состояния делается `…-pre-restore.tar.gz` — при ошибке можно вернуться к нему. Без `--yes` ничего не меняется. После восстановления автоматически выполняется `migrate` (если копия старая, применяются новые миграции) и очищается кэш.

### D) Сервер полностью потерян — переезд на новый

1. Установите проект на новом сервере, положите файлы `.env` (хранившиеся отдельно).
2. `docker compose up -d db`
3. Положите архив копии (и `.json`) в `backend/backups/` (из внешней копии: `BACKUP_COPY_TO`).
4. `docker compose run --rm backend python manage.py restore ФАЙЛ --yes` → `docker compose up -d`.

### E) Переезд PostgreSQL → SQLite (или наоборот)

В исходной среде сделайте копию с `BACKUP_DB_FORMAT=json`, в целевой выполните `migrate` и `restore ФАЙЛ --yes` (форматы `pgdump` ↔ `sqlite` восстанавливаются только в свою базу).

## Правила и советы

- **Копии только на этом сервере недостаточно**: `BACKUP_COPY_TO` (другой диск/подключённая сетевая папка) или выносите `backups/` наружу через `rsync`/`rclone` (предупреждает `uzswlu.W009`).
  **В Docker (`docker-compose.prod.yml`):** в корневой `.env` укажите `BACKUP_COPY_DIR=/mnt/backup2` (Windows: `D:/uzswlu-zaxira`) — папка подключается к `backend` и `nightly` как `/app/backup-copy`, и `BACKUP_COPY_TO` включается автоматически; затем `docker compose -f docker-compose.prod.yml up -d backend nightly`. Проверка: `docker compose exec backend python manage.py backup --label sinov` → в выводе «nusxa: /app/backup-copy/…», и файл на том диске.
- Копии — конфиденциальные данные (хеши паролей, обращения граждан): `backups/` не попадает в git, ограничьте к ней доступ.
- **Время от времени проверяйте восстановление** (в отдельной пустой базе): непроверенная копия — не копия.
- Мониторинг: вызывайте `backup --status` из cron или uptime-сервиса — он сообщит о запоздавшей копии.
- В PostgreSQL версия `pg_dump` не должна быть ниже версии сервера (в image — 17, `db` тоже 17).
- Место: медиа архивируется полностью каждый день; если медиа дорастёт до гигабайтов, сократите `BACKUP_KEEP_*` или сделайте `BACKUP_MEDIA=false` и копируйте медиа отдельно (`rsync`).

Код: `backend/apps/core/backup.py`; команды: `commands/backup.py`, `commands/restore.py`; тесты: `backend/tests/core/test_backup.py`.
