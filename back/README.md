# Football Gaming Platform — Backend

Backend игровой футбольной платформы по ТЗ `tz.md` (MVP v1.0).
Стек: Python 3.12, FastAPI, SQLAlchemy 2.0 (async), PostgreSQL 16, Redis 7, Alembic, Celery.

## Быстрый старт (Docker)

```bash
cp .env.example .env
docker compose up --build
```

После запуска:

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Liveness: http://localhost:8000/health
- Readiness (PostgreSQL + Redis): http://localhost:8000/health/ready
- Через Nginx: http://localhost/

## Реализованные модули

- `health` — liveness/readiness (PostgreSQL + Redis).
- `auth` — регистрация, логин, refresh-ротация, logout, подтверждение email,
  восстановление пароля, `GET /auth/me`.
- `users` — собственный профиль, редактирование username/display_name/avatar,
  публичный профиль без приватных полей, статистика по каждому режиму
  (solo: игры/лучший/средний счёт, PvP: W/L/D и рейтинг), настройки пользователя.
- `players` — каталог футболистов, фильтры, справочники, карьера и факты.
- `cards` — каталог карточек, фильтры, сортировка по OVR/редкости/позиции,
  детали с игроком, сравнение двух карточек (`GET /cards/compare`). Позиция
  карточки (`player_cards.position`) переопределяет позицию футболиста и
  учитывается в коллекции, составах и Draft. Карточка хранит исторический
  snapshot клуба/лиги/национальности, версию (`card_version`) и дату выпуска,
  поэтому трансфер футболиста не меняет ранее выпущенные карточки.
- `catalog` — справочники `countries`, `clubs`, `leagues` с кодами стран,
  короткими именами и полями `flag_url`/`logo_url` для UI. Изображения
  скачиваются локально скриптом `scripts.fetch_card_assets`: флаги и эмблемы
  клубов — из публичных страниц EA FC 27, логотипы лиг — из Wikimedia
  (`data/league_logos.json`). Для 5 редких лиг без логотипа генерируется
  fallback-бейдж. Манифест: `data/card_assets_manifest.json`.
- `collection` — `/users/me/cards`: фильтры, сортировка (`rating`, `name`,
  `rarity`, `position`, дата получения), экземпляры и дубликаты с проверкой
  владельца. При регистрации выдаются стартовые карточки
  (`STARTER_CARD_COUNT`).
- `economy` — баланс, история транзакций, XP/уровни. Все изменения кошелька идут
  через `SELECT FOR UPDATE`, идемпотентность по ключу, запрет отрицательного
  баланса. Формула уровня: `XP_LEVEL_COEFFICIENT * (level - 1) * (level + 2)`;
  настройки: `XP_LEVEL_COEFFICIENT`, `MAX_LEVEL`, `LEVEL_UP_REWARD_COINS`.
- `packs` — 8 категорий паков (Bronze/Silver/Gold/Rare Gold/Epic/Special/
  Legendary/Icon), вероятности редкостей, минимальная редкость (floor),
  гарантированная редкость, лимиты покупок (`daily`/`weekly`/`lifetime`),
  серверные правила Walkout (`walkout_min_rarity`/`walkout_min_overall`),
  фильтрация `special_names`, CSPRNG-выбор карточек, атомарное открытие
  (списание + выдача карточек + история в одной транзакции), идемпотентность по
  заголовку `Idempotency-Key`,
  история открытий.
- `squads` — CRUD составов, 5 формаций (`GET /formations`), назначение карточек
  по слотам, один активный состав, рейтинг как средний OVR заполненных слотов,
  проверки владения карточкой, позиции и дублей игроков.
- `games` — типы игр, сессии `start`/`complete`, серверный таймер, дневные
  лимиты, награды через `reward_service`, идемпотентное завершение и Celery-задача
  истечения сессий (каждые 60 секунд). `GET /games/history` отдаёт серверную
  историю solo/PvP матчей с пагинацией и фильтрами. Draft дополнительно отдаёт
  `GET /games/draft/config`, `GET /games/draft/challenges` и
  `GET /games/draft/history`.
