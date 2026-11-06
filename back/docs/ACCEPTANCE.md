# Backend acceptance checklist

Status reflects the current MVP implementation. Partial items list the remaining
work explicitly.

- [x] 1. Registration, login, logout, email verification, password reset.
- [x] 2. JWT access tokens, refresh rotation, revocation, HttpOnly refresh cookie.
- [x] 3. Roles `user/admin/superadmin` and protected admin endpoints.
- [x] 4. Argon2id password hashing; tokens stored hashed; secrets from ENV.
- [x] 5. Login/forgot/global rate limits and request size limits.
- [x] 6. Own profile editing, settings, public profile without private fields,
  statistics and ratings.
- [x] 7. Player catalog and cards with filters, pagination, dictionaries,
  career/facts, import/seed.
- [x] 8. User collection, filters, ownership checks, duplicates.
- [x] 9. Wallet with row locks, no negative balance, idempotency, history.
- [x] 10. Packs: probabilities sum to 100, guaranteed rarity, atomic open,
  repeated key protection, history.
- [x] 11. Squads: formations, slots, ownership/position checks, one active squad,
  rating.
- [x] 12. Game engine: start/complete/expire, daily limits, server score caps,
  atomic rewards, idempotent completion.
- [x] 13. Six mini-games with server-side rules and action endpoint.
- [x] 14. ELO PvP ratings, weighted global rating, seasons, reset with history,
  leaderboards with Redis cache.
- [x] 15. PvP quick match/rooms/WebSocket events, server-side rounds, reconnect
  state, ELO application.
- [x] 16. Daily/weekly quests with assignment, progress events, single claim,
  history, expiry.
- [x] 17. Achievements with event-driven metrics, one-time rewards, profile
  display.
- [x] 18. Admin users/economy/content/settings/analytics/audit and anti-cheat
  event log.
- [x] 19. Alembic migrations pass `upgrade → downgrade → upgrade`; automated
  tests, ruff and mypy pass.
- [x] 20. Deployment, database, load-testing and backup/restore documentation;
  production compose and CI workflow.
- [x] 21. Security headers, trusted hosts, CORS, structured request logs and
  critical operation logs.

## Known MVP limitations

- Anti-cheat currently records fast game completions; it does not auto-block or
  cover every fraud vector.
- PvP has no per-round timeout/forfeit; disconnect is reported, reconnect state
  is supported.
- Admin 2FA is not implemented.
- Daily login rewards are manageable through admin API but are not yet granted
  automatically during login.
- Achievement evaluation is best-effort under concurrent requests; rewards use
  idempotency keys, but a rare uniqueness race can still surface as a conflict.
