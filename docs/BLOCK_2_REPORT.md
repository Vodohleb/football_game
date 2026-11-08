# Блок 2 — карточки футболистов: отчёт

Дата: 2026-11-07
Статус: завершён (backend + frontend)

## 1. Что реализовано

1. **Канонические шаблоны редкостей**
   - `Common` — серебристая основа.
   - `Rare` — насыщенный синий.
   - `Special` — событийная фиолетово-голографическая версия.
   - `Epic` — фиолетовая основа (backend-код `world_class`).
   - `Legendary` — золотая премиальная основа (backend-код `legend`).
   - `Icon` — светлая золотая палитра.
   - Добавление нового шаблона = одна запись в `RARITY_STYLES`, без правки `PlayerCard`.
2. **Три официальных размера**
   - `PlayerCardMini` → `sm`.
   - `PlayerCardMedium` → `md`.
   - `PlayerCardLarge` → `lg`.
   - `xs` сохранён для компактных слотов Draft/состава.
3. **Идентичность карточки**
   - Флаг национальности (`CountryFlag`) с fallback на код/глобус.
   - Эмблема клуба (`EntityCrest`) с `logo_url` или инициалами.
   - Эмблема лиги (`EntityCrest kind="league"`).
   - Отображение на карточке, в `CardPreview` и на детальной странице.
4. **Фотографии**
   - Портрет уменьшен примерно на 18 % (`90 %` высоты, отступы `9 %` по бокам).
   - `object-contain object-bottom` — без растяжения и обрезки лица.
   - Мягкое радиальное освещение за игроком.
   - Fallback-портрет сохранён.
5. **Историческая привязка клуба/лиги**
   - На `player_cards` добавлены snapshot-поля: `club_name`, `league_name`,
     `nationality_name`, `nationality_code`, логотипы и короткие имена.
   - Добавлены FK `club_id`, `league_id`, `nationality_id`.
   - `card_version` и `release_date`.
   - `build_card_read` использует snapshot, если он есть, и откатывается к
     `player_catalog` только для старых строк.
   - Повторный seed не перезаписывает уже выпущенную идентичность карточки.
6. **Справочники**
   - Таблицы `countries`, `clubs`, `leagues`.
   - `GET`-ответы карточек теперь содержат `nationality_code`, `flag_url`,
     `club_short_name`, `league_short_name`, `club_logo_url`, `league_logo_url`,
     `special_name`, `card_version`, `release_date`.
7. **Детальный просмотр**
   - Флаг, клуб, лига, редкость, версия карточки, дата выпуска, дата получения,
     источник, статус, добавление в состав.
   - Специальное название версии (`special_name`).
8. **Сравнение карточек**
   - `GET /api/v1/cards/compare?card_a=<uuid>&card_b=<uuid>`.
   - Модальное окно сравнения на странице карточки: выбор карточки коллекции,
     два превью, разница OVR и дельта по PAC/SHO/PAS/DRI/DEF/PHY/OVR.
9. **Тесты**
   - Frontend: редкости, флаги, идентичность карточки, панель сравнения.
   - Backend: snapshot-история, compare endpoint, 404 для отсутствующей карточки.

## 2. Изменённые и новые файлы

### Backend
- `app/modules/catalog/__init__.py` (new)
- `app/modules/catalog/models.py` (new)
- `app/modules/catalog/countries.py` (new)
- `app/modules/cards/models.py`
- `app/modules/cards/schemas.py`
- `app/modules/cards/service.py`
- `app/modules/cards/router.py`
- `app/modules/games/minigames/common.py`
- `app/modules/admin/content.py`
- `app/modules/admin/schemas.py`
- `app/models.py`
- `app/modules/players/importers/__init__.py`
- `app/modules/players/importers/sync_service.py`
- `migrations/env.py`
- `migrations/versions/c2b2f0a1d4e5_card_versions_and_reference_catalog.py` (new)
- `scripts/seed_ea_players.py`
- `scripts/scrape_ea_players.py`
- `tests/factories.py`
- `tests/test_cards.py`

