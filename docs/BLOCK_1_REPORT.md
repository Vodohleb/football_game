# Блок 1 — дизайн-система и редизайн: отчёт

Дата: 2026-11-07
Статус: завершён (frontend), backend не изменялся

## 1. Что реализовано

1. **Новая палитра Football Arena 2.0**
   - Глубокий тёмно-синий фон (`#070b12`), графитовые поверхности.
   - Основной акцент — футбольный лайм (`#c8ff3d`, `#9be000`).
   - Вторичный акцент — электрический голубой (`#38d6ff`).
   - Золотой, фиолетовый, синий, красный, mint сохранены как семантические цвета редкостей.
   - Обновлены glow, focus-ring, градиенты, секционные подсветки и pitch-акценты.
2. **Единая типографика**
   - Manrope (display), Space Grotesk (score/цифры), Inter (текст).
   - Крупные OVR/метрики через `font-score` + `tabular-nums`.
3. **Навигация**
   - Добавлен отдельный раздел **Draft**.
   - Разделы приведены к названиям ТЗ: Игры, My Club, Draft, Магазин, PvP, Рейтинги.
   - Обновлены desktop top-nav, sidebar/drawer и мобильное меню.
4. **Единые компоненты**
   - `GameCard` — карточка игрового режима с обложкой, сложностью и CTA.
   - `PackCard` — карточка пака с артом, вероятностями, ценой и состоянием баланса.
   - `ProfileCard` — профиль игрока с уровнем, XP, лигой и метриками.
   - `RarityBadge`, `CurrencyDisplay`, `Notification`, `LoadingState`, `ConfirmationDialog`.
   - `PlayerCardMini`, `PlayerCardMedium`, `PlayerCardLarge` — официальные размеры карточек.
5. **Устранено дублирование**
   - Разметка паков вынесена из `ShopPage` в `PackCard`.
   - Разметка игровых карточек на главной заменена на `GameCard`.
   - Профильная полоса дашборда заменена на `ProfileCard`.
   - Бейдж редкости в `CardPreview` использует `RarityBadge`.
6. **Главная и дашборд**
   - Главная сохраняет кинематографичный hero, витрину карточек, режимы и CTA.
   - Дашборд сохраняет профиль, уровень, монеты, XP, сильнейшую карточку, коллекцию,
     ежедневные задания, награды, достижения, рекомендованные режимы и последние результаты.
   - Блок новостей/событий не добавлен: в backend отсутствует публичный events/news API.
7. **Анимации и адаптивность**
   - Сохранены Framer Motion-переходы, hover, появление карточек, модалки, результат игр.
   - `prefers-reduced-motion` и `data-effects="low"` продолжают отключать тяжёлые эффекты.
   - Сетки и навигация не меняют breakpoint-логику, горизонтальная прокрутка не добавлялась.

## 2. Изменённые файлы

### Стили и токены
- `front/src/styles/index.css`
- `front/src/constants/palette.ts`

### Новые компоненты
- `front/src/components/games/GameCard.tsx`
- `front/src/components/packs/PackCard.tsx`
- `front/src/components/profile/ProfileCard.tsx`
- `front/src/components/ui/CurrencyDisplay.tsx`
- `front/src/components/ui/RarityBadge.tsx`
- `front/src/components/ui/Notification.tsx`
- `front/src/components/ui/LoadingState.tsx`
- `front/src/components/ui/ConfirmationDialog.tsx`
- `front/src/components/cards/PlayerCardMini.tsx`
- `front/src/components/cards/PlayerCardMedium.tsx`
- `front/src/components/cards/PlayerCardLarge.tsx`

### Обновлённые компоненты и страницы
- `front/src/components/cards/PlayerCard.tsx` (экспорт типа props)
- `front/src/components/cards/CardPreview.tsx`
- `front/src/components/layout/AppTopNav.tsx`
- `front/src/components/layout/navItems.ts`
- `front/src/components/ui/Button.tsx`
- `front/src/app/router.tsx`
- `front/src/pages/HomePage.tsx`
- `front/src/pages/DashboardPage.tsx`
- `front/src/pages/ShopPage.tsx`
- точечно обновлены цвета в `AchievementsPage`, `CompetitionsPage`, `ProfilePage`,
  `QuestsPage`, `SquadPage`, `SoundToggle`, `PenaltyBoard`, `GameCoverArt`,
  `HintGame`, `AppLayout`, `penaltyDifficulty`.

### Документация
- `docs/TZ_2_0_ANALYSIS.md`
- `docs/BLOCK_1_REPORT.md`

### Тесты
- `front/tests/unit/commonComponents.test.tsx`

## 3. API / БД / миграции

Блок 1 не требует изменений backend:
- API не менялись.
- Таблицы не менялись.
- Миграции Alembic не добавлялись.
- Существующие данные и контракты сохранены.

## 4. Выполненные проверки

```bash
cd front
npm.cmd run typecheck   # OK
npm.cmd run test:run    # 8 файлов, 29 тестов — OK
npm.cmd run build       # OK
```

Backend-проверки не запускались, потому что backend в этом блоке не изменялся.

## 5. Обнаруженные ограничения

1. **Новости/события**: нет публичного API, поэтому блок на главной не добавлен.
   Нужен `GET /events` или аналогичный агрегатор (сезон, паки, daily draft, задания).
2. **Логотипы клубов/лиг**: в каталоге есть только названия, без logo_url. Визуальные
   эмблемы появятся в Блоке 2 вместе со справочниками `countries/clubs/leagues`.
3. **Редкости**: БД использует `world_class` и `legend`; UI-подписи Epic/Legendary
   будут введены в Блоке 2 через маппинг без изменения существующих данных.
4. **E2E Playwright** не запускались: интеграционные сценарии требуют поднятого backend.

## 6. Следующий блок

Блок 2 — карточки футболистов:
- канонические шаблоны `Common / Rare / Epic / Legendary / Icon / Special`;
- флаги стран, эмблемы клубов и лиг;
- уменьшение портрета и единый масштаб;
- три официальных размера;
- детальный просмотр и сравнение карточек;
- при необходимости — справочники стран/клубов/лиг и версии карточек на backend.
