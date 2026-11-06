# Deployment (production)

## Prerequisites

- Docker Engine / Docker Desktop with Compose v2.
- A domain and TLS termination (Nginx/ingress/load balancer).
- Backend directory `back/` as build context.

## 1. Environment

```bash
cd back
cp .env.production.example .env.production
```

Replace every `CHANGE_ME` value:

- `SECRET_KEY` — long random value (e.g. `openssl rand -hex 32`).
- `POSTGRES_PASSWORD` and the same password inside `DATABASE_URL`.
- `CORS_ORIGINS` — exact frontend origin(s).
- `ALLOWED_HOSTS` — domain plus internal hosts if needed.
- `EXPOSE_AUTH_TOKENS=false`.
- Keep `DEBUG=false`, `ENVIRONMENT=production`.

Never commit `.env.production`.

## 2. Build and start

Compose variable interpolation reads `.env.production` only when it is passed
explicitly with `--env-file`.

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

Backend runs `alembic upgrade head` before Uvicorn. PostgreSQL and Redis are not
published to the host; only Nginx listens on port 80.

Check:

```bash
docker compose -f docker-compose.prod.yml ps
curl -fsS http://localhost/health/ready
docker compose -f docker-compose.prod.yml logs --tail=100 backend
```

## 3. Seed content

```bash
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_players
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_packs
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_games
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_season
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_quests
docker compose -f docker-compose.prod.yml exec backend python -m scripts.seed_achievements
```

Create the first superadmin:

```bash
docker compose -f docker-compose.prod.yml exec \
  -e ADMIN_EMAIL=admin@example.com \
  -e ADMIN_USERNAME=admin \
  -e ADMIN_PASSWORD='<strong-password>' \
  backend python -m scripts.seed_admin
```

Change the password immediately after first login and store secrets in a
secret manager.

## 4. TLS / reverse proxy

Nginx currently serves HTTP and proxies REST + WebSocket. Terminate TLS in
front of it or add certificates to `nginx/nginx.conf`. When
`ENVIRONMENT=production`, the application adds HSTS; HSTS only takes effect
over HTTPS.

Security headers added by the API: `X-Content-Type-Options`,
`X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`,
`Content-Security-Policy: frame-ancestors 'none'` and, in production, HSTS.
Nginx does not expose its version.

## 5. Migrations

Applied automatically on backend start. Manual control:

```bash
docker compose -f docker-compose.prod.yml exec backend alembic current
docker compose -f docker-compose.prod.yml exec backend alembic upgrade head
```

Policy: migration files are committed, reviewed and must support
`upgrade → downgrade → upgrade` on a clean database. Test them on a staging
database before production.

## 6. Backups and restore

Backups are PostgreSQL logical dumps (Redis holds cache/queues only).

Backup (PowerShell-safe binary redirect):

```powershell
cmd /c "docker compose -f docker-compose.prod.yml exec -T postgres pg_dump -U football -Fc football_game > backup.dump"
```

Restore (stop writers first):

```powershell
docker compose -f docker-compose.prod.yml stop backend celery_worker celery_beat
cmd /c "docker compose -f docker-compose.prod.yml exec -T postgres pg_restore -U football -d football_game --clean --if-exists < backup.dump"
docker compose -f docker-compose.prod.yml start backend celery_worker celery_beat
```

Schedule daily dumps, copy them off-host, and test restore regularly.

## 7. Logs and health

- Production logs are structured JSON (structlog).
- `GET /health/live` — liveness.
- `GET /health/ready` — PostgreSQL + Redis readiness.
- Access logs include `request_id`, method, path, status, duration.
- Critical operations are logged: wallet transactions, game completion, pack
  opening, PvP finish, quest claims, achievements, admin actions.

## 8. Upgrade / rollback

```bash
docker compose --env-file .env.production -f docker-compose.prod.yml build
docker compose --env-file .env.production -f docker-compose.prod.yml up -d
```

Rollback application image first if a deploy fails. Roll back a migration only
with a tested `downgrade` and a fresh backup.

## 9. Resource notes

- Uvicorn runs 4 workers by default (`docker-compose.prod.yml`); scale with a
  load balancer and sticky WebSocket routing if needed.
- Celery worker/beat run as separate containers and must stay on exactly one
  beat instance.
- PostgreSQL and Redis data live in named volumes (`pgdata`, `redisdata`).
