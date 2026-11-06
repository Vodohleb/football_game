import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Copy,
  Filter,
  Layers,
  Search,
  Shield,
  ShoppingBag,
  Sparkles,
  Star,
} from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { CardPreview } from '@/components/cards/CardPreview';
import { PlayerCard } from '@/components/cards/PlayerCard';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input, Select } from '@/components/ui/Input';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton, SkeletonGrid } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { useDebouncedValue } from '@/hooks/useDebouncedValue';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { cardService } from '@/services/cardService';
import { playerService } from '@/services/playerService';
import { formatDate, formatNumber } from '@/utils/format';
import { RARITY_ORDER, RARITY_STYLES, rarityStyle } from '@/utils/rarity';
import type { UserCard } from '@/types/api';

export default function CollectionPage() {
  useDocumentTitle('Моя коллекция');
  const navigate = useNavigate();
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const debouncedSearch = useDebouncedValue(search, 350);
  const [rarity, setRarity] = useState('all');
  const [position, setPosition] = useState('');
  const [club, setClub] = useState('');
  const [minRating, setMinRating] = useState(0);
  const [sort, setSort] = useState('rating_desc');
  const [previewCard, setPreviewCard] = useState<UserCard | null>(null);

  const { data: positions } = useQuery({
    queryKey: ['players', 'positions'],
    queryFn: playerService.positions,
    staleTime: 5 * 60_000,
  });
  const { data: clubs } = useQuery({
    queryKey: ['players', 'clubs'],
    queryFn: playerService.clubs,
    staleTime: 5 * 60_000,
  });

  const summaryQuery = useQuery({
    queryKey: ['collection', 'summary'],
    queryFn: cardService.collectionSummary,
  });
  const summary = summaryQuery.data;

  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: [
      'collection',
      page,
      debouncedSearch,
      rarity,
      position,
      club,
      minRating,
      sort,
    ],
    queryFn: () =>
      cardService.collection({
        page,
        limit: 20,
        search: debouncedSearch || undefined,
        rarity: rarity === 'all' ? undefined : rarity,
        position: position || undefined,
        club: club || undefined,
        min_rating:
          minRating > 0 ? minRating : undefined,
        sort,
      }),
  });

  const cards = data?.data ?? [];
  const totalCards = summary?.total_cards ?? data?.meta?.total ?? 0;
  const bestCard = summary?.best_card;
  const filtersActive =
    Boolean(debouncedSearch) ||
    Boolean(position) ||
    Boolean(club) ||
    minRating > 0 ||
    rarity !== 'all';

  return (
    <div className="space-y-5">
      {/* Collection hero */}
      <section className="tunnel-banner noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-bg-primary/20" />
        <div className="pointer-events-none absolute -left-24 -top-24 h-72 w-72 rounded-full bg-purple/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/4 top-0 h-72 w-72 rounded-full bg-gold/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.25fr_0.75fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="purple" dot>
                Мой клуб
              </Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                Коллекция карточек
              </span>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              Твоя коллекция <span className="text-gradient">легенд</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Собирай карточки, дублируй редкости и ставь лучших игроков в
              основной состав. Фильтруй по позиции, редкости и рейтингу.
            </p>

            <div className="mt-6 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Layers className="h-4 w-4 text-purple" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(summary?.total_cards ?? totalCards)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Всего карточек
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Star className="h-4 w-4 text-gold" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(summary?.best_rating)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Лучший OVR
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Sparkles className="h-4 w-4 text-accent-primary" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(summary?.average_rating)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Средний OVR
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Copy className="h-4 w-4 text-blue" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(summary?.duplicate_cards)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Дубликаты
                </p>
              </div>
            </div>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/shop/packs">
                <Button size="lg" leftIcon={<ShoppingBag className="h-4 w-4" />}>
                  Открыть пак
                </Button>
              </Link>
              <Link to="/app/club/squad">
                <Button size="lg" variant="secondary" leftIcon={<Shield className="h-4 w-4" />}>
                  Мой состав
                </Button>
              </Link>
            </div>
          </div>

          <div className="relative mx-auto flex w-full max-w-xs flex-col items-center lg:mx-0">
            <div className="pointer-events-none absolute inset-x-8 top-6 h-56 rounded-full bg-gold/15 blur-3xl" />
            <div className="pointer-events-none absolute inset-0 radial-rays opacity-15" />
            <p className="relative mb-3 text-[10px] font-bold uppercase tracking-[0.22em] text-white/50">
              {bestCard ? 'Лучшая карточка' : 'Пока пусто'}
            </p>
            {bestCard ? (
              <>
                <motion.div
                  initial={{ opacity: 0, y: 20, rotate: -3 }}
                  animate={{ opacity: 1, y: 0, rotate: 0 }}
                  transition={{ duration: 0.55, ease: 'easeOut' }}
                  className="relative w-44 cursor-pointer sm:w-52"
                  onClick={() => setPreviewCard(bestCard)}
                >
                  <PlayerCard card={bestCard.card} size="sm" />
                </motion.div>
                <Link
                  to={`/app/club/cards/${bestCard.id}`}
                  className="relative mt-4 flex w-full items-center justify-between gap-2 rounded-2xl border border-white/10 bg-black/35 px-3 py-2 backdrop-blur transition-colors hover:border-white/25"
                >
                  <div className="min-w-0">
                    <p className="truncate text-xs font-bold text-white">
                      {bestCard.card.player_full_name}
                    </p>
                    <p className="text-[10px] text-white/50">
                      {bestCard.card.club} · {bestCard.card.position}
                    </p>
                  </div>
                  <ArrowRight className="h-4 w-4 shrink-0 text-accent-primary" />
                </Link>
              </>
            ) : (
              <div className="flex h-64 w-full flex-col items-center justify-center rounded-2xl border border-dashed border-white/15 bg-black/20 text-center">
                <Layers className="h-8 w-8 text-white/30" />
                <p className="mt-2 px-4 text-xs text-white/50">
                  Открой первый пак, чтобы здесь появилась лучшая карточка.
                </p>
              </div>
            )}
          </div>
        </div>

        {/* Rarity breakdown */}
        {summary && summary.total_cards > 0 && (
          <div className="relative border-t border-white/10 bg-black/20 px-5 py-4 sm:px-7">
            <div className="flex flex-wrap items-center gap-2.5">
              {RARITY_ORDER.map((item) => {
                const style = RARITY_STYLES[item];
                const count = summary.by_rarity[item] ?? 0;
                const percent =
                  summary.total_cards > 0
                    ? Math.round((count / summary.total_cards) * 100)
                    : 0;
                return (
                  <button
                    key={item}
                    type="button"
                    onClick={() => {
                      setRarity(item);
                      setPage(1);
                    }}
                    className="flex min-w-32 flex-1 items-center gap-2.5 rounded-xl border border-white/10 bg-white/[0.03] px-3 py-2 text-left transition-colors hover:border-white/20 hover:bg-white/[0.06]"
                  >
                    <span
                      className="h-8 w-1 rounded-full"
                      style={{ background: style.accent }}
                    />
                    <span className="min-w-0 flex-1">
                      <span className="flex items-center justify-between gap-2">
                        <span className="truncate text-[10px] font-bold uppercase tracking-wide text-white/65">
                          {style.label}
                        </span>
                        <span className="font-score text-xs font-bold text-white">
                          {count}
                        </span>
                      </span>
                      <span className="mt-1 block h-1 overflow-hidden rounded-full bg-white/10">
                        <span
                          className="block h-full rounded-full"
                          style={{
                            width: `${percent}%`,
                            background: style.accent,
                          }}
                        />
                      </span>
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        )}
      </section>

      {/* Filters */}
      <div className="premium-panel relative rounded-3xl p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <Input
            placeholder="Поиск по имени..."
            value={search}
            leftIcon={<Search className="h-4 w-4" />}
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
          />
          <Select
            options={[
              { value: '', label: 'Все позиции' },
              ...(positions ?? []).map((item) => ({
                value: item,
                label: item,
              })),
            ]}
            value={position}
            onChange={(event) => {
              setPosition(event.target.value);
              setPage(1);
            }}
            aria-label="Позиция"
          />
          <Select
            options={[
              { value: '', label: 'Все клубы' },
              ...(clubs ?? []).map((item) => ({
                value: item,
                label: item,
              })),
            ]}
            value={club}
            onChange={(event) => {
              setClub(event.target.value);
              setPage(1);
            }}
            aria-label="Клуб"
          />
          <Select
            options={[
              { value: '0', label: 'Любой рейтинг' },
              { value: '75', label: 'Рейтинг 75+' },
              { value: '80', label: 'Рейтинг 80+' },
              { value: '85', label: 'Рейтинг 85+' },
              { value: '90', label: 'Рейтинг 90+' },
            ]}
            value={String(minRating)}
            onChange={(event) => {
              setMinRating(Number(event.target.value));
              setPage(1);
            }}
            aria-label="Минимальный рейтинг"
          />
          <Select
            options={[
              { value: 'rating_desc', label: 'Сначала высокий OVR' },
              { value: 'rating_asc', label: 'Сначала низкий OVR' },
              { value: 'rarity_desc', label: 'Сначала редкие' },
              { value: 'rarity_asc', label: 'Сначала обычные' },
              { value: 'position_asc', label: 'По позиции' },
              { value: 'name_asc', label: 'По имени' },
              { value: 'acquired_desc', label: 'Сначала новые' },
            ]}
            value={sort}
            onChange={(event) => {
              setSort(event.target.value);
              setPage(1);
            }}
            aria-label="Сортировка"
          />
          <div className="flex items-center justify-between gap-2 rounded-xl border border-border bg-bg-secondary/60 px-3 py-2 text-xs text-text-secondary">
            <span className="flex items-center gap-1.5">
              <Filter className="h-4 w-4" />
              {data?.meta ? `${data.meta.total} карточек` : '—'}
            </span>
            {filtersActive && (
              <button
                type="button"
                onClick={() => {
                  setSearch('');
                  setPosition('');
                  setClub('');
                  setMinRating(0);
                  setRarity('all');
                  setPage(1);
                }}
                className="font-semibold text-accent-primary hover:underline"
              >
                Сбросить
              </button>
            )}
          </div>
        </div>

        <Tabs
          className="mt-4"
          scrollable
          items={[
            { value: 'all', label: 'Все' },
            ...RARITY_ORDER.map((item) => {
              const count = summary?.by_rarity[item] ?? 0;
              return {
                value: item,
                label: count > 0 ? `${rarityStyle(item).label} · ${count}` : rarityStyle(item).label,
              };
            }),
          ]}
          value={rarity}
          onChange={(value) => {
            setRarity(value);
            setPage(1);
          }}
        />
      </div>

      {summaryQuery.isLoading && !summary ? (
        <Skeleton className="h-24" />
      ) : null}

      {isLoading ? (
        <SkeletonGrid count={10} />
      ) : isError ? (
        <ErrorState error={error} onRetry={() => refetch()} />
      ) : cards.length === 0 ? (
        <EmptyState
          icon={<Layers className="h-6 w-6" />}
          title={filtersActive ? 'Ничего не найдено' : 'Коллекция пуста'}
          description={
            filtersActive
              ? 'Попробуйте изменить фильтры или сбросить поиск.'
              : 'Откройте первый пак или сыграйте в мини-игру, чтобы получить карточки.'
          }
          action={
            <Link to="/app/shop/packs">
              <Button>Перейти в магазин</Button>
            </Link>
          }
        />
      ) : (
        <>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
            {cards.map((userCard, index) => (
              <motion.div
                key={userCard.id}
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: Math.min(index * 0.025, 0.3) }}
                className="card-virtual"
              >
                <PlayerCard
                  card={userCard.card}
                  size="sm"
                  onClick={() => setPreviewCard(userCard)}
                  badge={
                    userCard.acquired_from ? (
                      <span className="rounded bg-black/25 px-1.5 py-0.5 text-[9px] uppercase tracking-wide text-white/60">
                        {userCard.acquired_from}
                      </span>
                    ) : undefined
                  }
                />
              </motion.div>
            ))}
          </div>
          <Pagination
            meta={data?.meta}
            onPageChange={(next) => {
              setPage(next);
              window.scrollTo({ top: 0, behavior: 'smooth' });
            }}
          />
        </>
      )}

      <CardPreview
        card={previewCard?.card ?? null}
        open={Boolean(previewCard)}
        onClose={() => setPreviewCard(null)}
        onOpenDetail={
          previewCard
            ? () => {
                const id = previewCard.id;
                setPreviewCard(null);
                navigate(`/app/club/cards/${id}`);
              }
            : undefined
        }
        acquiredFrom={previewCard?.acquired_from ?? null}
        acquiredAt={
          previewCard ? formatDate(previewCard.acquired_at) : null
        }
      />
    </div>
  );
}
