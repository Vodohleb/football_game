import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  Award,
  ChevronRight,
  ClipboardList,
  Coins,
  Gamepad2,
  Shield,
  ShoppingBag,
  Sparkles,
  Swords,
  Target,
  Trophy,
  Zap,
} from 'lucide-react';
import { Link } from 'react-router-dom';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { GameCover } from '@/components/games/GameCover';
import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Skeleton';
import { RatingBadge } from '@/components/economy/RatingBadge';
import { achievementService } from '@/services/achievementService';
import { cardService } from '@/services/cardService';
import { gameService } from '@/services/gameService';
import { questService } from '@/services/questService';
import { ratingService } from '@/services/ratingService';
import { userService } from '@/services/userService';
import { useMe } from '@/hooks/useMe';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { GAME_META, GAME_ORDER } from '@/constants/games';
import { formatDate, formatNumber, formatPercent, titleCase } from '@/utils/format';
import { leagueForRating } from '@/utils/league';
import type { CardSnapshot } from '@/types/api';

const SHOWCASE_CARD: CardSnapshot = {
  card_id: 'showcase',
  card_name: 'Arena Legend',
  player_id: 'showcase-player',
  player_name: 'A. Striker',
  player_full_name: 'Arena Striker',
  nationality: 'Brazil',
  position: 'ST',
  club: 'Football Arena',
  league: 'Arena League',
  rarity: 'world_class',
  overall_rating: 94,
  stats: {
    pace: 95,
    shooting: 94,
    passing: 88,
    dribbling: 93,
    defending: 45,
    physical: 86,
    overall_rating: 94,
  },
};

const QUICK_LINKS = [
  {
    to: '/app/games',
    title: 'Мини-игры',
    text: '6 режимов на знания и реакцию',
    kicker: 'PLAY',
    icon: Gamepad2,
    accent: '#48d597',
    background: 'pitch-banner',
  },
  {
    to: '/app/competitions',
    title: 'Соревнования',
    text: 'PvP-дуэли 1×1 в реальном времени',
    kicker: 'PVP',
    icon: Swords,
    accent: '#4d9eff',
    background: 'hero-stadium',
  },
  {
    to: '/app/club/collection',
    title: 'Мой клуб',
    text: 'Коллекция, состав и лучшие карточки',
    kicker: 'CLUB',
    icon: Shield,
    accent: '#a67af5',
    background: 'tunnel-banner',
  },
  {
    to: '/app/shop/packs',
    title: 'Магазин паков',
    text: 'Новые футболисты каждый день',
    kicker: 'PACKS',
    icon: ShoppingBag,
    accent: '#f2c76a',
    background: 'hero-stadium',
  },
];

