# 7. Backups and restore

## What is backed up

One archive `backend/backups/uzswlu-YYYYMMDD-HHMMSS.tar.gz` (+ a `.json` next to it: size, sha256, database type, pinned or not):

| Inside | What |
|---|---|
| `db.pgdump` / `db.sqlite3` / `db.jsonl` | the database (PostgreSQL → `pg_dump`; SQLite → built-in API; `BACKUP_DB_FORMAT=json` → portable) |
| `media/` | images and files uploaded by admins |
| `private/` | citizens’ appeal attachments (private) |
| `manifest.json` | when, which database, how many files |

**Not in the backup**: `.env` (keys) — keep it separately, somewhere safe. The code is in git.

## How it runs automatically

Every day (**before** HEMIS) the `nightly` service takes a backup → **reads it back and verifies it** (sha256, archive integrity, `integrity_check` / `pg_restore --list`) → removes old ones by policy → copies to a second place if `BACKUP_COPY_TO` is set (sha256 compared).

Even if the backup fails, the HEMIS sync and other nightly jobs continue (the error is in the log: `docker compose logs nightly`).

## Retention policy

| Window | What stays | Setting |
|---|---|---|
| last 14 days | everything (manual ones too) | `BACKUP_KEEP_DAYS` |
| 14 days – 8 weeks | the latest of each week | `BACKUP_KEEP_WEEKS` |
| 8 weeks – 12 months | the latest of each month | `BACKUP_KEEP_MONTHS` |
| older than 12 months | the latest of each year, forever (`0`) | `BACKUP_KEEP_YEARS` |

Always kept: **pinned** backups and the newest `BACKUP_KEEP_MIN` (3). `BACKUP_KEEP_DAYS=0` — nothing is deleted. Even after years, ≈ 40 backups.

## Commands

In Docker: `docker compose exec backend python manage.py …`

| Goal | Command |
|---|---|
| Take a backup now | `backup` |
| Database only (no media) | `backup --no-media` |
| List (which window each is in) | `backup --list` |
| Preview what will be deleted | `backup --plan` (deletes nothing) |
| Remove the extras now | `backup --prune` |
| Check integrity | `backup --verify latest` (or a file name) |
| Pin / unpin | `backup --pin FILE` / `backup --unpin FILE` |
| Backups nearest a date | `backup --find 2026-08-15` |
| Is the backup fresh? (monitoring) | `backup --status` — an error code if stale (≥ 36 hours: `BACKUP_MAX_AGE_HOURS`) |
| Restore | `restore latest --yes` · `restore 2026-08-15 --yes` · `restore FILE --yes` |
| Restore only the database / only the files | `restore … --db-only` / `--media-only` |

## Scenarios

### A) Before a big change (upgrade, bulk edit)

```bash
docker compose exec backend python manage.py backup --label oldin
docker compose exec backend python manage.py backup --pin uzswlu-YYYYMMDD-HHMMSS-oldin.tar.gz
```

### B) Someone deleted a post/page (it was there yesterday)

1. `backup --find 2026-11-09` — see the backup nearest that date.
2. **You may not need to bring back the whole database**: first check “Trash” and “Versions” (post and settings versions) in the admin panel.
3. If you still need to restore, see (C). Changes made after the backup **will be lost** — that is why a `pre-restore` backup is taken first.

### C) Restore

```bash
docker compose stop backend nightly                                   # so open connections do not lock the database
docker compose run --rm backend python manage.py restore 2026-08-15 --yes   # or latest / a file name
docker compose up -d
```

Before restoring, a `…-pre-restore.tar.gz` of the current state is taken — if something goes wrong you can go back to it. Without `--yes` nothing changes. After a restore, `migrate` runs automatically (newer migrations are applied to an old backup) and the cache is cleared.

### D) The server is gone — moving to a new one

1. Install the project on the new server and put the `.env` files (kept separately) in place.
2. `docker compose up -d db`
3. Put the backup archive (and its `.json`) into `backend/backups/` (from the off-site copy: `BACKUP_COPY_TO`).
4. `docker compose run --rm backend python manage.py restore FILE --yes` → `docker compose up -d`.

### E) Moving PostgreSQL → SQLite (or the other way)

Take a backup with `BACKUP_DB_FORMAT=json` in the source environment; in the target, run `migrate` and then `restore FILE --yes` (the `pgdump` ↔ `sqlite` formats restore only into their own database).

## Rules and advice

- **A backup only on this server is not enough**: use `BACKUP_COPY_TO` (another disk/mounted network folder) or ship `backups/` elsewhere with `rsync`/`rclone` (`uzswlu.W009` warns about it).
  **In Docker (`docker-compose.prod.yml`):** set `BACKUP_COPY_DIR=/mnt/backup2` (Windows: `D:/uzswlu-zaxira`) in the root `.env` — the folder is mounted into `backend` and `nightly` as `/app/backup-copy` and `BACKUP_COPY_TO` is enabled automatically; then `docker compose -f docker-compose.prod.yml up -d backend nightly`. Check: `docker compose exec backend python manage.py backup --label sinov` → the output shows “nusxa: /app/backup-copy/…” and the file is on that disk.
- Backups are confidential (password hashes, citizens’ appeals): `backups/` never goes into git; restrict access to it.
- **Test a restore from time to time** (into a separate empty database): an untested backup is not a backup.
- Monitoring: call `backup --status` from cron or an uptime service — it reports a late backup.
- On PostgreSQL, the `pg_dump` version must not be lower than the server’s (17 in the image, `db` is 17 too).
- Space: media is fully archived every day; if media grows to gigabytes, shorten `BACKUP_KEEP_*` or set `BACKUP_MEDIA=false` and back media up separately (`rsync`).

Code: `backend/apps/core/backup.py`; commands: `commands/backup.py`, `commands/restore.py`; tests: `backend/tests/core/test_backup.py`.
