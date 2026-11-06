# Load testing

## Read-only smoke test

`scripts/load_smoke.py` sends concurrent GET requests to hot public endpoints and
prints throughput and latency percentiles. It does not mutate data.

```bash
docker compose exec backend python -m scripts.load_smoke
```

Environment variables:

- `BASE_URL` — default `http://localhost:8000`; from inside Compose use
  `http://backend:8000`.
- `CONCURRENCY` — parallel requests, default `20`.
- `REQUESTS_PER_ENDPOINT` — default `100`.
- `TOKEN` — optional access token; adds authenticated read endpoints
  (`/users/me`, `/quests/daily`, `/economy/wallet`).

Example:

```bash
docker compose exec \
  -e BASE_URL=http://backend:8000 \
  -e CONCURRENCY=25 \
  -e REQUESTS_PER_ENDPOINT=200 \
  backend python -m scripts.load_smoke
```

The script exercises:

- `/health`
- `/api/v1/players?limit=20`
- `/api/v1/cards?limit=20`
- `/api/v1/leaderboard/global`
- with `TOKEN`: `/api/v1/users/me`, `/api/v1/quests/daily`,
  `/api/v1/economy/wallet`

## What to test separately

Mutating flows need disposable users and a staging database:

1. Register/login/refresh under concurrency.
2. Pack opening with distinct idempotency keys; verify balance and card counts.
3. Game session start/complete under concurrency; verify single reward.
4. Quest claim and achievement unlock races.
5. PvP WebSocket match with two clients; verify round events and ELO.

`docs/DEPLOYMENT.md` describes the production stack used for these runs.