export default function DashboardPage() {
  useDocumentTitle('Главная');
  const { data: me, isLoading: meLoading } = useMe();
  const userId = me?.user.id;

  const { data: statistics, isLoading: statsLoading } = useQuery({
    queryKey: ['users', userId, 'statistics'],
    queryFn: () => userService.statistics(userId as string),
    enabled: Boolean(userId),
  });
  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });
  const { data: dailyQuests } = useQuery({
    queryKey: ['quests', 'daily'],
    queryFn: questService.daily,
  });
  const { data: achievements } = useQuery({
    queryKey: ['achievements', 'me'],
    queryFn: achievementService.mine,
  });
  const { data: globalBoard } = useQuery({
    queryKey: ['leaderboard', 'global', 1],
    queryFn: () => ratingService.global(1, 5),
  });
  const { data: matchHistory } = useQuery({
    queryKey: ['games', 'history', 'recent'],
    queryFn: () => gameService.history({ page: 1, limit: 3 }),
    enabled: Boolean(userId),
  });
  const { data: showcaseCollection } = useQuery({
    queryKey: ['collection', 'showcase'],
    queryFn: () => cardService.collection({ page: 1, limit: 1, sort: 'rating_desc' }),
    enabled: Boolean(userId),
  });

  const username = me?.profile?.display_name ?? me?.user.username ?? 'Player';
  const profile = me?.profile;
  const recentResults = matchHistory?.data ?? [];
  const league = leagueForRating(myRating?.global_rating);
  const level = profile?.level ?? 1;
  const xp = profile?.xp ?? 0;
  const nextLevelXp = Math.max(100, level * 250);
  const winRate =
    statistics?.overall && statistics.overall.total_games > 0
      ? statistics.overall.wins / statistics.overall.total_games
      : 0;
  const bestCard = showcaseCollection?.data?.[0]?.card ?? SHOWCASE_CARD;
  const hasRealShowcase = Boolean(showcaseCollection?.data?.[0]?.card);

  const pendingQuests =
    dailyQuests?.data.filter((quest) => quest.status !== 'CLAIMED') ?? [];
  const recentAchievements = achievements?.slice(0, 3) ?? [];

  return (
    <div className="space-y-6">
      {/* Hero */}
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute -left-24 -top-32 h-80 w-80 rounded-full bg-accent-primary/20 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute -right-20 top-10 h-72 w-72 rounded-full bg-blue/15 blur-3xl" />
        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.35fr_0.65fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="success" dot>
                Premium Football Gaming
              </Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/65 backdrop-blur">
                {new Intl.DateTimeFormat('ru-RU', {
                  weekday: 'long',
                  day: 'numeric',
                  month: 'long',
                }).format(new Date())}
              </span>
            </div>

            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.04] text-white sm:text-4xl lg:text-5xl">
              Привет, <span className="text-gradient">{username}</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Твоя арена готова. Открывай паки, собирай коллекцию легенд и
              поднимайся в рейтинге вместе со своим клубом.
            </p>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/games">
                <Button size="lg" leftIcon={<Gamepad2 className="h-4 w-4" />}>
                  Играть сейчас
                </Button>
              </Link>
              <Link to="/app/shop/packs">
                <Button
                  size="lg"
                  variant="secondary"
                  leftIcon={<ShoppingBag className="h-4 w-4" />}
                >
                  Открыть пак
                </Button>
              </Link>
            </div>

            <div className="mt-7 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {[
                { icon: Coins, value: formatNumber(me?.wallet?.balance), label: 'Монеты', color: '#f2c76a' },
                { icon: Trophy, value: formatNumber(myRating?.global_rating), label: 'Рейтинг', color: '#4d9eff' },
                { icon: Target, value: formatNumber(profile?.total_games), label: 'Игр', color: '#48d597' },
                { icon: Sparkles, value: formatPercent(winRate * 100), label: 'Win rate', color: '#a67af5' },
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

          {/* Showcase card */}
          <div className="relative mx-auto flex w-full max-w-xs flex-col items-center lg:mx-0">
            <div className="pointer-events-none absolute inset-x-8 top-6 h-56 rounded-full bg-gold/20 blur-3xl" />
            <div className="pointer-events-none absolute inset-0 radial-rays opacity-20" />
            <p className="relative mb-3 text-[10px] font-bold uppercase tracking-[0.22em] text-white/50">
              {hasRealShowcase ? 'Лучшая карточка клуба' : 'Витрина коллекции'}
            </p>
            <motion.div
              initial={{ opacity: 0, y: 22, rotate: -3 }}
              animate={{ opacity: 1, y: 0, rotate: 0 }}
              transition={{ duration: 0.6, ease: 'easeOut' }}
              className="relative w-44 sm:w-52"
            >
              <PlayerCard card={bestCard} size="sm" showStats={false} />
            </motion.div>
            <div className="relative mt-4 flex w-full items-center justify-between gap-2 rounded-2xl border border-white/10 bg-black/35 px-3 py-2 backdrop-blur">
              <div className="min-w-0">
                <p className="truncate text-xs font-bold text-white">
                  {bestCard.player_full_name}
                </p>
                <p className="text-[10px] text-white/50">
                  {bestCard.club} · {bestCard.position}
                </p>
              </div>
              <Link
                to="/app/club/collection"
                className="flex shrink-0 items-center gap-1 text-[10px] font-bold uppercase tracking-wide text-accent-primary hover:underline"
              >
                Клуб
                <ChevronRight className="h-3 w-3" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Profile + progress */}
      <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
        <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex min-w-0 items-center gap-4">
            <div className="relative">
              <Avatar name={username} src={profile?.avatar_url} size="xl" />
              <span className="absolute -bottom-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full border-2 border-bg-card bg-accent-primary text-[10px] font-extrabold text-bg-primary">
                {level}
              </span>
            </div>
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="truncate text-xl font-extrabold text-text-primary">
                  {username}
                </h2>
                <Badge className={league.className}>{league.name}</Badge>
                {me?.user.role !== 'user' && <Badge variant="gold">{me?.user.role}</Badge>}
              </div>
              <p className="mt-1 text-xs text-text-muted">
                @{me?.user.username} · в игре с {formatDate(me?.user.created_at)}
              </p>
              <div className="mt-3 w-full max-w-sm">
                <div className="mb-1 flex justify-between text-[10px] font-semibold uppercase tracking-wide text-text-secondary">
                  <span>До следующего уровня</span>
                  <span className="font-score">
                    {formatNumber(xp)} / {formatNumber(nextLevelXp)} XP
                  </span>
                </div>
                <ProgressBar value={xp} max={nextLevelXp} />
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 lg:justify-end">
            <div className="rounded-2xl border border-blue/20 bg-blue/5 px-4 py-3">
              <p className="text-[9px] uppercase tracking-wide text-text-muted">Место в рейтинге</p>
              <p className="mt-1 font-score text-lg font-bold text-blue">
                {myRating?.global_rank ? `#${myRating.global_rank}` : '—'}
              </p>
            </div>
            <div className="rounded-2xl border border-accent-primary/20 bg-accent-primary/5 px-4 py-3">
              <p className="text-[9px] uppercase tracking-wide text-text-muted">Побед</p>
              <p className="mt-1 font-score text-lg font-bold text-accent-primary">
                {formatNumber(statistics?.overall?.wins ?? profile?.wins)}
              </p>
            </div>
            <div className="rounded-2xl border border-purple/20 bg-purple/5 px-4 py-3">
              <p className="text-[9px] uppercase tracking-wide text-text-muted">Достижений</p>
              <p className="mt-1 font-score text-lg font-bold text-purple">
                {formatNumber(achievements?.length ?? 0)}
              </p>
            </div>
            <Link to="/app/profile">
              <Button variant="secondary" rightIcon={<ArrowRight className="h-4 w-4" />}>
                Профиль
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Quick access */}
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {QUICK_LINKS.map((link, index) => (
          <motion.div
            key={link.to}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.05 }}
          >
            <Link
              to={link.to}
              className={`group relative flex min-h-32 flex-col justify-between overflow-hidden rounded-3xl border border-white/10 p-4 transition-all duration-300 hover:-translate-y-1 hover:border-white/25 ${link.background}`}
            >
              <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-bg-primary/30 via-bg-primary/70 to-bg-primary/95" />
              <div
                className="pointer-events-none absolute -right-6 -top-6 h-24 w-24 rounded-full opacity-30 blur-2xl transition-opacity group-hover:opacity-60"
                style={{ background: link.accent }}
              />
              <div className="pointer-events-none absolute inset-0 diagonal-pattern opacity-25" />
              <div className="relative flex items-start justify-between">
                <span
                  className="flex h-10 w-10 items-center justify-center rounded-xl border border-white/15 bg-black/35 backdrop-blur"
                  style={{ color: link.accent }}
                >
                  <link.icon className="h-5 w-5" />
                </span>
                <span className="text-[9px] font-bold uppercase tracking-[0.2em] text-white/40">
                  {link.kicker}
                </span>
              </div>
              <div className="relative">
                <p className="text-base font-extrabold text-white">{link.title}</p>
                <p className="mt-0.5 line-clamp-1 text-[11px] text-white/55">{link.text}</p>
              </div>
              <ChevronRight
                className="absolute bottom-4 right-4 h-4 w-4 text-white/45 transition-transform group-hover:translate-x-1"
              />
            </Link>
          </motion.div>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.25fr_0.75fr]">
        <div className="space-y-5">
          {/* Quests */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-primary/10 text-accent-primary">
                  <ClipboardList className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  Ежедневные задания
                </h2>
              </div>
              <Link
                to="/app/quests"
                className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
              >
                Все задания
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {!dailyQuests ? (
              <div className="space-y-2">
                <Skeleton className="h-14" />
                <Skeleton className="h-14" />
              </div>
            ) : pendingQuests.length === 0 ? (
              <EmptyState
                icon={<Award className="h-6 w-6" />}
                title="Все задания выполнены"
                description="Возвращайтесь завтра за новой порцией наград."
                className="py-8"
              />
            ) : (
              <div className="space-y-2.5">
                {pendingQuests.slice(0, 3).map((quest) => {
                  const percent = Math.min(
                    100,
                    (quest.progress / quest.target_value) * 100,
                  );
                  return (
                    <div
                      key={quest.user_quest_id}
                      className="rounded-2xl border border-border/70 bg-bg-secondary/60 px-3.5 py-3"
                    >
                      <div className="flex items-center justify-between gap-3">
                        <p className="truncate text-sm font-semibold text-text-primary">
                          {quest.title}
                        </p>
                        <span className="flex shrink-0 items-center gap-1 text-xs font-bold text-gold">
                          <Coins className="h-3.5 w-3.5" />
                          {quest.reward_coins}
                        </span>
                      </div>
                      <div className="mt-2 flex items-center gap-2">
                        <ProgressBar value={percent} max={100} className="flex-1" />
                        <span className="w-14 text-right font-score text-[11px] text-text-muted">
                          {quest.progress}/{quest.target_value}
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Games */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue/10 text-blue">
                  <Gamepad2 className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  Игровые режимы
                </h2>
              </div>
              <Link
                to="/app/games"
                className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
              >
                Каталог
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {GAME_ORDER.map((code) => {
                const meta = GAME_META[code];
                return (
                  <Link
                    key={code}
                    to={meta.route}
                    className="group relative flex h-32 flex-col justify-end overflow-hidden rounded-2xl border border-white/10 p-3 transition-transform hover:-translate-y-0.5"
                  >
                    <GameCover code={code} fill />
                    <span className="relative text-xs font-bold text-white">
                      {meta.short}
                    </span>
                    <span className="relative text-[10px] text-white/55">
                      {meta.category === 'reaction'
                        ? 'Реакция'
                        : meta.category === 'squad'
                          ? 'Состав'
                          : 'Знания'}
                    </span>
                  </Link>
                );
              })}
            </div>
          </section>

          {/* Achievements */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gold/10 text-gold">
                  <Award className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  Последние достижения
                </h2>
              </div>
              <Link
                to="/app/achievements"
                className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
              >
                Все
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {recentAchievements.length === 0 ? (
              <p className="text-sm text-text-secondary">
                Достижений пока нет. Сыграйте первую игру!
              </p>
            ) : (
              <div className="space-y-2">
                {recentAchievements.map((achievement) => (
                  <div
                    key={achievement.code}
                    className="flex items-center gap-3 rounded-2xl border border-border/70 bg-bg-secondary/60 px-3 py-2.5"
                  >
                    <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-gold/20 bg-gold/10 text-gold">
                      <Trophy className="h-4 w-4" />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-semibold text-text-primary">
                        {achievement.title}
                      </p>
                      <p className="text-[11px] text-text-muted">
                        {formatDate(achievement.unlocked_at)}
                      </p>
                    </div>
                    <span className="font-score text-xs font-bold text-gold">
                      +{achievement.reward_coins}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>

        <div className="space-y-5">
          {/* Leaderboard */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="pointer-events-none absolute -right-6 -top-10 h-32 w-32 rounded-full bg-blue/10 blur-2xl" />
            <div className="relative mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue/10 text-blue">
                  <Trophy className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  Топ игроков
                </h2>
              </div>
              <Link
                to="/app/leaderboard"
                className="text-xs font-semibold text-accent-primary hover:underline"
              >
                Рейтинг
              </Link>
            </div>
            <div className="space-y-1.5">
              {globalBoard?.data?.length ? (
                globalBoard.data.map((entry) => (
                  <div
                    key={entry.username}
                    className="flex items-center gap-2.5 rounded-xl px-1.5 py-1.5 transition-colors hover:bg-white/[0.03]"
                  >
                    <span className="w-6 text-center font-score text-xs font-bold text-text-muted">
                      {entry.rank}
                    </span>
                    <Avatar name={entry.username} size="sm" />
                    <span className="min-w-0 flex-1 truncate text-sm text-text-primary">
                      {entry.display_name ?? entry.username}
                    </span>
                    <span className="font-score text-xs font-bold text-blue">
                      {formatNumber(entry.rating)}
                    </span>
                  </div>
                ))
              ) : (
                <Skeleton className="h-36" />
              )}
            </div>
            <div className="relative mt-4 rounded-2xl border border-blue/20 bg-blue/5 px-3 py-2.5">
              <p className="text-[10px] uppercase tracking-wide text-text-secondary">
                Твой рейтинг
              </p>
              <div className="mt-1 flex items-center justify-between">
                <RatingBadge
                  rating={myRating?.global_rating}
                  rank={myRating?.global_rank}
                  compact
                />
                <span className="text-[11px] text-text-muted">
                  {myRating?.games.length ?? 0} режимов
                </span>
              </div>
            </div>
          </section>

          {/* Recent results */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent-primary/10 text-accent-primary">
                  <Zap className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">
                  Последние результаты
                </h2>
              </div>
              <Link
                to="/app/games"
                className="text-xs font-semibold text-accent-primary hover:underline"
              >
                Игры
              </Link>
            </div>
            {recentResults.length === 0 ? (
              <p className="text-sm text-text-secondary">
                Завершите первую игру, чтобы увидеть результат здесь.
              </p>
            ) : (
              <div className="space-y-2">
                {recentResults.map((entry) => {
                  const meta = GAME_META[entry.game_code];
                  return (
                    <Link
                      key={`${entry.source}-${entry.id}`}
                      to={
                        entry.source === 'pvp'
                          ? '/app/competitions'
                          : meta?.route ?? '/app/games'
                      }
                      className="flex items-center justify-between gap-3 rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2 transition-colors hover:border-accent-primary/40"
                    >
                      <div className="min-w-0">
                        <p className="flex items-center gap-1.5 truncate text-xs font-semibold text-text-primary">
                          {entry.game_name}
                          {entry.source === 'pvp' && (
                            <span className="rounded bg-blue/15 px-1 py-0.5 text-[9px] font-bold uppercase text-blue">
                              PvP
                            </span>
                          )}
                        </p>
                        <p className="text-[10px] text-text-muted">
                          {formatDate(entry.played_at)}
                        </p>
                      </div>
                      <div className="flex shrink-0 items-center gap-2 text-xs">
                        <span className="font-score font-bold text-text-primary">
                          {formatNumber(entry.score)}
                        </span>
                        {entry.source === 'pvp' ? (
                          <span
                            className={
                              (entry.rating_delta ?? 0) >= 0
                                ? 'text-accent-primary'
                                : 'text-red'
                            }
                          >
                            ELO {(entry.rating_delta ?? 0) >= 0 ? '+' : ''}
                            {entry.rating_delta ?? 0}
                          </span>
                        ) : (
                          <span className="text-gold">
                            +{formatNumber(entry.coins_earned)}
                          </span>
                        )}
                      </div>
                    </Link>
                  );
                })}
              </div>
            )}
          </section>

          {/* Game stats */}
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-purple/10 text-purple">
                <Sparkles className="h-4 w-4" />
              </span>
              <h2 className="text-base font-bold text-text-primary">
                Статистика по играм
              </h2>
            </div>
            {statsLoading || !statistics ? (
              <Skeleton className="h-40" />
            ) : statistics.games.length === 0 ? (
              <p className="text-sm text-text-secondary">
                Сыграйте первую игру, чтобы увидеть статистику.
              </p>
            ) : (
              <div className="space-y-2">
                {statistics.games.map((game) => (
                  <div
                    key={game.game_code}
                    className="flex items-center justify-between rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-text-primary">
                        {GAME_META[game.game_code]?.title ?? titleCase(game.game_code)}
                      </p>
                      <p className="text-[10px] text-text-muted">
                        {game.games_played} игр · лучший{' '}
                        {formatNumber(game.best_score)} · средний{' '}
                        {game.average_score.toFixed(1)}
                      </p>
                    </div>
                    <span className="font-score text-xs font-bold text-accent-primary">
                      {game.rating === null
                        ? `${formatNumber(game.best_score)}`
                        : formatNumber(game.rating)}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </section>

          {meLoading && <Skeleton className="h-32" />}
          {!meLoading && !me && (
            <EmptyState
              title="Профиль не загружен"
              description="Обновите страницу или войдите снова."
            />
          )}
        </div>
      </div>
    </div>
  );
}
