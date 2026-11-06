import { useQuery } from '@tanstack/react-query';
import {
  Crown,
  Flame,
  Medal,
  TrendingDown,
  TrendingUp,
  Trophy,
} from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Pagination } from '@/components/ui/Pagination';
import { Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { GAME_META, GAME_ORDER } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { useMe } from '@/hooks/useMe';
import { ratingService } from '@/services/ratingService';
import { useAuthStore } from '@/stores/authStore';
import type { LeaderboardEntry, WeeklyLeaderboardEntry } from '@/types/api';
import { cn } from '@/utils/cn';
import { formatNumber, matchesLabel, seasonName } from '@/utils/format';
import { leagueForRating } from '@/utils/league';

type TabValue = 'global' | 'games' | 'weekly' | 'season';

type AnyEntry = LeaderboardEntry | WeeklyLeaderboardEntry;

function isWeekly(entry: AnyEntry): entry is WeeklyLeaderboardEntry {
  return 'rating_delta' in entry;
}

function entryScore(entry: AnyEntry): string {
  if (isWeekly(entry)) {
    return `${entry.rating_delta >= 0 ? '+' : ''}${entry.rating_delta}`;
  }
  return formatNumber(entry.rating);
}

function entryScoreClass(entry: AnyEntry): string {
  if (isWeekly(entry)) {
    return entry.rating_delta >= 0 ? 'text-accent-primary' : 'text-red';
  }
  return 'text-blue';
}

function entryMeta(entry: AnyEntry): string {
  if (isWeekly(entry)) {
    return `LVL ${entry.level} · ${matchesLabel(entry.matches)}`;
  }
  return `LVL ${entry.level} · ${entry.wins}W / ${entry.losses}L · ${Math.round(
    entry.win_rate,
  )}%`;
}

const PODIUM_STYLES = [
  {
    card: 'border-gold/40 bg-[radial-gradient(120%_120%_at_50%_0%,rgba(242,199,106,0.2),rgba(15,22,32,0.96))]',
    ring: 'border-gold/50 bg-gold/15 text-gold',
    label: 'Чемпион',
    icon: Crown,
  },
  {
    card: 'border-slate-300/25 bg-[radial-gradient(120%_120%_at_50%_0%,rgba(190,205,220,0.16),rgba(15,22,32,0.96))]',
    ring: 'border-slate-300/40 bg-slate-300/10 text-slate-200',
    label: 'Серебро',
    icon: Medal,
  },
  {
    card: 'border-orange-300/25 bg-[radial-gradient(120%_120%_at_50%_0%,rgba(207,154,99,0.16),rgba(15,22,32,0.96))]',
    ring: 'border-orange-300/40 bg-orange-300/10 text-orange-200',
    label: 'Бронза',
    icon: Medal,
  },
];

export default function LeaderboardPage() {
  useDocumentTitle('Таблица лидеров');
  const username = useAuthStore((state) => state.user?.username);
  const [tab, setTab] = useState<TabValue>('global');
  const [page, setPage] = useState(1);
  const [gameCode, setGameCode] = useState(GAME_ORDER[0]);

  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });
  const { data: me } = useMe();

  const globalQuery = useQuery({
    queryKey: ['leaderboard', 'global', page],
    queryFn: () => ratingService.global(page, 20),
    enabled: tab === 'global',
  });
  const seasonQuery = useQuery({
    queryKey: ['leaderboard', 'season', page],
    queryFn: () => ratingService.season(page, 20),
    enabled: tab === 'season',
  });
  const weeklyQuery = useQuery({
    queryKey: ['leaderboard', 'weekly', page],
    queryFn: () => ratingService.weekly(page, 20),
    enabled: tab === 'weekly',
  });
  const gameQuery = useQuery({
    queryKey: ['leaderboard', 'game', gameCode, page],
    queryFn: () => ratingService.game(gameCode, page, 20),
    enabled: tab === 'games',
  });

  const activeQuery =
    tab === 'global'
      ? globalQuery
      : tab === 'season'
        ? seasonQuery
        : tab === 'weekly'
          ? weeklyQuery
          : gameQuery;
  const entries = activeQuery.data?.data ?? [];
  const isLoading = activeQuery.isLoading;
  const isError = activeQuery.isError;
  const error = activeQuery.error;
  const refetch = activeQuery.refetch;
  const myLevel = me?.profile?.level ?? 1;
  const myUserId = me?.user.id;
  const profileLink = (userId: string) =>
    userId === myUserId ? '/app/profile' : `/app/users/${userId}`;
  const gameRating = myRating?.games.find(
    (game) => game.game_code === gameCode,
  );
  const selfVisible = entries.some(
    (entry) => 'username' in entry && entry.username === username,
  );
  const selfRank =
    tab === 'weekly'
      ? myRating?.weekly_rank
      : tab === 'games'
        ? gameRating?.rank
        : tab === 'season'
          ? myRating?.season_rank
          : myRating?.global_rank;
  const selfRating =
    tab === 'weekly'
      ? myRating?.weekly_delta ?? 0
      : tab === 'games'
        ? gameRating?.rating ?? null
        : myRating?.global_rating ?? null;
  const selfMatches =
    tab === 'games'
      ? gameRating?.matches_played ?? 0
      : myRating?.matches_played ?? 0;
  const selfWins =
    tab === 'games' ? gameRating?.wins ?? 0 : myRating?.wins ?? 0;
  const selfLosses =
    tab === 'games' ? gameRating?.losses ?? 0 : myRating?.losses ?? 0;
  const selfLeague = leagueForRating(
    typeof selfRating === 'number' ? selfRating : myRating?.global_rating,
  );
  const currentGameTitle =
    GAME_META[gameCode]?.title ?? gameCode.toUpperCase();

  const changeTab = (value: TabValue) => {
    setTab(value);
    setPage(1);
  };

  const renderRow = (entry: AnyEntry) => {
    const weekly = isWeekly(entry);
    const isMe = entry.username === username;
    return (
      <Link
        to={profileLink(entry.user_id)}
        key={`${entry.rank}-${entry.username}`}
        className={cn(
          'group grid items-center gap-2 rounded-2xl border px-3 py-3 transition-all hover:-translate-y-0.5 hover:border-white/20 hover:bg-bg-hover',
          weekly
            ? 'grid-cols-[36px_1fr_64px] sm:grid-cols-[48px_1fr_100px_110px]'
            : 'grid-cols-[36px_1fr_auto] sm:grid-cols-[48px_1fr_80px_90px_90px]',
          isMe
            ? 'border-accent-primary/40 bg-accent-primary/10'
            : 'border-border/80 bg-bg-card/70',
        )}
      >
        <span
          className={cn(
            'mx-auto flex h-8 w-8 items-center justify-center rounded-full text-xs font-extrabold',
            entry.rank === 1
              ? 'bg-gold/15 text-gold'
              : entry.rank <= 3
                ? 'bg-white/10 text-white'
                : 'bg-white/[0.04] text-text-muted',
          )}
        >
          {entry.rank}
        </span>
        <div className="flex min-w-0 items-center gap-2.5">
          <Avatar name={entry.username} src={entry.avatar_url} size="sm" />
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-text-primary">
              {entry.display_name ?? entry.username}
              {isMe && (
                <span className="ml-2 text-[10px] font-bold uppercase text-accent-primary">
                  Вы
                </span>
              )}
            </p>
            <p className="truncate text-[10px] text-text-muted">
              {entryMeta(entry)}
            </p>
          </div>
        </div>
        {weekly ? (
          <>
            <span className="hidden text-center text-xs text-text-secondary sm:block">
              {matchesLabel(entry.matches)}
            </span>
            <span
              className={cn(
                'flex items-center justify-end gap-1 font-score text-sm font-bold',
                entry.rating_delta >= 0 ? 'text-accent-primary' : 'text-red',
              )}
            >
              {entry.rating_delta >= 0 ? (
                <TrendingUp className="h-3.5 w-3.5" />
              ) : (
                <TrendingDown className="h-3.5 w-3.5" />
              )}
              {entry.rating_delta >= 0 ? '+' : ''}
              {entry.rating_delta}
            </span>
          </>
        ) : (
          <>
            <span className="hidden text-center text-xs text-text-secondary sm:block">
              {entry.wins}W / {entry.losses}L
            </span>
            <span className="hidden text-center text-xs text-text-secondary sm:block">
              {Math.round(entry.win_rate)}%
            </span>
            <span className="text-right font-score text-base font-extrabold text-blue">
              {formatNumber(entry.rating)}
            </span>
          </>
        )}
      </Link>
    );
  };

  return (
    <div className="space-y-5">
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-blue/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/4 top-0 h-64 w-64 rounded-full bg-gold/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.3fr_0.7fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="info" dot>
                Рейтинг
              </Badge>
              {myRating?.season && (
                <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                  {seasonName(myRating.season.name)}
                </span>
              )}
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              Таблица <span className="text-gradient">лидеров</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Общий рейтинг, результаты по режимам, недельный прирост и
              сезонная гонка. Поднимайся выше, побеждая в мини-играх и PvP.
            </p>

            <div className="mt-6 grid grid-cols-3 gap-2.5">
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Trophy className="h-4 w-4 text-blue" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(myRating?.global_rating)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Мой рейтинг
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Crown className="h-4 w-4 text-gold" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  #{myRating?.global_rank ?? '—'}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Позиция
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Flame className="h-4 w-4 text-purple" />
                <p
                  className={cn(
                    'mt-2 font-score text-lg font-bold',
                    (myRating?.weekly_delta ?? 0) >= 0
                      ? 'text-accent-primary'
                      : 'text-red',
                  )}
                >
                  {(myRating?.weekly_delta ?? 0) >= 0 ? '+' : ''}
                  {myRating?.weekly_delta ?? 0}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Weekly Δ
                </p>
              </div>
            </div>
          </div>

          <div className="premium-panel relative overflow-hidden rounded-3xl p-4">
            <div className="pointer-events-none absolute -right-8 -top-10 h-32 w-32 rounded-full bg-blue/15 blur-2xl" />
            <div className="relative flex items-center gap-3">
              <Avatar name={username ?? 'Player'} size="lg" />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-bold text-text-primary">
                  {me?.profile?.display_name ?? username ?? 'Игрок'}
                </p>
                <p className="text-[11px] text-text-muted">
                  LVL {myLevel} · {selfLeague.name}
                </p>
              </div>
              <Badge variant="info" dot>
                Вы
              </Badge>
            </div>
            <div className="relative mt-4 grid grid-cols-2 gap-2">
              <div className="rounded-xl border border-border bg-bg-secondary/70 px-3 py-2">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  {tab === 'weekly' ? 'Weekly Δ' : 'Рейтинг'}
                </p>
                <p className="mt-0.5 font-score text-lg font-bold text-blue">
                  {tab === 'weekly'
                    ? `${(selfRating ?? 0) >= 0 ? '+' : ''}${selfRating ?? 0}`
                    : formatNumber(selfRating)}
                </p>
              </div>
              <div className="rounded-xl border border-border bg-bg-secondary/70 px-3 py-2">
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  {tab === 'games' ? 'Режим' : 'Место'}
                </p>
                <p className="mt-0.5 truncate font-score text-lg font-bold text-gold">
                  {tab === 'games'
                    ? currentGameTitle
                    : `#${selfRank ?? '—'}`}
                </p>
              </div>
            </div>
            <div className="relative mt-2 flex items-center justify-between rounded-xl border border-border bg-bg-secondary/70 px-3 py-2 text-[11px] text-text-secondary">
              <span>{matchesLabel(selfMatches)}</span>
              <span>
                {selfWins}W / {selfLosses}L
              </span>
            </div>
          </div>
        </div>
      </section>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <Tabs
          items={[
            { value: 'global', label: 'Глобальный' },
            { value: 'games', label: 'Игры' },
            { value: 'weekly', label: 'Неделя' },
            { value: 'season', label: 'Сезон' },
          ]}
          value={tab}
          onChange={(value) => changeTab(value as TabValue)}
          scrollable
        />
        {tab === 'games' && (
          <Select
            className="sm:w-60"
            options={GAME_ORDER.map((code) => ({
              value: code,
              label: GAME_META[code]?.title ?? code,
            }))}
            value={gameCode}
            onChange={(event) => {
              setGameCode(event.target.value);
              setPage(1);
            }}
            aria-label="Игра"
          />
        )}
      </div>

      {myRating?.season && (
        <div className="premium-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl px-4 py-2.5 text-xs text-text-secondary">
          <span className="flex items-center gap-1.5">
            <Trophy className="h-3.5 w-3.5 text-gold" />
            {seasonName(myRating.season.name)}
          </span>
          <span>
            Позиция в сезоне:{' '}
            <span className="font-semibold text-text-primary">
              #{myRating.season_rank ?? '—'}
            </span>
          </span>
          <span>
            Матчи: {matchesLabel(myRating.matches_played)} · побед:{' '}
            {myRating.wins} · поражений: {myRating.losses}
          </span>
        </div>
      )}

      {!isLoading && !isError && entries.length > 0 && page === 1 && (
        <div className="grid gap-3 sm:grid-cols-3 sm:items-end">
          {entries.slice(0, 3).map((entry, index) => {
            const style = PODIUM_STYLES[index];
            const Icon = style.icon;
            return (
              <Link
                key={`${entry.rank}-${entry.username}`}
                to={profileLink(entry.user_id)}
                className={cn(
                  'group relative overflow-hidden rounded-3xl border p-4 transition-transform hover:-translate-y-1',
                  style.card,
                  index === 0 && 'sm:-mt-5',
                )}
              >
                <div className="pointer-events-none absolute -right-6 -top-8 h-24 w-24 rounded-full bg-white/5 blur-2xl" />
                <div className="relative flex items-center justify-between">
                  <span
                    className={cn(
                      'flex h-9 w-9 items-center justify-center rounded-full border',
                      style.ring,
                    )}
                  >
                    <Icon className="h-4.5 w-4.5" />
                  </span>
                  <span className="text-[9px] font-bold uppercase tracking-[0.2em] text-white/45">
                    {style.label}
                  </span>
                </div>
                <div className="relative mt-4 flex items-center gap-3">
                  <Avatar
                    name={entry.username}
                    src={entry.avatar_url}
                    size="lg"
                  />
                  <div className="min-w-0">
                    <p className="truncate text-sm font-bold text-white">
                      {entry.display_name ?? entry.username}
                    </p>
                    <p className="text-[10px] text-white/50">
                      {entryMeta(entry)}
                    </p>
                  </div>
                </div>
                <div className="relative mt-4 flex items-end justify-between">
                  <span className="text-[10px] uppercase tracking-wide text-white/45">
                    {tab === 'weekly' ? 'Weekly Δ' : 'Рейтинг'}
                  </span>
                  <span
                    className={cn(
                      'font-score text-2xl font-bold',
                      entryScoreClass(entry),
                    )}
                  >
                    {entryScore(entry)}
                  </span>
                </div>
              </Link>
            );
          })}
        </div>
      )}

      {!isLoading && !isError && myRating && username && !selfVisible && (
        <div className="premium-panel rounded-2xl border-accent-primary/40 p-3">
          <div className="mb-1.5 flex items-center justify-between">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent-primary">
              Ваша позиция
            </p>
            <Badge variant="success" dot>
              Вы
            </Badge>
          </div>
          <div className="grid grid-cols-[40px_1fr_auto] items-center gap-2">
            <span className="text-center font-score text-sm font-extrabold text-accent-primary">
              #{selfRank ?? '—'}
            </span>
            <div className="flex min-w-0 items-center gap-2.5">
              <Avatar name={username} size="sm" />
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-text-primary">
                  {username}
                </p>
                <p className="text-[10px] text-text-muted">
                  LVL {myLevel} · {selfLeague.name} ·{' '}
                  {matchesLabel(selfMatches)} · {selfWins}W / {selfLosses}L
                </p>
              </div>
            </div>
            <div className="text-right">
              {tab === 'weekly' ? (
                <span
                  className={cn(
                    'text-sm font-bold',
                    (selfRating ?? 0) >= 0
                      ? 'text-accent-primary'
                      : 'text-red',
                  )}
                >
                  {(selfRating ?? 0) >= 0 ? '+' : ''}
                  {selfRating ?? 0}
                </span>
              ) : (
                <span className="text-sm font-extrabold text-blue">
                  {formatNumber(selfRating)}
                </span>
              )}
              <p className="text-[10px] text-text-muted">
                {tab === 'weekly' ? 'weekly Δ' : 'rating'}
              </p>
            </div>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 8 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : isError ? (
        <ErrorState error={error} onRetry={() => refetch()} />
      ) : entries.length === 0 ? (
        <EmptyState
          icon={<Trophy className="h-6 w-6" />}
          title="Рейтинг пока пуст"
          description="Сыграйте PvP-матч или мини-игру, чтобы появиться в таблице."
        />
      ) : (
        <div className="space-y-2">
          <div
            className={cn(
              'hidden gap-2 px-3 pb-1 text-[10px] font-bold uppercase tracking-wide text-text-muted sm:grid',
              tab === 'weekly'
                ? 'grid-cols-[48px_1fr_100px_110px]'
                : 'grid-cols-[48px_1fr_80px_90px_90px]',
            )}
          >
            <span className="text-center">#</span>
            <span>Игрок</span>
            {tab === 'weekly' ? (
              <>
                <span className="text-center">Матчи</span>
                <span className="text-right">Weekly Δ</span>
              </>
            ) : (
              <>
                <span className="text-center">W/L</span>
                <span className="text-center">Win rate</span>
                <span className="text-right">Rating</span>
              </>
            )}
          </div>
          {entries.map(renderRow)}
          <Pagination meta={activeQuery.data?.meta} onPageChange={setPage} />
        </div>
      )}
    </div>
  );
}
