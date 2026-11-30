# 1. Getting started: installation and daily commands

## What you need

| Software | Why |
|---|---|
| Docker Desktop (Compose) | backend, database, nightly, site and admin — all in containers |
| Node.js 22 | only if you work without containers, or for tests/`typecheck` |
| Python 3.13 | only if you run the backend without a container (locally), or for tests |
| Git | — |

## First run

```bash
cp .env.docker.example .env.docker        # PostgreSQL user/password
cp backend/.env.example backend/.env      # backend settings
cp frontend/.env.example frontend/.env    # site settings
```

In the `.env` files, **change**:

1. `.env.docker` → `POSTGRES_PASSWORD`; the password in `backend/.env` → `DATABASE_URL` must be **exactly the same**.
2. `backend/.env` → `SECRET_KEY` (long and random), `SUPERADMIN_PASSWORD` (the first superadmin’s password).
3. `API_TOKEN` (backend) = `NUXT_API_TOKEN` (frontend) — identical in both. Left empty locally, it is not checked.

Random key: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

```bash
docker compose up -d
```

The first run takes **1–2 minutes**: the `backend` container applies migrations, collects static files, creates demo content and a superadmin in an **empty database** (`seed_demo --first-run`) and prints `manage.py check` warnings. On later runs, content the admin deleted does not come back.

| Service | Purpose |
|---|---|
| `db` | PostgreSQL 17 (data in the `pgdata` volume) |
| `backend` | Django API (in Docker: `runserver` with `DEBUG=true`, otherwise gunicorn). Health check: `/healthz` |
| `nightly` | nightly jobs: backup, HEMIS sync, clean-up ([08-hemis-kesh](08-hemis-kesh.md)) |
| `frontend` | Nuxt site (:3000) |
| `admin` | Vue admin panel (:5173) |

## Signing in

- Admin panel: http://localhost:5173 → login `superadmin` (or `SUPERADMIN_USERNAME`), password — `SUPERADMIN_PASSWORD`.
- Site: http://localhost:3000 · Swagger: http://localhost:8000/api/docs/ (production: https://api.uzswlu.uz/api/docs/)

> The superadmin is created only when there are **no** users. In production (`DEBUG=false`) it is not created with a password shorter than 12 characters or a common one.

## Daily commands

| To do | Command |
|---|---|
| See the status | `docker compose ps` |
| Logs (live) | `docker compose logs -f backend` (or `nightly`, `frontend`, `admin`, `db`) |
| Restart | `docker compose restart backend` |
| Code changed (Python) | the `backend/` folder is mounted into the container — the dev server reloads itself |
| Libraries changed (`requirements.txt`) | `docker compose up -d --build backend nightly` |
| A Django command | `docker compose exec backend python manage.py <command>` |
| Database shell | `docker compose exec backend python manage.py shell` |
| SQL shell | `docker compose exec db psql -U uzswlu uzswlu` |
| Stop (data is kept) | `docker compose down` |
| ⚠️ **Delete** the database completely | `docker compose down -v` — the `pgdata` volume is lost! Take a `backup` first |

All `manage.py` commands: [reference → commands](../reference.md).

## Without containers (local, no Postgres)

```bash
cd backend && pip install -r requirements.txt
export DEBUG=true DATABASE_URL=sqlite:///db.sqlite3 SUPERADMIN_PASSWORD=...
python manage.py migrate && python manage.py seed_demo && python manage.py runserver 8000
```

With SQLite, statistics (`/panel/stats`) and the Payload import do not work — they are PostgreSQL-only. Admin: `cd admin && npm install && npm run dev`, site: `cd frontend && npx npm@11 install && npm run dev`.

## Good to know on Windows

- `.sh` files must be saved with **LF** line endings (`.gitattributes` ensures this). Otherwise Docker says `docker-entrypoint.sh: no such file or directory`.
- If a port is busy (`ports are not available`), `netstat -ano | findstr ":8000"` shows why (often a `netsh interface portproxy` rule). Put `BACKEND_PORT=3001` in the root `.env` and set `PUBLIC_SERVER_URL=http://localhost:3001` in `backend/.env`.
- Changes in the Windows folder reach the container through `CHOKIDAR_USEPOLLING` (already configured).
- Tests: in PowerShell, `.\scripts\test.ps1`.

## Next step

[02-tuzilma](02-tuzilma.md) — get to know the folders and architecture, then go to the section you need (the table on the [home page](README.md)).
