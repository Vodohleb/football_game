import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  ArrowLeftRight,
  CalendarDays,
  Coins,
  History,
  Layers3,
  Ruler,
  Shield,
  Sparkles,
  Trophy,
} from 'lucide-react';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';

import { CardComparisonPanel } from '@/components/cards/CardComparisonPanel';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import { ErrorState } from '@/components/ui/ErrorState';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Select } from '@/components/ui/Input';
import { Modal } from '@/components/ui/Modal';
import { RarityBadge } from '@/components/ui/RarityBadge';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { cardService } from '@/services/cardService';
import { playerService } from '@/services/playerService';
import { formatDate } from '@/utils/format';
import { rarityStyle } from '@/utils/rarity';

const STATS = [
  { key: 'pace', label: 'PAC', title: 'Скорость' },
  { key: 'shooting', label: 'SHO', title: 'Удар' },
  { key: 'passing', label: 'PAS', title: 'Пас' },
  { key: 'dribbling', label: 'DRI', title: 'Дриблинг' },
  { key: 'defending', label: 'DEF', title: 'Защита' },
  { key: 'physical', label: 'PHY', title: 'Физика' },
] as const;

export default function CardDetailPage() {
  const { cardId = '' } = useParams();
  useDocumentTitle('Карточка игрока');
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['collection', 'item', cardId],
    queryFn: () => cardService.collectionItem(cardId),
    enabled: Boolean(cardId),
  });
  const playerQuery = useQuery({
    queryKey: ['players', data?.card.player_id],
    queryFn: () => playerService.detail(data!.card.player_id),
    enabled: Boolean(data?.card.player_id),
    staleTime: 5 * 60_000,
  });

  const [compareOpen, setCompareOpen] = useState(false);
  const [compareCardId, setCompareCardId] = useState('');
  const compareOptionsQuery = useQuery({
    queryKey: ['collection', 'compare-options'],
    queryFn: () => cardService.collection({ page: 1, limit: 50, sort: 'rating_desc' }),
    enabled: compareOpen,
    staleTime: 30_000,
  });
  const comparisonQuery = useQuery({
    queryKey: ['cards', 'compare', data?.card.id, compareCardId],
    queryFn: () => cardService.compare(data!.card.id, compareCardId),
    enabled: Boolean(compareOpen && compareCardId && data?.card.id),
  });

  if (isLoading) {
    return <LoadingScreen label="Загружаем карточку..." />;
  }

  if (isError || !data) {
    return (
      <ErrorState
        error={error ?? new Error('Карточка не найдена')}
        onRetry={() => refetch()}
      />
    );
  }

  const card = data.card;
  const style = rarityStyle(card.rarity);
  const player = playerQuery.data;
  const career = player?.career ?? [];
  const facts = player?.facts ?? [];
  const compareOptions = (compareOptionsQuery.data?.data ?? []).filter(
    (option) => option.id !== data.id,
  );
  const compareSelectOptions = [
    { value: '', label: 'Выберите карточку из коллекции' },
    ...Array.from(
      new Map(compareOptions.map((option) => [option.card.id, option])).values(),
    ).map((option) => ({
      value: option.card.id,
      label: `${option.card.player_name} · ${option.card.overall_rating} OVR · ${option.card.position}`,
    })),
  ];
  const comparison = comparisonQuery.data;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-3">
        <Link
          to="/app/club/collection"
          className="inline-flex items-center gap-2 text-sm text-text-secondary transition-colors hover:text-text-primary"
        >
          <ArrowLeft className="h-4 w-4" />
          Назад к коллекции
        </Link>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            leftIcon={<ArrowLeftRight className="h-4 w-4" />}
            onClick={() => setCompareOpen(true)}
          >
            Сравнить
          </Button>
          <Link to="/app/club/squad">
            <Button variant="secondary" size="sm" leftIcon={<Shield className="h-4 w-4" />}>
              В состав
            </Button>
          </Link>
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,400px)_1fr] xl:grid-cols-[minmax(0,460px)_1fr]">
        {/* Card showcase */}
        <div className="tunnel-banner noise-overlay relative flex min-h-[520px] flex-col items-center justify-center overflow-hidden rounded-[2rem] border border-white/10 p-6">
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-bg-primary/10 via-bg-primary/45 to-bg-primary/95" />
          <div className="pointer-events-none absolute inset-0 pack-rays opacity-15" />
          <div
            className="pointer-events-none absolute left-1/2 top-1/2 h-80 w-80 -translate-x-1/2 -translate-y-1/2 rounded-full blur-3xl"
            style={{ background: `${style.accent}30` }}
          />
          <p className="relative mb-4 text-[10px] font-bold uppercase tracking-[0.24em] text-white/50">
            {card.card_name}
          </p>
          <div className="relative w-64 sm:w-72">
            <PlayerCard card={card} size="lg" />
          </div>
          <div className="relative mt-5 flex flex-wrap items-center justify-center gap-x-4 gap-y-1 text-[11px] text-white/55">
            <span className="flex items-center gap-2">
              <CalendarDays className="h-3.5 w-3.5" />
              Получена {formatDate(data.acquired_at)}
            </span>
            {card.release_date && (
              <span className="flex items-center gap-2">
                <Layers3 className="h-3.5 w-3.5" />
                Выпущена {formatDate(card.release_date)}
              </span>
            )}
          </div>
        </div>

        {/* Card information */}
        <div className="space-y-4">
          <div className="premium-panel relative overflow-hidden rounded-[2rem] p-5 sm:p-6">
            <div
              className="pointer-events-none absolute -right-16 -top-20 h-64 w-64 rounded-full blur-3xl"
              style={{ background: `${style.accent}25` }}
            />
            <div className="relative flex flex-wrap items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <RarityBadge rarity={card.rarity} />
                  <Badge variant="default">{card.card_name}</Badge>
                  {card.special_name && <Badge variant="purple">{card.special_name}</Badge>}
                  {card.season && <Badge variant="info">Сезон {card.season}</Badge>}
                  <Badge variant="default">v{card.card_version ?? 1}</Badge>
                </div>
                <h1 className="mt-3 font-display text-3xl font-extrabold leading-tight text-text-primary sm:text-4xl">
                  {card.player_full_name}
                </h1>
                <p className="mt-2 text-sm text-text-secondary">
                  {card.nationality} · {card.club} · {card.league}
                </p>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span
                    className="inline-flex items-center gap-1.5 rounded-xl border px-2.5 py-1 text-xs font-bold"
                    style={{
                      borderColor: `${style.accent}55`,
                      background: `${style.accent}14`,
                      color: style.accent,
                    }}
                  >
                    <Layers3 className="h-3.5 w-3.5" />
                    {card.position}
                  </span>
                  <span className="inline-flex items-center gap-1.5 rounded-xl border border-border bg-bg-secondary px-2.5 py-1 text-xs font-semibold text-text-secondary">
                    <Coins className="h-3.5 w-3.5 text-gold" />
                    {card.is_active ? 'Активна' : 'Неактивна'}
                  </span>
                </div>
              </div>

              <div className="text-right">
                <p
                  className="font-score text-6xl font-bold leading-none"
                  style={{ color: style.accent }}
                >
                  {card.overall_rating}
                </p>
                <p className="mt-1 text-[10px] font-bold uppercase tracking-[0.22em] text-text-muted">
                  Overall
                </p>
              </div>
            </div>

            <div className="relative mt-6 grid gap-x-6 gap-y-3 sm:grid-cols-2">
              {STATS.map((stat) => {
                const value = card[stat.key];
                return (
                  <div key={stat.key}>
                    <div className="flex items-center justify-between text-xs">
                      <span className="flex items-center gap-2">
                        <span className="font-bold uppercase tracking-wide text-text-primary">
                          {stat.label}
                        </span>
                        <span className="text-text-muted">{stat.title}</span>
                      </span>
                      <span className="font-score text-sm font-bold text-text-primary">
                        {value}
                      </span>
                    </div>
                    <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/[0.06]">
                      <div
                        className="h-full rounded-full transition-[width] duration-700"
                        style={{
                          width: `${value}%`,
                          background: `linear-gradient(90deg, ${style.accent}88, ${style.accent})`,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="info">Национальность</Badge>
              <div className="mt-2 flex items-center gap-2">
                <CountryFlag
                  nationality={card.nationality}
                  code={card.nationality_code}
                  flagUrl={card.flag_url}
                  size="md"
                />
                <p className="min-w-0 truncate text-sm font-semibold text-text-primary">
                  {card.nationality}
                </p>
              </div>
            </div>
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="purple">Клуб</Badge>
              <div className="mt-2 flex items-center gap-2">
                <EntityCrest
                  kind="club"
                  name={card.club}
                  shortName={card.club_short_name}
                  logoUrl={card.club_logo_url}
                  size="md"
                />
                <p className="min-w-0 truncate text-sm font-semibold text-text-primary">
                  {card.club}
                </p>
              </div>
            </div>
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="success">Лига</Badge>
              <div className="mt-2 flex items-center gap-2">
                <EntityCrest
                  kind="league"
                  name={card.league}
                  shortName={card.league_short_name}
                  logoUrl={card.league_logo_url}
                  size="md"
                />
                <p className="min-w-0 truncate text-sm font-semibold text-text-primary">
                  {card.league}
                </p>
              </div>
            </div>
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="gold">Источник</Badge>
              <p className="mt-2 text-sm font-semibold text-text-primary">
                {data.acquired_from ?? '—'}
              </p>
            </div>
          </div>

          {player && (
            <div className="grid gap-3 sm:grid-cols-3">
              <div className="premium-panel rounded-2xl p-4">
                <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
                  <Ruler className="h-3.5 w-3.5" />
                  Рост
                </p>
                <p className="mt-2 text-sm font-semibold text-text-primary">
                  {player.height_cm ? `${player.height_cm} см` : '—'}
                </p>
              </div>
              <div className="premium-panel rounded-2xl p-4">
                <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
                  <Layers3 className="h-3.5 w-3.5" />
                  Рабочая нога
                </p>
                <p className="mt-2 text-sm font-semibold capitalize text-text-primary">
                  {player.preferred_foot ?? '—'}
                </p>
              </div>
              <div className="premium-panel rounded-2xl p-4">
                <p className="flex items-center gap-1.5 text-[10px] uppercase tracking-wide text-text-muted">
                  <Sparkles className="h-3.5 w-3.5" />
                  Версия атрибутов
                </p>
                <p className="mt-2 text-sm font-semibold text-text-primary">
                  v{player.attribute_version ?? 1}
                </p>
              </div>
            </div>
          )}

          {career.length > 0 && (
            <section className="premium-panel rounded-2xl p-5">
              <div className="flex items-center justify-between gap-2">
                <h2 className="flex items-center gap-2 text-sm font-bold text-text-primary">
                  <History className="h-4 w-4 text-accent-primary" />
                  История карьеры
                </h2>
                <span className="text-[10px] uppercase tracking-wide text-text-muted">
                  {player?.data_provider ?? 'catalog'}
                </span>
              </div>
              <ol className="mt-4 space-y-3.5">
                {career.map((entry, index) => {
                  const from = entry.start_date
                    ? new Date(entry.start_date).getFullYear()
                    : null;
                  const to = entry.end_date
                    ? new Date(entry.end_date).getFullYear()
                    : null;
                  return (
                    <li key={`${entry.team_name}-${index}`} className="relative flex gap-3">
                      <span className="mt-1.5 flex flex-col items-center">
                        <span
                          className="h-2.5 w-2.5 rounded-full"
                          style={{ background: style.accent }}
                        />
                        {index < career.length - 1 && (
                          <span className="mt-1 h-full w-px flex-1 bg-white/10" />
                        )}
                      </span>
                      <div className="min-w-0 flex-1 pb-1">
                        <p className="flex flex-wrap items-center gap-2 text-sm font-semibold text-text-primary">
                          {entry.team_name}
                          <span className="rounded bg-white/[0.05] px-1.5 py-0.5 text-[9px] font-bold uppercase tracking-wide text-text-muted">
                            {entry.team_type === 'national' ? 'Сборная' : 'Клуб'}
                          </span>
                        </p>
                        <p className="mt-0.5 text-[11px] text-text-muted">
                          {from ?? '—'} – {to ?? 'н.в.'}
                          {entry.league ? ` · ${entry.league}` : ''}
                          {entry.appearances != null
                            ? ` · ${entry.appearances} матчей`
                            : ''}
                          {entry.goals != null ? ` · ${entry.goals} голов` : ''}
                        </p>
                        {entry.trophies.length > 0 && (
                          <div className="mt-1.5 flex flex-wrap gap-1">
                            {entry.trophies.map((trophy) => (
                              <span
                                key={trophy}
                                className="inline-flex items-center gap-1 rounded-full border border-gold/25 bg-gold/10 px-2 py-0.5 text-[9px] font-semibold text-gold"
                              >
                                <Trophy className="h-2.5 w-2.5" />
                                {trophy}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ol>
            </section>
          )}

          {facts.length > 0 && (
            <section className="premium-panel rounded-2xl p-5">
              <h2 className="flex items-center gap-2 text-sm font-bold text-text-primary">
                <Sparkles className="h-4 w-4 text-gold" />
                Факты
              </h2>
              <ul className="mt-3 space-y-2">
                {facts.map((fact) => (
                  <li
                    key={fact.text}
                    className="rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2 text-xs text-text-secondary"
                  >
                    {fact.text}
                  </li>
                ))}
              </ul>
            </section>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-border bg-bg-card px-5 py-4">
            <p className="text-xs text-text-secondary">
              Карточка хранит собственный снимок характеристик и не меняется при
              обновлении базы футболистов.
            </p>
            <Link to="/app/club/squad">
              <Button size="sm" leftIcon={<Shield className="h-4 w-4" />}>
                Добавить в состав
              </Button>
            </Link>
          </div>
        </div>
      </div>

      <Modal
        open={compareOpen}
        onClose={() => setCompareOpen(false)}
        title="Сравнение карточек"
        description="Сравните текущую карточку с любой карточкой коллекции по каждой характеристике."
        size="lg"
      >
        <div className="space-y-4">
          <Select
            label="Карточка для сравнения"
            value={compareCardId}
            onChange={(event) => setCompareCardId(event.target.value)}
            options={compareSelectOptions}
          />
          {compareOptionsQuery.isLoading ? (
            <LoadingScreen label="Загружаем коллекцию..." />
          ) : !compareCardId ? (
            <p className="rounded-2xl border border-dashed border-border bg-bg-secondary/50 px-4 py-8 text-center text-sm text-text-secondary">
              Выберите карточку, чтобы увидеть сравнение по каждой характеристике.
            </p>
          ) : comparisonQuery.isLoading ? (
            <LoadingScreen label="Сравниваем карточки..." />
          ) : comparisonQuery.isError ? (
            <ErrorState
              error={comparisonQuery.error}
              onRetry={() => comparisonQuery.refetch()}
            />
          ) : comparison ? (
            <CardComparisonPanel comparison={comparison} />
          ) : null}
        </div>
      </Modal>
    </div>
  );
}
