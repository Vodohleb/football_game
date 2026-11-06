import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  CalendarDays,
  Coins,
  Layers3,
  Shield,
  Sparkles,
} from 'lucide-react';
import { Link, useParams } from 'react-router-dom';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { ErrorState } from '@/components/ui/ErrorState';
import { LoadingScreen } from '@/components/feedback/LoadingScreen';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { cardService } from '@/services/cardService';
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
        <Link to="/app/club/squad">
          <Button variant="secondary" size="sm" leftIcon={<Shield className="h-4 w-4" />}>
            В состав
          </Button>
        </Link>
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
          <div className="relative mt-5 flex items-center gap-2 text-[11px] text-white/55">
            <CalendarDays className="h-3.5 w-3.5" />
            Получена {formatDate(data.acquired_at)}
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
                  <Badge className={style.chip}>
                    <Sparkles className="h-3 w-3" />
                    {style.label}
                  </Badge>
                  <Badge variant="default">{card.card_name}</Badge>
                  {card.season && <Badge variant="info">Сезон {card.season}</Badge>}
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

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="info">Национальность</Badge>
              <p className="mt-2 text-sm font-semibold text-text-primary">
                {card.nationality}
              </p>
            </div>
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="purple">Клуб</Badge>
              <p className="mt-2 text-sm font-semibold text-text-primary">
                {card.club}
              </p>
            </div>
            <div className="premium-panel rounded-2xl p-4">
              <Badge variant="success">Источник</Badge>
              <p className="mt-2 text-sm font-semibold text-text-primary">
                {data.acquired_from ?? '—'}
              </p>
            </div>
          </div>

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
    </div>
  );
}