### Frontend
- `src/utils/rarity.ts`
- `src/utils/country.ts` (new)
- `src/components/players/CountryFlag.tsx` (new)
- `src/components/players/EntityCrest.tsx` (new)
- `src/components/cards/CardIdentityRow.tsx` (new)
- `src/components/cards/CardComparisonPanel.tsx` (new)
- `src/components/cards/PlayerCard.tsx`
- `src/components/cards/playerCardData.ts`
- `src/components/cards/CardPreview.tsx`
- `src/components/players/PlayerPortrait.tsx`
- `src/pages/CardDetailPage.tsx`
- `src/pages/HomePage.tsx`
- `src/services/cardService.ts`
- `src/types/api.ts`
- `tests/unit/PlayerCard.test.tsx`
- `tests/unit/commonComponents.test.tsx`
- `tests/unit/country.test.ts` (new)
- `tests/unit/CardComparisonPanel.test.tsx` (new)

## 3. API

Добавлено:
- `GET /api/v1/cards/compare?card_a=<uuid>&card_b=<uuid>` —
  `card_a`, `card_b`, `overall_delta`, `stat_deltas[]`.

Расширено без поломки контрактов:
- `GET /api/v1/cards`, `GET /api/v1/cards/{id}`,
  `GET /api/v1/users/me/cards`, паки, составы и мини-игры получают новые
  optional-поля карточки.

## 4. База данных и миграция

Миграция: `c2b2f0a1d4e5_card_versions_and_reference_catalog`
(предыдущая: `b7e4c1d92f30`).

- Созданы `countries`, `clubs`, `leagues`.
- В `player_cards` добавлены:
  `card_version`, `release_date`, `special_name`, `club_id`, `league_id`,
  `nationality_id`, `club_name`, `club_short_name`, `club_logo_url`,
  `league_name`, `league_short_name`, `league_logo_url`, `nationality_name`,
  `nationality_code`, `flag_url`, `photo_url`.
- Выполнен backfill snapshot-полей из `player_catalog` для существующих карточек.
- Индексы по FK и именам справочников.
- Downgrade удаляет только добавленные таблицы/колонки, не затрагивая
  пользовательские данные.

Применение:

```bash
docker compose up -d --build backend
docker exec football_game-backend-1 alembic upgrade head
docker exec football_game-backend-1 python -m scripts.seed_ea_players
```

Фактический результат на dev-БД:
- `countries = 105`
- `clubs = 339`
- `leagues = 52`
- `3000` карточек с `club_id` и `nationality_code`.

## 5. Проверки

Frontend:

```bash
cd front
npm.cmd run typecheck   # OK
npm.cmd run test:run    # 10 файлов, 34 теста — OK
npm.cmd run build       # OK
npm.cmd run e2e -- tests/e2e/responsive.spec.ts tests/e2e/console.spec.ts
# 3 passed: responsive 18 экранов + public, console без критических ошибок
```

Backend:

```bash
docker compose run --rm backend sh -c \
  "pip install -q -r requirements-dev.txt && \
   ruff check app tests scripts migrations && \
   mypy app && pytest -q"
# ruff: All checks passed
# mypy: Success: no issues found in 154 source files
# pytest: 178 passed
```

API smoke:

```text
GET /api/v1/cards?limit=2 -> club, league, nationality_code, card_version, release_date
GET /api/v1/cards/compare?... -> overall_delta и 7 строк сравнения
```

## 6. Ограничения и что осталось

1. **Флаги**: локальные изображения скачаны из публичных страниц EA FC 27
   (`media/flags`), 105/105 национальностей. Emoji остаётся только fallback.
2. **Эмблемы клубов/лиг**: локальные изображения скачаны для 339/339 клубов и
   47/52 лиг; для 5 редких лиг генерируется fallback-бейдж. Пайплайн:
   `scripts.fetch_card_assets`, подробности — `docs/CARD_ASSETS.md`.
3. **Сравнение**: список для выбора ограничен первыми 50 карточками коллекции
   по OVR. При необходимости добавляется поиск/пагинация в модальном окне.
4. **Новые версии при трансфере**: архитектура готова (snapshot + card_version),
   но автоматическое создание новой карточки при смене клуба должен выполнять
   импорт/админка, а не перезапись старой строки. Текущий seed это соблюдает.

## 7. Следующий блок

Блок 3 — Draft Challenge:
- 7 схем (`3-4-3`, `5-3-2` дополнительно);
- 11 раундов вместо 5;
- выбор капитана и серверный Chemistry;
- типы Classic / Daily / Challenge / Club / PvP;
- итоговые рейтинги линий, история и награды.
