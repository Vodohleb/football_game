import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Clock,
  Copy,
  Gamepad2,
  Radio,
  Swords,
  Target,
  Trophy,
  UserPlus,
  Users,
  Zap,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { GameIcon } from '@/components/games/GameIcon';
import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { RatingBadge } from '@/components/economy/RatingBadge';
import { PVP_GAMES } from '@/constants/games';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { ratingService } from '@/services/ratingService';
import { usePvpStore } from '@/stores/pvpStore';
import { formatNumber } from '@/utils/format';
import { leagueForRating } from '@/utils/league';

const MODES = [
  {
    value: 'pvp_penalty',
    title: 'Penalty PvP',
    description:
      'Пять раундов пенальти против живого соперника. Каждый выбирает сектор, вратарь решает исход.',
    icon: 'pvp_penalty',
    accent: '#ef626b',
    secondary: '#9c2f3c',
    surface:
      'radial-gradient(120% 90% at 50% 0%, rgba(239,98,107,0.3), transparent 62%), linear-gradient(155deg, #3b151d 0%, #1b0e13 48%, #0b090d 100%)',
    bullets: ['5 раундов', '9 секторов', 'ELO после матча'],
    pattern: 'grid',
  },
  {
    value: 'pvp_quiz',
    title: 'Football Quiz PvP',
    description:
      'Пять вопросов о клубах футболистов. Отвечайте быстрее и точнее соперника.',
    icon: 'pvp_quiz',
    accent: '#4d9eff',
    secondary: '#2658a8',
    surface:
      'radial-gradient(120% 90% at 50% 0%, rgba(77,158,255,0.3), transparent 62%), linear-gradient(155deg, #101d38 0%, #0b1526 48%, #080b12 100%)',
    bullets: ['5 вопросов', 'Клубы игроков', 'Быстрый темп'],
    pattern: 'rays',
  },
];

const PODIUM = [
  { label: 'Чемпион', color: '#f2c76a', icon: Trophy },
  { label: 'Серебро', color: '#c0ccd8', icon: Target },
  { label: 'Бронза', color: '#cf9a63', icon: Zap },
];

