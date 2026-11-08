# Блок 3 — Draft Challenge: отчёт

Дата: 2026-11-07
Статус: завершён (backend + frontend)

## 1. Что реализовано

1. **Пять режимов Draft**
   - `Classic` — стандартный драфт.
   - `Daily` — одна завершённая попытка в сутки, отдельная логика наград.
   - `Challenge` — условия проверяются на backend.
   - `Club` — только карточки коллекции пользователя.
   - `PvP` — подготовка состава для будущего PvP-режима (результат сохраняется).
2. **Семь схем**
   - `4-3-3`, `4-4-2`, `4-2-3-1`, `3-5-2`, `4-1-2-1-2`, `3-4-3`, `5-3-2`.
   - Схема определяет 11 слотов и их позиции.
3. **Сложность**
   - `easy`, `medium`, `hard`.
   - Влияет на множитель наград; параметры отдаются через `/games/draft/config`.
4. **Капитан**
   - Перед первым выбором игрок получает трёх капитанов.
   - Бонусы: лидер нации, лидер лиги, лидер клуба, атакующий капитан,
     оборонительный капитан.
   - Капитана можно сменить только до первого выбранного футболиста.
5. **Chemistry**
   - Учитываются национальность, клуб, лига, совпадение позиции и бонус капитана.
   - Коэффициенты вынесены в `draft_config.py` и не дублируются на frontend.
   - Сервер возвращает `chemistry`, `chemistry_links` и `line_ratings`.
   - Связи имеют силу и цвет: зелёный / жёлтый / красный.
6. **Итоговая оценка**
   - Средний OVR, Chemistry, рейтинг атаки, полузащиты, защиты и вратаря.
   - Overall = `0.55 * OVR + 0.20 * Chemistry + 0.15 * Баланс линий + 0.10 * Позиции`.
   - Score = `overall_rating * 10` (максимум 1000), поэтому награда зависит не
     только от среднего OVR.
7. **Условия Challenge**
   - `premier_league`, `one_nation`, `under_85`, `budget`, `five_leagues`,
     `chemistry_70`.
   - Для фильтруемых условий (`league_only`, `max_rating`) backend ограничивает
     пул карточек ещё на этапе выдачи вариантов.
   - Итоговый чек-лист условий сохраняется в результате.
8. **Награды и анти-фарм**
   - Награда зависит от сложности, режима, выполнения условий и общего рейтинга.
   - Полные награды за первые 3 завершённых драфта в сутки; далее 30 % монет и
     0 XP.
   - Daily: одна завершённая попытка в сутки.
9. **История**
   - `GET /api/v1/games/draft/history` возвращает дату, режим, счёт, награды,
     состав, капитана, Chemistry, условия и множители наград.
10. **Интерфейс**
    - Выбор режима, сложности, схемы и условия Challenge.
    - Экран выбора капитана.
    - Футбольное поле с 11 слотами, карточками и SVG-линиями Chemistry.
    - Сайдбар: Chemistry, Overall, средний OVR, линии, капитан, условия, счёт.
    - Итоговый экран с оценками, капитаном, условиями и наградой.
    - История последних 5 драфтов на стартовом экране.
    - Адаптивная компоновка сохранена.

## 2. Основные изменённые файлы

### Backend
- `app/modules/squads/formations.py` — добавлены `3-4-3` и `5-3-2`.
- `app/modules/games/minigames/draft_config.py` (new) — коэффициенты Chemistry,
  формулы, сложности, капитаны, условия, анти-фарм.
- `app/modules/games/minigames/draft.py` — полностью переработан Draft.
- `app/modules/games/minigames/base.py` — hook `reward_multiplier`.
- `app/modules/games/service.py` — difficulty/challenge, лимит Daily, множители
  наград, публичная конфигурация Draft.
- `app/modules/games/schemas.py` — новые поля старта и схемы истории/условий.
- `app/modules/games/repository.py` — подсчёт завершённых результатов.
- `app/modules/games/history.py` — история Draft.
- `app/modules/games/router.py` — `/draft/config`, `/draft/challenges`,
  `/draft/history`.
- `tests/test_minigames.py` — сценарии Draft.
- `tests/test_squads.py` — 7 схем.

