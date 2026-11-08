# Блок 4 — Pack Opening: отчёт

Дата: 2026-11-08
Статус: завершён (backend + frontend)

## 1. Что реализовано

1. **Восемь категорий паков**
   - Bronze (`starter`), Silver, Gold, Rare Gold, Epic, Special, Legendary,
     Icon.
   - Для каждого пака заданы цена, количество карточек, минимальная редкость,
     вероятности, лимит покупки и правила Walkout.
2. **Открытие как игровое событие**
   - Этап 1: выбор пака с артом, ценой, содержимым, вероятностями, лимитом,
     минимальной редкостью и правилом Walkout.
   - Этап 2: активация — пак увеличивается, светится, появляются частицы и
     световые эффекты.
   - Этап 3: определение редкости с цветом и эффектом фактически выпавшей
     карточки.
   - Этап 4: последовательное раскрытие карточек. Для каждой карточки:
     закрытая карточка → дизайн и портрет → имя, OVR, позиция, флаг, клуб,
     лига и характеристики.
   - Этап 5: итоговый экран с карточками, редкостью, потраченными монетами,
     переходом в коллекцию и кнопкой «Использовать в составе».
3. **Эффекты редкости**
   - Common — простая анимация.
   - Rare — синее свечение.
   - Epic — фиолетовые частицы и усиленное раскрытие.
   - Legendary — золотые вспышки и световые лучи.
   - Icon — отдельный усиленный сценарий.
   - Special — собственные эффекты события.
4. **Walkout**
   - Серверные правила: `walkout_min_rarity` и `walkout_min_overall`.
   - Сервер фиксирует `walkout`, `walkout_card_id`, `walkout_reason`,
     `top_rarity` до начала анимации.
   - Отдельная заставка: силуэт → раскрытие страны и клуба → полная карточка.
   - Walkout нельзя включить через DevTools: клиент только читает флаг с сервера.
5. **Безопасность**
   - Вероятности рассчитывает backend.
   - Результат сохраняется на сервере до анимации.
   - Монеты списываются в транзакции с блокировкой кошелька.
   - Идемпотентность по `Idempotency-Key`; повторный запрос возвращает то же
     открытие и те же карточки.
   - Защита от двойного нажатия на клиенте и повторного списания на сервере.
   - Лимиты покупок (`daily`, `weekly`, `lifetime`).
   - История всех открытий.
6. **Минимальная редкость**
   - `min_rarity` гарантирует, что ни одна карточка в паке не будет ниже порога.
   - Для фильтруемых условий и спецверсий пул карточек ограничивается на сервере.
7. **Административная конфигурация**
   - В админке паков добавлены: категория, минимальная редкость, лимит и период,
     Walkout-редкость, Walkout-OVR, список спецверсий.
   - Исправлено обновление пака: `code` больше не отправляется в PATCH.
8. **Дополнительно**
   - Пропуск анимации.
   - Просмотр вероятностей.
   - История открытий.
   - Уведомления о редких выпадениях и Walkout.
   - Переход в коллекцию и состав.

## 2. Изменённые и новые файлы

### Backend
- `app/modules/packs/models.py` — категория, min rarity, special names, лимиты,
  walkout-правила, `result_meta`.
- `app/modules/packs/schemas.py` — новые поля Pack/Open/History.
- `app/modules/packs/service.py` — floor-редкость, лимиты, walkout, result_meta.
- `app/modules/packs/repository.py` — подсчёт открытий за период.
- `app/modules/admin/schemas.py` — поля конфигурации паков.
- `app/modules/admin/content.py` — чтение новых полей.
- `migrations/versions/d4c1a7b9e2f0_pack_categories_and_walkouts.py` (new).
- `scripts/seed_packs.py` — 8 категорий паков.
- `tests/factories.py` — параметры пака.
- `tests/test_packs.py` — floor, лимит, walkout, конфигурация.

