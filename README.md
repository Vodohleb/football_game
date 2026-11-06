# Football Gaming Platform

MVP футбольной игровой веб-платформы по техническому заданию [`tz.md`](tz.md).
Frontend и backend объединены в один монорепозиторий.

## Структура

```text
football_game/
├── back/                 FastAPI backend, PostgreSQL, Redis, Celery
├── front/                React + TypeScript + Vite frontend
├── deploy/nginx.conf     Nginx для единого docker-compose
├── docker-compose.yml    Полный стек: backend + frontend + PostgreSQL + Redis
├── tz.md                 Техническое задание
└── .github/              CI backend
```

## Быстрый запуск всего стека

```bash
cp back/.env.example back/.env
docker compose up --build
```

- Приложение: http://localhost
- API: http://localhost/api/v1
- Swagger: http://localhost/api/v1/docs (напрямую: http://localhost:8000/docs при отдельном запуске backend)

## Раздельный запуск для разработки

Backend:

```bash
cd back
cp .env.example .env
docker compose up --build
```

Frontend:

```bash
cd front
npm ci
npm run dev
```

По умолчанию Vite проксирует `/api/v1` на `http://localhost:8000`.
Переменные окружения frontend описаны в [`front/.env.example`](front/.env.example).

## Проверки

Backend:

```bash
cd back
docker compose run --rm backend ruff check app tests
docker compose run --rm backend mypy app
docker compose run --rm backend pytest -q
```

Frontend:

```bash
cd front
npm run typecheck
npm run test:run
npm run build
```

## Реализованные блоки

- Auth, профили, кошельки, XP и уровни.
- База футболистов, карточки, коллекция и позиция карточки.
- Паки, вероятности, идемпотентное открытие.
- Составы, схемы и расчёт OVR.
- Шесть мини-игр: Draft (11 позиций + схема), Guess the Player, Penalty,
  Tiki-Taka-Toe, Higher or Lower, Mystery Player.
- Серверная история матчей и статистика по каждой игре.
- Экономика, транзакции, награды.
- ELO-рейтинг, глобальные/игровые/недельные/сезонные лидерборды.
- PvP: Quick Match, комнаты по коду, WebSocket, таймер раунда,
  информация о сопернике (рейтинг и аватар).
- Ежедневные квесты и достижения.
- Админ-панель: пользователи с фильтрами по роли/статусу, карточки,
  футболисты, паки, вопросы, экономика, журнал матчей, популярность игр,
  загрузка изображений, audit log.

## Документация

- [`back/README.md`](back/README.md) — модули, API, запуск и тесты backend.
- [`front/README.md`](front/README.md) — структура и экраны frontend.
- Swagger/OpenAPI доступен после запуска backend.
