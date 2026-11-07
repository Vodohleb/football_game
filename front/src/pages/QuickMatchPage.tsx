import { useMutation, useQuery } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Clock3,
  Crosshair,
  Radio,
  Search,
  Sparkles,
  Swords,
  Trophy,
  Users,
  X,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { GameIcon } from '@/components/games/GameIcon';
import { RatingBadge } from '@/components/economy/RatingBadge';
import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PVP_GAMES } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { pvpService } from '@/services/pvpService';
import { ratingService } from '@/services/ratingService';
import { notify } from '@/stores/notificationStore';
import { usePvpStore } from '@/stores/pvpStore';
import { errorMessage } from '@/utils/errors';
import { formatNumber } from '@/utils/format';
import { leagueForRating } from '@/utils/league';

type Phase = 'idle' | 'searching' | 'matched';

const MODE_COPY: Record<string, { desc: string; accent: string }> = {
  pvp_penalty: { desc: '5 раундов пенальти', accent: '#ff6d79' },
  pvp_quiz: { desc: '5 вопросов викторины', accent: '#5ba7ff' },
};

export default function QuickMatchPage() {
  useDocumentTitle('Quick Match');
  const navigate = useNavigate();
  const setLastRoom = usePvpStore((state) => state.setLastRoom);
  const [gameCode, setGameCode] = useState('pvp_penalty');
  const [phase, setPhase] = useState<Phase>('idle');
  const [opponent, setOpponent] = useState<{
    username: string | null;
    rating: number | null;
    avatarUrl: string | null;
  } | null>(null);

  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });

  const startMutation = useMutation({
    mutationFn: () => pvpService.quickMatch(gameCode),
    onSuccess: (data) => {
      if (data.matched && data.room_id) {
        setPhase('matched');
        setOpponent({
          username: data.opponent_username,
          rating: data.opponent_rating,
          avatarUrl: data.opponent_avatar_url,
        });
        setLastRoom(data.room_id, gameCode);
        notify.success(
          'Соперник найден!',
          data.opponent_username
            ? `${data.opponent_username}${
                data.opponent_rating
                  ? ` · рейтинг ${data.opponent_rating}`
                  : ''
              }`
            : undefined,
        );
        navigate(`/app/competitions/rooms/${data.room_id}`);
      } else {
        setPhase('searching');
      }
    },
    onError: (error) => {
      setPhase('idle');
      notify.error('Не удалось начать поиск', errorMessage(error));
    },
  });

  const statusQuery = useQuery({
    queryKey: ['pvp', 'quick-match', gameCode],
    queryFn: () => pvpService.quickMatchStatus(gameCode),
    enabled: phase === 'searching',
    refetchInterval: 2000,
  });

  useEffect(() => {
    const data = statusQuery.data;
    if (phase === 'searching' && data?.matched && data.room_id) {
      setPhase('matched');
      setOpponent({
        username: data.opponent_username,
        rating: data.opponent_rating,
        avatarUrl: data.opponent_avatar_url,
      });
      setLastRoom(data.room_id, gameCode);
      notify.success(
        'Соперник найден!',
        data.opponent_username
          ? `${data.opponent_username}${
              data.opponent_rating
                ? ` · рейтинг ${data.opponent_rating}`
                : ''
            }`
          : undefined,
      );
      navigate(`/app/competitions/rooms/${data.room_id}`);
    }
  }, [statusQuery.data, phase, gameCode, navigate, setLastRoom]);

  const cancelMutation = useMutation({
    mutationFn: () => pvpService.cancelQuickMatch(gameCode),
    onSuccess: () => {
      setPhase('idle');
      notify.info('Поиск отменён');
    },
    onError: (error) =>
      notify.error('Не удалось отменить поиск', errorMessage(error)),
  });

  const status = statusQuery.data;
  const winRate =
    myRating && myRating.matches_played > 0
      ? Math.round((myRating.wins / myRating.matches_played) * 100)
      : 0;
  const league = leagueForRating(myRating?.global_rating);

  return (
    <div className="space-y-5">
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-blue/15 blur-3xl animate-spotlight" />
        <div className="relative flex flex-col gap-5 p-5 sm:p-7 lg:flex-row lg:items-center lg:justify-between lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="info" dot>
                Quick Match
              </Badge>
              <Badge className={league.className}>{league.name}</Badge>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl">
              Быстрый <span className="text-gradient">поиск</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary">
              Подберём соперника с близким рейтингом и автоматически создадим
              комнату. Отменить поиск можно в любой момент.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <RatingBadge
              rating={myRating?.global_rating}
              rank={myRating?.global_rank}
            />
            <Link to="/app/competitions/rooms">
              <Button variant="secondary" leftIcon={<Users className="h-4 w-4" />}>
                Играть с другом
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-5 lg:grid-cols-[1fr_360px]">
        <div className="hero-stadium noise-overlay relative flex min-h-[460px] flex-col items-center justify-center overflow-hidden rounded-[2rem] border border-white/10 p-6 text-center">
          <div className="pointer-events-none absolute inset-0 bg-gradient-to-b from-bg-primary/50 via-bg-primary/70 to-bg-primary/95" />
          <div className="pointer-events-none absolute inset-0 pack-rays opacity-10" />
          <div className="pointer-events-none absolute left-1/2 top-1/2 h-80 w-80 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent-primary/10 blur-3xl" />

          <AnimatePresence mode="wait">
            {phase === 'searching' ? (
              <motion.div
                key="searching"
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.9 }}
                className="relative flex flex-col items-center"
              >
                <div className="relative flex h-36 w-36 items-center justify-center">
                  <span className="absolute inset-0 rounded-full border border-accent-primary/30 animate-ping" />
                  <span className="absolute inset-4 rounded-full border border-accent-primary/20" />
                  <span className="absolute inset-8 rounded-full border border-accent-primary/15" />
                  <div className="relative flex h-24 w-24 items-center justify-center rounded-full border border-accent-primary/40 bg-accent-primary/15 text-accent-primary">
                    <Search className="h-10 w-10" />
                  </div>
                </div>
                <h2 className="mt-6 font-display text-2xl font-extrabold text-white">
                  Ищем соперника...
                </h2>
                <p className="mt-2 max-w-sm text-sm text-text-secondary">
                  {status?.queue_position
                    ? `Позиция в очереди: ${status.queue_position}`
                    : 'Подбираем игрока с близким рейтингом'}
                </p>
                <div className="mt-3 flex flex-wrap items-center justify-center gap-3 text-xs text-text-muted">
                  <span className="flex items-center gap-1.5">
                    <Radio className="h-3.5 w-3.5 animate-pulse text-accent-primary" />
                    {status?.waiting_seconds
                      ? `${status.waiting_seconds} сек`
                      : 'Ожидание...'}
                  </span>
                  <span className="flex items-center gap-1.5">
                    <Crosshair className="h-3.5 w-3.5 text-blue" />
                    {PVP_GAMES.find((game) => game.value === gameCode)?.label}
                  </span>
                </div>
                <Button
                  className="mt-6"
                  variant="danger"
                  onClick={() => cancelMutation.mutate()}
                  loading={cancelMutation.isPending}
                  leftIcon={<X className="h-4 w-4" />}
                >
                  Отменить поиск
                </Button>
              </motion.div>
            ) : phase === 'matched' ? (
              <motion.div
                key="matched"
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                className="relative flex flex-col items-center"
              >
                <div className="flex items-center gap-4">
                  <div className="flex h-20 w-20 items-center justify-center rounded-full border border-blue/40 bg-blue/10 text-blue animate-pulse-ring">
                    <Swords className="h-8 w-8" />
                  </div>
                  <Avatar
                    name={opponent?.username ?? 'Opponent'}
                    src={opponent?.avatarUrl}
                    size="xl"
                  />
                </div>
                <h2 className="mt-6 font-display text-2xl font-extrabold text-white">
                  Соперник найден!
                </h2>
                {opponent?.username && (
                  <div className="mt-4 rounded-2xl border border-white/10 bg-black/30 px-4 py-3 backdrop-blur">
                    <p className="text-sm font-semibold text-white">
                      {opponent.username}
                    </p>
                    <p className="text-[11px] text-white/55">
                      {opponent.rating
                        ? `Рейтинг ${opponent.rating}`
                        : 'Рейтинг пока не рассчитан'}
                    </p>
                  </div>
                )}
                <p className="mt-3 text-sm text-text-secondary">
                  Переходим в комнату матча...
                </p>
              </motion.div>
            ) : (
              <motion.div
                key="idle"
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="relative flex flex-col items-center"
              >
                <div className="relative flex h-28 w-28 items-center justify-center rounded-[2rem] border border-accent-primary/25 bg-accent-primary/10 text-accent-primary">
                  <div className="pointer-events-none absolute inset-0 rounded-[2rem] animate-pulse-ring" />
                  <Swords className="h-12 w-12" />
                </div>
                <h2 className="mt-6 font-display text-2xl font-extrabold text-white">
                  Готовы к матчу?
                </h2>
                <p className="mt-2 max-w-sm text-sm text-text-secondary">
                  Выберите режим и нажмите «Найти соперника». Мы подберём
                  игрока с близким рейтингом.
                </p>
                <Button
                  size="lg"
                  className="mt-6"
                  loading={startMutation.isPending}
                  onClick={() => startMutation.mutate()}
                  leftIcon={<Search className="h-4 w-4" />}
                >
                  Найти соперника
                </Button>
                <p className="mt-3 flex items-center gap-1.5 text-[11px] text-white/45">
                  <Clock3 className="h-3 w-3" />
                  Среднее ожидание — несколько секунд
                </p>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        <div className="space-y-4">
          <div className="premium-panel rounded-3xl p-5">
            <div className="mb-3 flex items-center justify-between">
              <p className="text-sm font-bold text-text-primary">Режим</p>
              <Badge variant="info">PvP 1×1</Badge>
            </div>
            <div className="space-y-2">
              {PVP_GAMES.map((game) => {
                const copy = MODE_COPY[game.value] ?? MODE_COPY.pvp_penalty;
                const selected = gameCode === game.value;
                return (
                  <button
                    key={game.value}
                    type="button"
                    disabled={phase === 'searching'}
                    onClick={() => setGameCode(game.value)}
                    className={`group relative flex w-full items-center gap-3 overflow-hidden rounded-2xl border px-3 py-3 text-left transition-all ${
                      selected
                        ? 'border-accent-primary/40 bg-accent-primary/10'
                        : 'border-border bg-bg-secondary hover:border-white/20'
                    }`}
                  >
                    <span
                      className="pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full blur-2xl"
                      style={{
                        background: copy.accent,
                        opacity: selected ? 0.2 : 0.06,
                      }}
                    />
                    <GameIcon code={game.value} size="md" />
                    <span className="relative min-w-0 flex-1">
                      <span className="block text-sm font-bold text-text-primary">
                        {game.label}
                      </span>
                      <span className="block text-[11px] text-text-muted">
                        {copy.desc}
                      </span>
                    </span>
                    {selected && <Badge variant="success">Выбрано</Badge>}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="premium-panel rounded-3xl p-5">
            <div className="flex items-center justify-between">
              <p className="text-sm font-bold text-text-primary">
                Ваш рейтинг
              </p>
              <Sparkles className="h-4 w-4 text-gold" />
            </div>
            <div className="mt-3 flex items-end justify-between">
              <p className="font-score text-3xl font-bold text-text-primary">
                {formatNumber(myRating?.global_rating)}
              </p>
              <span className="text-xs text-text-muted">
                #{myRating?.global_rank ?? '—'}
              </span>
            </div>
            <div className="mt-3 grid grid-cols-3 gap-2">
              <div className="rounded-xl border border-border bg-bg-secondary/70 px-2 py-2 text-center">
                <p className="font-score text-sm font-bold text-accent-primary">
                  {formatNumber(myRating?.wins)}
                </p>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Побед
                </p>
              </div>
              <div className="rounded-xl border border-border bg-bg-secondary/70 px-2 py-2 text-center">
                <p className="font-score text-sm font-bold text-red">
                  {formatNumber(myRating?.losses)}
                </p>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Пораж.
                </p>
              </div>
              <div className="rounded-xl border border-border bg-bg-secondary/70 px-2 py-2 text-center">
                <p className="font-score text-sm font-bold text-blue">
                  {winRate}%
                </p>
                <p className="text-[9px] uppercase tracking-wide text-text-muted">
                  Win rate
                </p>
              </div>
            </div>
            <p className="mt-3 text-xs text-text-secondary">
              После матча рейтинг изменится по системе ELO. Победа приносит
              больше, чем поражение отнимает у более сильного соперника.
            </p>
            <div className="mt-3 flex justify-center">
              <RatingBadge
                rating={myRating?.global_rating}
                rank={myRating?.global_rank}
                compact
              />
            </div>
          </div>

          <Link to="/app/leaderboard">
            <Button variant="secondary" fullWidth leftIcon={<Trophy className="h-4 w-4" />}>
              Таблица лидеров
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
