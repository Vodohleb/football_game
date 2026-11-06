import { useQuery } from '@tanstack/react-query';
import { motion, useReducedMotion } from 'framer-motion';
import {
  ArrowRight,
  Award,
  ChevronRight,
  ClipboardList,
  Coins,
  Flame,
  Gamepad2,
  Play,
  Shield,
  ShoppingBag,
  Sparkles,
  Swords,
  Target,
  Trophy,
  Users,
  Zap,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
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
import { fadeUp, staggerContainer } from '@/utils/motion';
import type { CardSnapshot } from '@/types/api';

const SHOWCASE_CARD: CardSnapshot = {
  card_id: 'showcase-mbappe',
  card_name: 'Kylian Mbappe FC 27',
  player_id: 'showcase-mbappe',
  player_name: 'K. Mbappe',
  player_full_name: 'Kylian Mbappe',
  nationality: 'France',
  position: 'ST',
  club: 'Real Madrid',
  league: 'LaLiga',
  rarity: 'legend',
  overall_rating: 91,
  photo_url: '/media/players/ea-231747.webp',
  stats: {
    pace: 96,
    shooting: 91,
    passing: 80,
    dribbling: 92,
    defending: 29,
    physical: 76,
    overall_rating: 91,
  },
};

const QUICK_LINKS = [
  {
    to: '/app/games',
    title: 'Играть',
    text: '6 режимов на знания и реакцию',
    kicker: 'PLAY',
    icon: Play,
    accent: '#48d597',
    background: 'pitch-banner',
  },
  {
    to: '/app/club/squad',
    title: 'My Club',
    text: 'Состав, схема и общий рейтинг',
    kicker: 'CLUB',
    icon: Shield,
    accent: '#a67af5',
    background: 'tunnel-banner',
  },
  {
    to: '/app/club/collection',
    title: 'Коллекция',
    text: 'Все карточки клуба в одном месте',
    kicker: 'COLLECTION',
    icon: Sparkles,
    accent: '#5be3c0',
    background: 'hero-stadium',
  },
  {
    to: '/app/shop/packs',
    title: 'Паки',
    text: 'Новые футболисты каждый день',
    kicker: 'PACKS',
    icon: ShoppingBag,
    accent: '#f2c76a',
    background: 'hero-stadium',
  },
  {
    to: '/app/competitions',
    title: 'Competitions',
    text: 'PvP-дуэли 1×1 в реальном времени',
    kicker: 'PVP',
    icon: Swords,
    accent: '#4d9eff',
    background: 'pitch-banner',
  },
];

export default function DashboardPage() {
  useDocumentTitle('Главная');
  const navigate = useNavigate();
  const reduceMotion = useReducedMotion();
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
    queryFn: () => gameService.history({ page: 1, limit: 4 }),
    enabled: Boolean(userId),
  });
  const { data: showcaseCollection } = useQuery({
    queryKey: ['collection', 'showcase'],
    queryFn: () => cardService.collection({ page: 1, limit: 5, sort: 'rating_desc' }),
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
  const featuredCards = showcaseCollection?.data ?? [];
  const bestCard = featuredCards[0]?.card ?? SHOWCASE_CARD;
  const hasRealShowcase = Boolean(featuredCards[0]?.card);

  const pendingQuests =
    dailyQuests?.data.filter((quest) => quest.status !== 'CLAIMED') ?? [];
  const recentAchievements = achievements?.slice(0, 3) ?? [];
  const featuredCode = GAME_ORDER[new Date().getDate() % GAME_ORDER.length];
  const featuredMeta = GAME_META[featuredCode];

  return (
    <div className="space-y-6">
      {/* Cinematic hero */}
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="stadium-lights pointer-events-none absolute inset-0" />
        <div className="pointer-events-none absolute -left-24 -top-32 h-96 w-96 rounded-full bg-accent-primary/20 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute -right-24 top-16 h-80 w-80 rounded-full bg-blue/15 blur-3xl" />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/55 to-bg-primary/10" />

        <div className="relative grid gap-8 p-5 sm:p-8 lg:grid-cols-[1.25fr_0.75fr] lg:items-center lg:p-10">
          <motion.div
            variants={reduceMotion ? undefined : staggerContainer(0.08)}
            initial={reduceMotion ? false : 'hidden'}
            animate="show"
            className="min-w-0"
          >
            <motion.div variants={fadeUp} className="flex flex-wrap items-center gap-2">
              <Badge variant="success" dot>
                Premium Football Gaming
              </Badge>
              <span className="rounded-full border border-gold/25 bg-gold/10 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-gold backdrop-blur">
                EA FC 27 · 3000 players
              </span>
              <span className="rounded-full border border-white/10 bg-black/35 px-3 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-white/65 backdrop-blur">
                {new Intl.DateTimeFormat('ru-RU', {
                  weekday: 'long',
                  day: 'numeric',
                  month: 'long',
                }).format(new Date())}
              </span>
            </motion.div>

            <motion.h1
              variants={fadeUp}
              className="mt-5 font-display text-4xl font-extrabold leading-[0.98] text-white text-shadow-hero sm:text-5xl lg:text-6xl"
            >
              Привет,{' '}
              <span className="text-gradient">{username}</span>
              <br />
              <span className="text-white/90">твоя арена ждёт.</span>
            </motion.h1>

            <motion.p
              variants={fadeUp}
              className="mt-4 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base"
            >
              Открывай паки, собирай коллекцию легенд, выходи на поле в PvP и
              поднимайся в мировом рейтинге. Каждый матч приближает тебя к
              статусу иконы клуба.
            </motion.p>

            <motion.div variants={fadeUp} className="mt-7 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/games">
                <Button size="lg" leftIcon={<Play className="h-4 w-4 fill-current" />}>
                  Играть сейчас
                </Button>
              </Link>
              <Link to="/app/club/squad">
                <Button
                  size="lg"
                  variant="secondary"
                  leftIcon={<Shield className="h-4 w-4" />}
                >
                  Мой клуб
                </Button>
              </Link>
            </motion.div>

            <motion.div variants={fadeUp} className="mt-8 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              {[
                { icon: Coins, value: formatNumber(me?.wallet?.balance), label: 'Монеты', color: '#f2c76a' },
                { icon: Trophy, value: formatNumber(myRating?.global_rating), label: 'Рейтинг', color: '#4d9eff' },
                { icon: Target, value: formatNumber(profile?.total_games), label: 'Игр', color: '#48d597' },
                { icon: Sparkles, value: formatPercent(winRate * 100), label: 'Win rate', color: '#a67af5' },
              ].map((item) => (
                <div
                  key={item.label}
                  className="metal-panel rounded-2xl px-3 py-3"
                >
                  <item.icon className="h-4 w-4" style={{ color: item.color }} />
                  <p className="mt-2 font-score text-lg font-bold text-white">
                    {item.value}
                  </p>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.18em] text-white/45">
                    {item.label}
                  </p>
                </div>
              ))}
            </motion.div>
          </motion.div>

          {/* Showcase card */}
          <div className="relative mx-auto flex w-full max-w-xs flex-col items-center lg:mx-0">
            <div className="pointer-events-none absolute inset-x-6 top-4 h-64 rounded-full bg-gold/25 blur-3xl animate-breathe" />
            <div className="pointer-events-none absolute inset-0 radial-rays opacity-20 animate-slow-spin" />
            <p className="relative mb-3 text-[10px] font-bold uppercase tracking-[0.24em] text-white/50">
              {hasRealShowcase ? 'Лучшая карточка клуба' : 'Витрина коллекции'}
            </p>
            <motion.div
              initial={reduceMotion ? false : { opacity: 0, y: 26, rotate: -4 }}
              animate={{ opacity: 1, y: 0, rotate: 0 }}
              transition={{ duration: 0.7, ease: [0.16, 1, 0.3, 1] }}
              className="relative w-48 sm:w-56"
            >
              <PlayerCard card={bestCard} size="md" showStats={false} />
            </motion.div>
            <div className="relative mt-4 flex w-full items-center justify-between gap-2 rounded-2xl border border-white/10 bg-black/40 px-3 py-2.5 backdrop-blur">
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

      {/* Cinematic navigation */}
      <motion.div
        variants={reduceMotion ? undefined : staggerContainer(0.05)}
        initial={reduceMotion ? false : 'hidden'}
        animate="show"
        className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5"
      >
        {QUICK_LINKS.map((link) => (
          <motion.div key={link.to} variants={fadeUp}>
            <Link
              to={link.to}
              className={`group relative flex min-h-36 flex-col justify-between overflow-hidden rounded-3xl border border-white/10 p-4 transition-all duration-300 hover:-translate-y-1 hover:border-white/25 ${link.background}`}
            >
              <div className="pointer-events-none absolute inset-0 bg-gradient-to-br from-bg-primary/25 via-bg-primary/70 to-bg-primary/95" />
              <div
                className="pointer-events-none absolute -right-8 -top-8 h-28 w-28 rounded-full opacity-30 blur-2xl transition-opacity group-hover:opacity-70"
                style={{ background: link.accent }}
              />
              <div className="pointer-events-none absolute inset-0 diagonal-pattern opacity-25" />
              <div className="relative flex items-start justify-between">
                <span
                  className="flex h-11 w-11 items-center justify-center rounded-2xl border border-white/15 bg-black/40 backdrop-blur transition-transform group-hover:scale-110"
                  style={{ color: link.accent }}
                >
                  <link.icon className="h-5 w-5" />
                </span>
                <span className="text-[9px] font-bold uppercase tracking-[0.22em] text-white/40">
                  {link.kicker}
                </span>
              </div>
              <div className="relative">
                <p className="font-display text-lg font-extrabold text-white">{link.title}</p>
                <p className="mt-0.5 line-clamp-2 text-[11px] text-white/55">{link.text}</p>
              </div>
              <ChevronRight className="absolute bottom-4 right-4 h-4 w-4 text-white/45 transition-transform group-hover:translate-x-1" />
            </Link>
          </motion.div>
        ))}
      </motion.div>

      {/* Featured game + quests */}
      <div className="grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <section className="premium-panel relative overflow-hidden rounded-3xl">
          <div className="relative flex h-full min-h-64 flex-col justify-end p-5 sm:p-7">
            <GameCover code={featuredCode} fill />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/55 to-transparent" />
            <div className="relative">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="gold" dot>
                  Featured game
                </Badge>
                <span className="rounded-full border border-white/10 bg-black/35 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                  {featuredMeta?.category === 'reaction'
                    ? 'Реакция'
                    : featuredMeta?.category === 'squad'
                      ? 'Состав'
                      : 'Знания'}
                </span>
              </div>
              <h2 className="mt-3 font-display text-3xl font-extrabold text-white sm:text-4xl">
                {featuredMeta?.title}
              </h2>
              <p className="mt-2 max-w-md text-sm text-white/65">
                {featuredMeta?.description}
              </p>
              <div className="mt-5 flex flex-wrap items-center gap-3">
                <Link to={featuredMeta?.route ?? '/app/games'}>
                  <Button leftIcon={<Flame className="h-4 w-4" />}>Запустить</Button>
                </Link>
                <span className="text-[11px] text-white/45">
                  {formatNumber(
                    myRating?.games.find((game) => game.game_code === featuredCode)?.rating,
                  )}{' '}
                  рейтинг режима
                </span>
              </div>
            </div>
          </div>
        </section>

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
              Все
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
                const percent = Math.min(100, (quest.progress / quest.target_value) * 100);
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
      </div>

      {/* Profile strip */}
      <section className="metal-panel relative overflow-hidden rounded-3xl p-5">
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
              <p className="text-[9px] uppercase tracking-wide text-text-muted">Место</p>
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

      {/* Featured players */}
      <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
        <div className="mb-4 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gold/10 text-gold">
              <Sparkles className="h-4 w-4" />
            </span>
            <h2 className="text-base font-bold text-text-primary">Лучшие карточки</h2>
          </div>
          <Link
            to="/app/club/collection"
            className="flex items-center gap-1 text-xs font-semibold text-accent-primary hover:underline"
          >
            Вся коллекция
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
        {featuredCards.length === 0 ? (
          <div className="flex flex-col items-start gap-3 rounded-2xl border border-dashed border-border bg-bg-secondary/50 p-5 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-semibold text-text-primary">
                Коллекция пока пуста
              </p>
              <p className="mt-1 text-xs text-text-secondary">
                Открой первый пак — и здесь появятся твои лучшие футболисты.
              </p>
            </div>
            <Link to="/app/shop/packs">
              <Button size="sm" leftIcon={<ShoppingBag className="h-4 w-4" />}>
                В магазин
              </Button>
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {featuredCards.map((userCard, index) => (
              <motion.div
                key={userCard.id}
                initial={reduceMotion ? false : { opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
              >
                <PlayerCard
                  card={userCard.card}
                  size="sm"
                  onClick={() => navigate(`/app/club/cards/${userCard.id}`)}
                />
              </motion.div>
            ))}
          </div>
        )}
      </section>

      {/* Lower grid */}
      <div className="grid gap-5 xl:grid-cols-[1.15fr_0.85fr]">
        <div className="space-y-5">
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue/10 text-blue">
                  <Gamepad2 className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">Игровые режимы</h2>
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
                    className="group relative flex h-36 flex-col justify-end overflow-hidden rounded-2xl border border-white/10 p-3 transition-all hover:-translate-y-0.5 hover:border-white/25"
                  >
                    <GameCover code={code} fill />
                    <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-bg-primary/95 via-bg-primary/35 to-transparent" />
                    <span className="relative text-xs font-bold text-white">{meta.short}</span>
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
        </div>

        <div className="space-y-5">
          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="pointer-events-none absolute -right-6 -top-10 h-32 w-32 rounded-full bg-blue/10 blur-2xl" />
            <div className="relative mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-blue/10 text-blue">
                  <Trophy className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">Топ игроков</h2>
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

          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gold/10 text-gold">
                  <Award className="h-4 w-4" />
                </span>
                <h2 className="text-base font-bold text-text-primary">Достижения</h2>
              </div>
              <Link
                to="/app/achievements"
                className="text-xs font-semibold text-accent-primary hover:underline"
              >
                Все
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

          <section className="premium-panel relative overflow-hidden rounded-3xl p-5">
            <div className="mb-4 flex items-center gap-2">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-purple/10 text-purple">
                <Users className="h-4 w-4" />
              </span>
              <h2 className="text-base font-bold text-text-primary">Статистика по играм</h2>
            </div>
            {statsLoading || !statistics ? (
              <Skeleton className="h-40" />
            ) : statistics.games.length === 0 ? (
              <p className="text-sm text-text-secondary">
                Сыграйте первую игру, чтобы увидеть статистику.
              </p>
            ) : (
              <div className="space-y-2">
                {statistics.games.slice(0, 4).map((game) => (
                  <div
                    key={game.game_code}
                    className="flex items-center justify-between rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-text-primary">
                        {GAME_META[game.game_code]?.title ?? titleCase(game.game_code)}
                      </p>
                      <p className="text-[10px] text-text-muted">
                        {game.games_played} игр · лучший {formatNumber(game.best_score)}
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
