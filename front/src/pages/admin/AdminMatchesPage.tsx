import { useQuery } from '@tanstack/react-query';
import { Activity, Gamepad2, Swords, Trophy, Users } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Select } from '@/components/ui/Input';
import { PageHeader } from '@/components/ui/PageHeader';
import { Pagination } from '@/components/ui/Pagination';
import { Skeleton } from '@/components/ui/Skeleton';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { GAME_META, GAME_ORDER } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { adminService } from '@/services/adminService';
import { formatDateTime, formatNumber } from '@/utils/format';

const PVP_GAMES = ['pvp_penalty', 'pvp_quiz'];

export default function AdminMatchesPage() {
  useDocumentTitle('Администрирование: матчи');
  const [page, setPage] = useState(1);
  const [source, setSource] = useState('');
  const [gameCode, setGameCode] = useState('');
  const [status, setStatus] = useState('');

  const analyticsQuery = useQuery({
    queryKey: ['admin', 'analytics'],
    queryFn: adminService.analytics,
  });
  const popularityQuery = useQuery({
    queryKey: ['admin', 'analytics', 'games'],
    queryFn: adminService.gamePopularity,
  });
  const matchesQuery = useQuery({
    queryKey: [
      'admin',
      'matches',
      page,
      source,
      gameCode,
      status,
    ],
    queryFn: () =>
      adminService.matches({
        source: source || undefined,
        game_code: gameCode || undefined,
        status: status || undefined,
        page,
        limit: 20,
      }),
  });

  const analytics = analyticsQuery.data;
  const matches = matchesQuery.data?.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        eyebrow="Administration"
        title="Матчи и сессии"
        subtitle="Сводные показатели, популярность игр и журнал матчей."
      />

      <div className="grid gap-3 sm:grid-cols-3">
        <div className="rounded-2xl border border-border bg-bg-card p-4">
          <Gamepad2 className="h-5 w-5 text-accent-primary" />
          <p className="mt-2 font-display text-2xl font-extrabold text-text-primary">
            {formatNumber(analytics?.game_sessions_total ?? 0)}
          </p>
          <p className="text-[11px] text-text-muted">Всего сессий</p>
        </div>
        <div className="rounded-2xl border border-border bg-bg-card p-4">
          <Activity className="h-5 w-5 text-blue" />
          <p className="mt-2 font-display text-2xl font-extrabold text-text-primary">
            {formatNumber(analytics?.active_sessions ?? 0)}
          </p>
          <p className="text-[11px] text-text-muted">Активных сейчас</p>
        </div>
        <div className="rounded-2xl border border-border bg-bg-card p-4">
          <Swords className="h-5 w-5 text-purple" />
          <p className="mt-2 font-display text-2xl font-extrabold text-text-primary">
            {formatNumber(analytics?.pvp_matches_finished ?? 0)}
          </p>
          <p className="text-[11px] text-text-muted">Завершено PvP-матчей</p>
        </div>
      </div>

      <section className="rounded-2xl border border-border bg-bg-card p-5">
        <h2 className="flex items-center gap-2 text-sm font-bold text-text-primary">
          <Trophy className="h-4 w-4 text-gold" />
          Популярность игр
        </h2>
        {popularityQuery.isLoading ? (
          <Skeleton className="mt-3 h-40" />
        ) : popularityQuery.isError ? (
          <ErrorState
            error={popularityQuery.error}
            onRetry={() => popularityQuery.refetch()}
          />
        ) : (
          <div className="mt-3 space-y-2">
            {(popularityQuery.data ?? []).map((game) => (
              <div
                key={game.game_code}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-border bg-bg-secondary px-3 py-2.5"
              >
                <div className="min-w-0">
                  <p className="truncate text-sm font-semibold text-text-primary">
                    {game.game_name}
                  </p>
                  <p className="text-[10px] text-text-muted">
                    {game.sessions} сессий · {game.completed} завершено ·{' '}
                    {game.unique_players} игроков · PvP {game.pvp_matches}
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="info">
                    avg {game.average_score.toFixed(1)}
                  </Badge>
                  <Badge variant="success">
                    {formatNumber(game.popularity)}
                  </Badge>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="flex flex-col gap-3 rounded-2xl border border-border bg-bg-card p-4 lg:flex-row lg:items-center">
        <Select
          className="lg:w-40"
          options={[
            { value: '', label: 'Все источники' },
            { value: 'solo', label: 'Мини-игры' },
            { value: 'pvp', label: 'PvP' },
          ]}
          value={source}
          onChange={(event) => {
            setSource(event.target.value);
            setPage(1);
          }}
          aria-label="Источник матча"
        />
        <Select
          className="lg:w-56"
          options={[
            { value: '', label: 'Все игры' },
            ...GAME_ORDER.map((code) => ({
              value: code,
              label: GAME_META[code]?.title ?? code,
            })),
            ...PVP_GAMES.map((code) => ({
              value: code,
              label: GAME_META[code]?.title ?? code,
            })),
          ]}
          value={gameCode}
          onChange={(event) => {
            setGameCode(event.target.value);
            setPage(1);
          }}
          aria-label="Игра"
        />
        <Select
          className="lg:w-44"
          options={[
            { value: '', label: 'Все статусы' },
            { value: 'COMPLETED', label: 'COMPLETED' },
            { value: 'FINISHED', label: 'FINISHED' },
            { value: 'EXPIRED', label: 'EXPIRED' },
            { value: 'IN_PROGRESS', label: 'IN_PROGRESS' },
            { value: 'CANCELLED', label: 'CANCELLED' },
          ]}
          value={status}
          onChange={(event) => {
            setStatus(event.target.value);
            setPage(1);
          }}
          aria-label="Статус"
        />
        <Badge variant="info">{matchesQuery.data?.meta?.total ?? 0} матчей</Badge>
      </div>

      {matchesQuery.isLoading ? (
        <div className="space-y-2">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-16" />
          ))}
        </div>
      ) : matchesQuery.isError ? (
        <ErrorState
          error={matchesQuery.error}
          onRetry={() => matchesQuery.refetch()}
        />
      ) : matches.length === 0 ? (
        <EmptyState
          icon={<Swords className="h-6 w-6" />}
          title="Матчей не найдено"
          description="Измените фильтры или дождитесь первых завершённых игр."
          action={
            <Link to="/admin">
              <Button variant="secondary">Dashboard</Button>
            </Link>
          }
        />
      ) : (
        <div className="space-y-1.5">
          {matches.map((match) => (
            <div
              key={`${match.source}-${match.id}`}
              className="rounded-xl border border-border bg-bg-card px-4 py-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant={match.source === 'pvp' ? 'info' : 'default'}>
                    {match.source === 'pvp' ? 'PvP' : 'Solo'}
                  </Badge>
                  <p className="text-sm font-semibold text-text-primary">
                    {match.game_name}
                  </p>
                  <Badge
                    variant={
                      match.status === 'FINISHED' ||
                      match.status === 'COMPLETED'
                        ? 'success'
                        : 'warning'
                    }
                  >
                    {match.status}
                  </Badge>
                </div>
                <p className="text-[11px] text-text-muted">
                  {formatDateTime(match.finished_at ?? match.started_at)}
                </p>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs">
                <Users className="h-3.5 w-3.5 text-text-muted" />
                {match.participants.map((participant) => (
                  <span
                    key={participant.user_id}
                    className="rounded-lg border border-border bg-bg-secondary px-2 py-1"
                  >
                    <Link
                      to={`/app/users/${participant.user_id}`}
                      className="font-semibold text-text-primary hover:text-accent-primary"
                    >
                      {participant.username}
                    </Link>
                    <span className="ml-1.5 text-text-muted">
                      {formatNumber(participant.score)}
                      {participant.result ? ` · ${participant.result}` : ''}
                      {participant.rating_delta !== null
                        ? ` · ELO ${
                            participant.rating_delta >= 0 ? '+' : ''
                          }${participant.rating_delta}`
                        : ''}
                    </span>
                  </span>
                ))}
                {match.winner_username && (
                  <Badge variant="gold">
                    Победитель: {match.winner_username}
                  </Badge>
                )}
              </div>
            </div>
          ))}
          <Pagination
            meta={matchesQuery.data?.meta}
            onPageChange={setPage}
          />
        </div>
      )}
    </div>
  );
}