export default function CompetitionsPage() {
  useDocumentTitle('Соревнования');
  const lastRoomId = usePvpStore((state) => state.lastRoomId);
  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });
  const { data: topPlayers, isLoading: boardLoading } = useQuery({
    queryKey: ['leaderboard', 'global', 1, 3],
    queryFn: () => ratingService.global(1, 3),
    staleTime: 60_000,
  });

  const league = leagueForRating(myRating?.global_rating);
  const winRate =
    myRating && myRating.matches_played > 0
      ? Math.round((myRating.wins / myRating.matches_played) * 100)
      : 0;

  return (
    <div className="space-y-5">
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-blue/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/3 top-0 h-64 w-64 rounded-full bg-red/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.3fr_0.7fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="danger" dot>
                PvP Arena
              </Badge>
              <Badge className={league.className}>{league.name}</Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                Сезонный рейтинг
              </span>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              PvP-<span className="text-gradient">арена</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Сразитесь с живым соперником в пенальти или футбольной викторине.
              ELO обновляется после каждого матча, а победы поднимают в рейтинге.
            </p>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/competitions/quick-match">
                <Button size="lg" leftIcon={<Swords className="h-4 w-4" />}>
                  Найти соперника
                </Button>
              </Link>
              <Link to="/app/competitions/rooms">
                <Button
                  size="lg"
                  variant="secondary"
                  leftIcon={<UserPlus className="h-4 w-4" />}
                >
                  Играть с другом
                </Button>
              </Link>
            </div>

            <div className="mt-6 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {[
                {
                  icon: Trophy,
                  value: formatNumber(myRating?.global_rating),
                  label: 'Рейтинг',
                  color: '#4d9eff',
                },
                {
                  icon: Swords,
                  value: formatNumber(myRating?.matches_played),
                  label: 'Матчей',
                  color: '#48d597',
                },
                {
                  icon: Target,
                  value: `${winRate}%`,
                  label: 'Win rate',
                  color: '#f2c76a',
                },
                {
                  icon: Zap,
                  value: `#${myRating?.global_rank ?? '—'}`,
                  label: 'Место',
                  color: '#a67af5',
                },
              ].map((item) => (
                <div
                  key={item.label}
                  className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm"
                >
                  <item.icon className="h-4 w-4" style={{ color: item.color }} />
                  <p className="mt-2 font-score text-lg font-bold text-white">
                    {item.value}
                  </p>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                    {item.label}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div className="premium-panel relative overflow-hidden rounded-3xl p-4">
            <div className="pointer-events-none absolute -right-8 -top-10 h-32 w-32 rounded-full bg-blue/15 blur-2xl" />
            <div className="relative flex items-center justify-between">
              <div>
                <p className="text-[9px] font-bold uppercase tracking-[0.2em] text-text-muted">
                  Твой рейтинг
                </p>
                <p className="mt-1 font-score text-4xl font-bold text-text-primary">
                  {formatNumber(myRating?.global_rating)}
                </p>
                <p className="mt-1 text-[11px] text-text-secondary">
                  {league.name} · #{myRating?.global_rank ?? '—'}
                </p>
              </div>
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl border border-blue/25 bg-blue/10 text-blue">
                <Swords className="h-7 w-7" />
              </span>
            </div>
            <div className="mt-4 space-y-2">
              <div className="flex items-center justify-between rounded-xl border border-border bg-bg-secondary/70 px-3 py-2 text-xs">
                <span className="text-text-muted">Победы</span>
                <span className="font-score font-bold text-accent-primary">
                  {formatNumber(myRating?.wins)}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-border bg-bg-secondary/70 px-3 py-2 text-xs">
                <span className="text-text-muted">Поражения</span>
                <span className="font-score font-bold text-red">
                  {formatNumber(myRating?.losses)}
                </span>
              </div>
              <div className="flex items-center justify-between rounded-xl border border-border bg-bg-secondary/70 px-3 py-2 text-xs">
                <span className="text-text-muted">Матчей</span>
                <span className="font-score font-bold text-text-primary">
                  {formatNumber(myRating?.matches_played)}
                </span>
              </div>
            </div>
            <div className="mt-3 flex justify-center">
              <RatingBadge
                rating={myRating?.global_rating}
                rank={myRating?.global_rank}
                compact
              />
            </div>
          </div>
        </div>
      </section>

      {lastRoomId && (
        <div className="premium-panel flex flex-wrap items-center justify-between gap-3 rounded-2xl border-gold/40 px-4 py-3">
          <div className="flex items-center gap-2 text-sm text-gold">
            <Clock className="h-4 w-4" />
            У вас есть незавершённая комната
          </div>
          <Link to={`/app/competitions/rooms/${lastRoomId}`}>
            <Button size="sm" variant="gold">
              Вернуться
            </Button>
          </Link>
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-3">
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          className="premium-panel relative overflow-hidden rounded-3xl p-5 lg:col-span-2"
        >
          <div className="pointer-events-none absolute -right-10 -top-10 h-48 w-48 rounded-full bg-accent-primary/15 blur-3xl" />
          <div className="pointer-events-none absolute inset-0 diagonal-pattern opacity-20" />
          <div className="relative flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-3">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-accent-primary/25 bg-accent-primary/10 text-accent-primary">
                <Radio className="h-6 w-6" />
              </span>
              <div>
                <Badge variant="success" dot>
                  Быстрый старт
                </Badge>
                <h2 className="mt-2 text-lg font-extrabold text-text-primary">
                  Quick Match
                </h2>
                <p className="mt-1 max-w-md text-sm text-text-secondary">
                  Подберём соперника с близким рейтингом за несколько секунд.
                  Поддерживаются оба PvP-режима.
                </p>
              </div>
            </div>
            <Link to="/app/competitions/quick-match">
              <Button rightIcon={<ArrowRight className="h-4 w-4" />}>
                Найти матч
              </Button>
            </Link>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.06 }}
          className="premium-panel relative overflow-hidden rounded-3xl p-5"
        >
          <div className="pointer-events-none absolute -right-8 -top-10 h-32 w-32 rounded-full bg-purple/15 blur-2xl" />
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl border border-purple/25 bg-purple/10 text-purple">
            <UserPlus className="h-6 w-6" />
          </span>
          <h2 className="mt-3 text-lg font-extrabold text-text-primary">
            Challenge Friend
          </h2>
          <p className="mt-1 text-sm text-text-secondary">
            Создайте комнату, отправьте код другу и начните матч, когда оба
            будете готовы.
          </p>
          <Link to="/app/competitions/rooms" className="mt-4 block">
            <Button
              variant="secondary"
              fullWidth
              rightIcon={<ArrowRight className="h-4 w-4" />}
            >
              Создать комнату
            </Button>
          </Link>
        </motion.div>
      </div>

      <section>
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-lg font-extrabold text-text-primary">
            Режимы соревнований
          </h2>
          <Link
            to="/app/leaderboard"
            className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
          >
            <Trophy className="h-3.5 w-3.5" />
            Таблица лидеров
          </Link>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          {MODES.map((mode, index) => (
            <motion.div
              key={mode.value}
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: index * 0.05 }}
              className="group relative overflow-hidden rounded-3xl border border-white/10"
            >
              <div
                className="relative flex h-36 items-end overflow-hidden p-5"
                style={{ background: mode.surface }}
              >
                {mode.pattern === 'grid' ? (
                  <div className="grid-pattern pointer-events-none absolute inset-0 opacity-30" />
                ) : (
                  <div className="radial-rays pointer-events-none absolute inset-0 opacity-25" />
                )}
                <div
                  className="pointer-events-none absolute -right-6 -top-8 h-32 w-32 rounded-full blur-3xl"
                  style={{ background: mode.accent, opacity: 0.3 }}
                />
                <div className="relative flex w-full items-end justify-between">
                  <div>
                    <Badge variant="info">PvP 1×1</Badge>
                    <h3 className="mt-2 font-display text-2xl font-extrabold text-white drop-shadow">
                      {mode.title}
                    </h3>
                  </div>
                  <span
                    className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/20 bg-black/30 backdrop-blur"
                    style={{ color: mode.accent }}
                  >
                    <GameIcon code={mode.icon} size="md" />
                  </span>
                </div>
              </div>
              <div className="bg-bg-card p-5">
                <p className="text-sm text-text-secondary">{mode.description}</p>
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {mode.bullets.map((bullet) => (
                    <span
                      key={bullet}
                      className="rounded-full border border-border bg-bg-secondary px-2.5 py-1 text-[10px] font-semibold text-text-secondary"
                    >
                      {bullet}
                    </span>
                  ))}
                </div>
                <div className="mt-4 flex gap-2">
                  <Link to="/app/competitions/quick-match" className="flex-1">
                    <Button fullWidth size="sm">
                      Quick Match
                    </Button>
                  </Link>
                  <Link to="/app/competitions/rooms" className="flex-1">
                    <Button fullWidth size="sm" variant="secondary">
                      С другом
                    </Button>
                  </Link>
                </div>
              </div>
            </motion.div>
          ))}
        </div>
      </section>

      <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
        <div className="pointer-events-none absolute -right-6 -top-10 h-32 w-32 rounded-full bg-gold/10 blur-2xl" />
        <div className="relative flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Trophy className="h-4 w-4 text-gold" />
            <h2 className="text-base font-extrabold text-text-primary">
              Топ PvP-игроков
            </h2>
          </div>
          <Link
            to="/app/leaderboard"
            className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
          >
            Полный рейтинг
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        {boardLoading ? (
          <div className="mt-3 grid gap-2 sm:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <div
                key={index}
                className="h-24 animate-pulse rounded-2xl bg-bg-secondary"
              />
            ))}
          </div>
        ) : (topPlayers?.data.length ?? 0) === 0 ? (
          <p className="mt-3 text-sm text-text-secondary">
            Таблица лидеров пока пуста — сыграйте первый PvP-матч.
          </p>
        ) : (
          <div className="mt-3 grid gap-2 sm:grid-cols-3">
            {topPlayers?.data.map((entry, index) => {
              const podium = PODIUM[index] ?? PODIUM[2];
              const Icon = podium.icon;
              return (
                <Link
                  key={entry.username}
                  to="/app/leaderboard"
                  className="group relative overflow-hidden rounded-2xl border border-border bg-bg-secondary/60 p-3 transition-all hover:-translate-y-0.5 hover:border-white/20"
                >
                  <div
                    className="pointer-events-none absolute -right-4 -top-6 h-20 w-20 rounded-full blur-2xl"
                    style={{ background: podium.color, opacity: 0.12 }}
                  />
                  <div className="relative flex items-center gap-2.5">
                    <span
                      className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full border"
                      style={{
                        borderColor: `${podium.color}55`,
                        background: `${podium.color}14`,
                        color: podium.color,
                      }}
                    >
                      <Icon className="h-4 w-4" />
                    </span>
                    <Avatar name={entry.username} size="sm" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-bold text-text-primary">
                        {entry.display_name ?? entry.username}
                      </p>
                      <p className="text-[10px] text-text-muted">
                        LVL {entry.level} · {podium.label}
                      </p>
                    </div>
                  </div>
                  <div className="relative mt-3 flex items-end justify-between">
                    <span className="text-[10px] uppercase tracking-wide text-text-muted">
                      Rating
                    </span>
                    <span className="font-score text-lg font-bold text-blue">
                      {formatNumber(entry.rating)}
                    </span>
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </section>

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          {
            icon: Users,
            title: 'Матчмейкинг',
            text: 'Поиск соперника по близкому рейтингу через очередь Redis.',
            color: '#4d9eff',
          },
          {
            icon: Copy,
            title: 'Код комнаты',
            text: 'Уникальный код для приглашения друга: без поиска и ожидания.',
            color: '#a67af5',
          },
          {
            icon: Trophy,
            title: 'ELO-рейтинг',
            text: `${formatNumber(myRating?.matches_played ?? 0)} сыгранных PvP-матчей.`,
            color: '#f2c76a',
          },
        ].map((item) => (
          <div key={item.title} className="premium-panel rounded-2xl p-4">
            <span
              className="flex h-9 w-9 items-center justify-center rounded-xl border"
              style={{
                color: item.color,
                borderColor: `${item.color}33`,
                background: `${item.color}14`,
              }}
            >
              <item.icon className="h-4 w-4" />
            </span>
            <p className="mt-3 text-sm font-bold text-text-primary">
              {item.title}
            </p>
            <p className="mt-1 text-xs text-text-secondary">{item.text}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap items-center justify-center gap-2 rounded-2xl border border-border bg-bg-secondary px-4 py-3 text-xs text-text-muted">
        <Gamepad2 className="h-3.5 w-3.5 text-accent-primary" />
        Доступные режимы: {PVP_GAMES.map((game) => game.label).join(' · ')}
      </div>
    </div>
  );
}