- `mini-games` — Draft, Guess the Player, Penalty, Tiki-Taka-Toe, Higher/Lower,
  Mystery Player. Серверная логика и подсчёт очков, режимы (`classic`, `daily`,
  `normal`, `hard`, `endless`), единый `POST /games/sessions/{id}/action`.
  Draft поддерживает 5 режимов (`classic`, `daily`, `challenge`, `club`, `pvp`),
  7 формаций по 11 позиций, выбор капитана, серверный Chemistry, условия
  Challenge, сложность, анти-фарм наград и историю прохождений. Коэффициенты
  Chemistry/итоговой оценки/наград вынесены в
  `app/modules/games/minigames/draft_config.py`. Прямой `complete` для мини-игр
  заблокирован (`GAME_ACTIONS_REQUIRED`). Penalty поддерживает прогноз прыжка
  вратаря, серии и бонусы; Guess/Mystery — сложности, подсказки и штрафы;
  Higher/Lower — множитель за серию; Tiki-Taka-Toe — подсчёт линий сетки.

Действия мини-игр:

| Игра | action | payload |
| --- | --- | --- |
| Draft | `choose_captain` | `{"card_id": "..."}` |
| Draft | `pick` | `{"card_id": "..."}` |
| Guess the Player / Mystery Player | `reveal_hint`, `answer` | `{"answer": "..."}` |
| Penalty | `shoot` | `{"sector": 0..8}` |
| Tiki-Taka-Toe | `place` | `{"cell_id": 0..8, "player_id": "..."}` |
| Higher or Lower | `guess` | `{"choice": "higher"\|"lower"}` |

- `ratings` — ELO для матчей, отдельный рейтинг по игре и взвешенный глобальный
  рейтинг, история изменений и сезонный сброс. Лидерборды:
  `GET /leaderboard/global|game/{code}|weekly|season|me`, ответы кэшируются в
  Redis (`LEADERBOARD_CACHE_TTL_SECONDS`) и инвалидируются при обновлении
  рейтинга. Строки лидерборда содержат `user_id` и `avatar_url` для перехода
  в публичный профиль; профиль также доступен по username
  (`GET /users/by-username/{username}/profile|statistics`).
- `pvp` — быстрый матч через Redis-очередь (подбор по рейтингу ±200, отмена,
  статус), комнаты по коду, готовность и старт матча. В ответе Quick Match
  возвращаются username, UUID, рейтинг и аватар соперника. PvP Penalty и PvP
  Quiz считаются на сервере (5 раундов) с серверным таймером раунда
  (`PVP_ROUND_SECONDS`); при истечении раунд завершается автоматически
  (`POST /pvp/rooms/{room_id}/timeout` или WS-сообщение `timeout`), по
  завершении применяется ELO. WebSocket:
  `/api/v1/ws/pvp/{room_id}?token=<access_token>`; события `room_state`,
  `player_connected` (с `reconnected`), `player_disconnected`,
  `submission_received`, `state`, `round_result`, `match_finished`.
  Доступны `GET /pvp/matches/{match_id}` и `GET /pvp/matches/{match_id}/result`.
- `quests` — daily/weekly квесты: автоназначение на период, прогресс из игр,
  паков и PvP (`PLAY_GAME`, `SCORE_POINTS`, `OPEN_PACK`, `WIN_GAME`), claim с
  наградой ровно один раз, история. Сброс периода — `QUEST_RESET_HOUR_UTC`,
  просроченные назначения помечает Celery-задача `expire_user_quests`.
- `achievements` — определения достижений и событийная разблокировка по метрикам
  (`GAMES_PLAYED`, `PVP_WINS`, `SCORE_POINTS`, `PACKS_OPENED`). Награды
  выдаются ровно один раз, достижения отображаются в профиле и статистике.