### Frontend
- `src/types/api.ts` — типы Pack/PackOpening/PackOpenResult.
- `src/components/packs/PackCard.tsx` — категория, min rarity, лимит, walkout.
- `src/components/packs/PackCardReveal.tsx` (new) — поэтапное раскрытие карточки.
- `src/components/packs/PackWalkoutReveal.tsx` (new) — заставка Walkout.
- `src/pages/PackOpeningPage.tsx` — фазы sequence/walkout, эффекты, результат.
- `src/pages/admin/AdminPacksPage.tsx` — конфигурация новых полей.
- `tests/e2e/authenticated.spec.ts` — сценарий открытия с последовательностью.

## 3. API

Расширено без поломки контрактов:
- `GET /api/v1/packs`, `GET /api/v1/packs/{id}`:
  `category`, `min_rarity`, `special_names`, `purchase_limit_per_user`,
  `purchase_limit_period`, `walkout_min_rarity`, `walkout_min_overall`.
- `POST /api/v1/packs/{id}/open`:
  `pack_code`, `pack_category`, `min_rarity`, `walkout`, `walkout_card_id`,
  `walkout_reason`, `top_rarity`.
- `GET /api/v1/users/me/packs/history`:
  `walkout`, `top_rarity`.

Ошибки:
- `PACK_PURCHASE_LIMIT` (409) с `limit`, `period`, `used`.
- `PACK_UNAVAILABLE` (409) для невалидной конфигурации/пула.

## 4. База данных

Миграция: `d4c1a7b9e2f0_pack_categories_and_walkouts`
(предыдущая: `c2b2f0a1d4e5`).

Добавлено:
- `packs.category`, `packs.min_rarity`, `packs.special_names`,
  `packs.purchase_limit_per_user`, `packs.purchase_limit_period`,
  `packs.walkout_min_rarity`, `packs.walkout_min_overall`;
- `pack_openings.result_meta` (JSONB) — зафиксированный результат walkout;
- check constraint на период лимита;
- backfill категорий для `starter/gold/legend`.

Применение:

```bash
docker compose up -d --build backend
docker exec football_game-backend-1 alembic upgrade head
docker exec football_game-backend-1 python -m scripts.seed_packs
```

## 5. Проверки

Backend:

```bash
docker compose run --rm backend sh -c \
  "pip install -q -r requirements-dev.txt && \
   ruff check app tests scripts migrations && \
   mypy app && pytest -q"
# ruff: All checks passed
# mypy: Success: no issues found in 155 source files
# pytest: 189 passed
```

Frontend:

```bash
cd front
npm.cmd run typecheck   # OK
npm.cmd run test:run    # 11 файлов, 37 тестов — OK
npm.cmd run build       # OK
npm.cmd run e2e -- tests/e2e/authenticated.spec.ts
# 1 passed: открытие пака с новой последовательностью
npm.cmd run e2e -- tests/e2e/admin.spec.ts tests/e2e/responsive.spec.ts tests/e2e/console.spec.ts
# 5 passed
```

API smoke:
- 8 паков доступны с категориями и лимитами.
- `GET /packs` отдаёт `min_rarity`, `purchase_limit_*`, `walkout_*`.
- Открытие возвращает серверный `walkout` и `top_rarity`.

## 6. Ограничения

1. **Мультиоткрытие** (несколько паков одним действием) не добавлено — это
   опциональный пункт ТЗ. Сейчас есть повторное открытие по одному паку.
2. **Арт паков** остаётся процедурным (CSS/SVG) при отсутствии `image_url`;
   загрузка изображений поддерживается через админку и `ImageUploadField`.
3. **`special_names`** готов к фильтрации спецверсий, но в текущем каталоге нет
   заполненных `special_name`; поле можно заполнить через админку/импорт.
4. **Walkout** визуализируется клиентом по серверному флагу; сами правила
   (редкость/OVR) рассчитываются только backend.
5. **Лимиты покупок** считаются по завершённым открытиям, а не по попыткам.

## 7. Следующий блок

Блок 5 — мини-игры:
- единый цикл начало → правила → игра → результат → история;
- индивидуальный визуальный стиль каждой игры;
- Penalty: сложность уже есть — довести анимации, статистику и итоговый экран;
- серверные награды и повторный запуск.