### Frontend
- `src/pages/DraftPage.tsx` — новый игровой поток.
- `src/components/games/draft/DraftPitch.tsx` (new) — поле и связи Chemistry.
- `src/components/games/draft/DraftSidebar.tsx` (new) — метрики Draft.
- `src/components/games/draft/DraftCaptainPicker.tsx` (new).
- `src/components/games/draft/DraftHistory.tsx` (new).
- `src/utils/draft.ts` (new) — раскладка слотов и цвета Chemistry.
- `src/types/api.ts` — типы Draft, конфигурации и истории.
- `src/services/gameService.ts` — новые endpoint-методы.
- `src/hooks/useMiniGame.ts` — difficulty/challenge и инвалидация истории.
- `src/constants/games.ts` — 5 режимов Draft.
- `tests/unit/draft.test.ts` (new).
- `tests/e2e/games.spec.ts` — сценарий с выбором капитана.

## 3. API

Добавлено:
- `GET /api/v1/games/draft/config` — режимы, сложности, бонусы капитанов,
  условия Challenge.
- `GET /api/v1/games/draft/challenges` — список условий.
- `GET /api/v1/games/draft/history?page=&limit=` — история прохождений.

Расширено:
- `POST /api/v1/games/draft/start` принимает `mode`, `formation`, `difficulty`,
  `challenge`.
- Состояние сессии содержит `captain_options`, `captain`, `captain_confirmed`,
  `chemistry`, `chemistry_links`, `line_ratings`, `overall_rating`, `conditions`.
- `result_data` содержит полный состав, капитана, условия и множители наград.

## 4. База данных

Новых миграций нет: состояние Draft хранится в существующем `game_sessions.state`
(JSONB), результат — в `game_results.result_data` (JSONB). Это сохраняет
совместимость и не требует изменения схемы.

## 5. Формулы и конфигурация

Файл: `back/app/modules/games/minigames/draft_config.py`.

- Chemistry: база 35 + до 65 баллов за позиции/национальность/клуб/лигу/капитана.
- Overall: 55 % средний OVR, 20 % Chemistry, 15 % баланс линий, 10 % позиции.
- Score: Overall × 10.
- Награды: сложность × режим × условия; после 3 драфтов в сутки — анти-фарм.
- Все коэффициенты меняются в одном файле без правок frontend.

## 6. Проверки

Backend:

```bash
docker compose run --rm backend sh -c \
  "pip install -q -r requirements-dev.txt && \
   ruff check app tests scripts migrations && \
   mypy app && pytest -q"
# ruff: All checks passed
# mypy: Success: no issues found in 155 source files
# pytest: 185 passed
```

Frontend:

```bash
cd front
npm.cmd run typecheck   # OK
npm.cmd run test:run    # 11 файлов, 37 тестов — OK
npm.cmd run build       # OK
npm.cmd run e2e -- tests/e2e/games.spec.ts
# 1 passed: Draft с выбором капитана + остальные мини-игры + состав + PvP
npm.cmd run e2e -- tests/e2e/responsive.spec.ts tests/e2e/console.spec.ts
# 3 passed
```

Сайт пересобран и доступен на `http://localhost/`; backend — `http://localhost:8000`,
health-check `ready`.

## 7. Ограничения

1. **PvP Draft** пока готовит и сохраняет состав, но не создаёт матч. Это
   задел под полноценный PvP-режим, как разрешено ТЗ.
2. **Club Draft** требует минимум 11 уникальных карточек в коллекции. Карточки,
   занятые в составах, не блокируются: Draft не изменяет `squads`.
3. **Daily Draft** ограничен по завершённым попыткам (1 в UTC-сутки), а не по
   стартам; незавершённая сессия не сгорает.
4. **Challenge `one_nation`** не ограничивает пул заранее (иначе нужно выбирать
   страну до драфта); условие проверяется по собранному составу на backend.
5. **Капитан** — отдельный бонус-слот, не занимает одно из 11 мест состава.

## 8. Следующий блок

Блок 4 — Pack Opening:
- категории паков;
- серверные правила walkout;
- экран выбора/активации/раскрытия/результата;
- история открытий и вероятности;
- защита от повторного открытия и начисления наград.