- `admin` — RBAC (`admin`/`superadmin`), пользователи с фильтрами по роли и
  статусу, ручная корректировка экономики (`ADMIN_ADJUSTMENT`) и транзакции,
  аналитика, журнал матчей (`GET /admin/matches`), популярность игр
  (`GET /admin/analytics/games`), audit logs, anti-cheat события (только
  фиксация, без автоблокировки), управление игроками/карточками (включая
  позицию карточки)/паками/вопросами, загрузка изображений
  (`POST /admin/uploads`, раздача через `/media`), настройки, версии контента
  и daily login rewards.

## Демо-данные

Футболисты, клубы и карточки в сиде вымышленные (лицензионно чистые).

```bash
docker compose run --rm backend python -m scripts.seed_ea_players
docker compose run --rm backend python -m scripts.seed_players
docker compose run --rm backend python -m scripts.seed_packs
docker compose run --rm backend python -m scripts.seed_games
docker compose run --rm backend python -m scripts.seed_season
docker compose run --rm backend python -m scripts.seed_quests
docker compose run --rm backend python -m scripts.seed_achievements
```

Создание/повышение администратора:

```bash
docker compose run --rm \
  -e ADMIN_EMAIL=admin@example.com \
  -e ADMIN_USERNAME=admin \
  -e ADMIN_PASSWORD='ChangeMe123!' \
  backend python -m scripts.seed_admin
```

Скрипт идемпотентен: существующий пользователь получает роль `superadmin`,
пароль существующего пользователя не меняется.

Скрипты идемпотентны: повторный запуск не создаёт дубликаты.

## Production

```bash
cp .env.production.example .env.production
# заполнить SECRET_KEY, POSTGRES_PASSWORD, домены; EXPOSE_AUTH_TOKENS=false
docker compose --env-file .env.production -f docker-compose.prod.yml up -d --build
```

Production-стек: non-root backend, без reload, 4 Uvicorn workers, Nginx только
снаружи, без публикации PostgreSQL/Redis, JSON-логи, healthchecks, авто-миграции.

Документация:

- [Deployment, backup/restore, TLS](docs/DEPLOYMENT.md)
- [Database and invariants](docs/DATABASE.md)
- [Backend acceptance checklist](docs/ACCEPTANCE.md)
- [Load testing](docs/LOAD_TESTING.md)

Нагрузочный read-only smoke:

```bash
docker compose exec -e BASE_URL=http://backend:8000 backend python -m scripts.load_smoke
```

CI: `.github/workflows/backend.yml` (ruff, mypy, pytest с PostgreSQL/Redis).

## Тесты

```bash
docker compose run --rm backend pytest -q
docker compose run --rm backend ruff check app tests scripts
docker compose run --rm backend mypy app scripts
```

Тесты используют отдельную БД `football_game_test` и Redis DB 15; PostgreSQL и Redis
поднимаются автоматически через `depends_on`.

Email-сервис пока stub (логирует факт отправки); реальный SMTP/provider
подключается отдельно.

## Структура

```text
app/
├── main.py            # создание FastAPI-приложения
├── core/              # config, database, redis, security, logging, middleware
├── api/
│   ├── router.py      # подключение версий API
│   └── v1/            # endpoints версии v1
├── modules/           # feature-модули (router/service/schemas/models/repository)
├── services/          # сквозные доменные сервисы
├── websocket/         # менеджер и обработчики WS
├── workers/           # Celery app и задачи
└── utils/             # пагинация, время, валидаторы, CSPRNG
migrations/            # Alembic
tests/                 # Pytest
nginx/                 # reverse proxy + WebSocket upgrade
```

## Контракт API

Успешный ответ:

```json
{"success": true, "data": {}, "meta": null}
```

Ошибка:

```json
{"success": false, "error": {"code": "INSUFFICIENT_BALANCE", "message": "..."}}
```

Все endpoints версионируются префиксом `/api/v1`.

## Миграции

```bash
docker compose run --rm backend alembic revision --autogenerate -m "message"
docker compose run --rm backend alembic upgrade head
```
