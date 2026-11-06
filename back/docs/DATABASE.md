# Database

PostgreSQL 16, SQLAlchemy 2.0 async, Alembic.

## ER overview

```mermaid
erDiagram
    USERS ||--|| PROFILES : has
    USERS ||--|| WALLETS : owns
    USERS ||--o{ USER_SETTINGS : has
    USERS ||--o{ REFRESH_TOKENS : has
    USERS ||--o{ USER_CARDS : owns
    USERS ||--o{ SQUADS : owns
    USERS ||--o{ GAME_SESSIONS : plays
    USERS ||--o{ PACK_OPENINGS : opens
    USERS ||--o{ USER_QUESTS : receives
    USERS ||--o{ USER_ACHIEVEMENTS : unlocks
    USERS ||--o{ USER_RATINGS : has
    USERS ||--o{ RATING_HISTORY : history
    USERS ||--o{ PVPM_ROOM_MEMBERS : joins
    USERS ||--o{ PVPM_MATCH_PLAYERS : plays

    PLAYER_CATALOG ||--o{ PLAYER_CARDS : has
    PLAYER_CATALOG ||--o{ PLAYER_CAREER_ENTRIES : career
    PLAYER_CATALOG ||--o{ PLAYER_FACTS : facts
    PLAYER_CARDS ||--o{ USER_CARDS : instance
    SQUADS ||--o{ SQUAD_PLAYERS : contains
    USER_CARDS ||--o{ SQUAD_PLAYERS : assigned
    PACKS ||--o{ PACK_RARITY_PROBABILITIES : config
    PACKS ||--o{ PACK_OPENINGS : opened
    PACK_OPENINGS ||--o{ USER_CARDS : grants

    GAME_TYPES ||--o{ GAME_SESSIONS : defines
    GAME_TYPES ||--o{ GAME_QUESTIONS : questions
    GAME_SESSIONS ||--|| GAME_RESULTS : result
    GAME_TYPES ||--o{ USER_RATINGS : per_game
    PVPM_ROOMS ||--o{ PVPM_ROOM_MEMBERS : members
    PVPM_ROOMS ||--|| PVPM_MATCHES : match
    PVPM_MATCHES ||--o{ PVPM_MATCH_PLAYERS : players

    QUESTS ||--o{ USER_QUESTS : assigned
    ACHIEVEMENTS ||--o{ USER_ACHIEVEMENTS : definitions
    SEASONS ||--o{ RATING_HISTORY : season
```

## Important invariants

- `wallets.balance >= 0`; every change has a `wallet_transactions` row.
- Wallet mutation uses `SELECT ... FOR UPDATE`; repeated idempotency keys are
  rejected/replayed instead of applied twice.
- One active squad per user (`partial unique index WHERE is_active`).
- One active season (`partial unique index WHERE is_active`).
- `user_ratings`: one global row per user (`game_type_id IS NULL`) and one row
  per user/game (`game_type_id IS NOT NULL`), enforced by partial unique
  indexes.
- `user_cards` references a card with `ON DELETE RESTRICT`; deleting users
  cascades user-owned data.
- `pvp_rooms.code` and pack/player external codes are unique.
- `refresh_tokens`, `wallet_transactions`, `xp_awards`, `pack_openings`,
  `rating_history`, `user_quests`, `user_achievements` enforce idempotency /
  uniqueness where duplicates would be harmful.
- Packs require probabilities summing to exactly 100 in application logic and
  at most one guaranteed rarity.
- `game_sessions.status` is `STARTED|COMPLETED|EXPIRED`; completion and reward
  creation are atomic.
- Admin writes produce `audit_logs`; anti-cheat findings are only recorded.

## Migrations

- Location: `migrations/versions`.
- Generate: `alembic revision --autogenerate -m "..."`.
- Review every generated migration; simplify downgrades to `drop_table` where
  indexes/constraints are owned by the table.
- Required check: `upgrade → downgrade → upgrade` on a clean database.
- Never edit applied production migrations; add a new migration instead.

## Useful queries

```sql
-- wallets with anomalies (should be empty)
SELECT * FROM wallets WHERE balance < 0;

-- active squads per user (should be <= 1)
SELECT user_id, COUNT(*) FROM squads WHERE is_active GROUP BY user_id HAVING COUNT(*) > 1;

-- duplicate active seasons (should be empty)
SELECT COUNT(*) FROM seasons WHERE is_active;

-- unresolved anti-cheat findings
SELECT event_type, severity, COUNT(*) FROM anti_cheat_events
WHERE resolved = false GROUP BY event_type, severity;
```
