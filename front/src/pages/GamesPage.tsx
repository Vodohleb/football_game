import { useQuery } from '@tanstack/react-query';
import { motion, useReducedMotion } from 'framer-motion';
import {
  ArrowRight,
  Coins,
  Gamepad2,
  Play,
  Sparkles,
  Swords,
  Trophy,
  Users,
} from 'lucide-react';
import { useState, type CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import { GameCover } from '@/components/games/GameCover';
import { GameIcon } from '@/components/games/GameIcon';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageHeader } from '@/components/ui/PageHeader';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import {
  GAME_CATEGORIES,
  GAME_META,
  GAME_ORDER,
  type GameCategory,
} from '@/constants/games';
import { PALETTE } from '@/constants/palette';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { gameService } from '@/services/gameService';
import { ratingService } from '@/services/ratingService';
import { useAuthStore } from '@/stores/authStore';
import { bestScoreKey, useUserStore } from '@/stores/userStore';
import { formatNumber } from '@/utils/format';
import { fadeUp, staggerContainer } from '@/utils/motion';

const CATEGORY_LABEL: Record<GameCategory, string> = {
  all: 'Все игры',
  knowledge: 'Знания',
  reaction: 'Реакция',
  squad: 'Состав',
};

const DIFFICULTY_STYLE: Record<
  string,
  { filled: number; color: string }
> = {
  'Лёгкая': { filled: 1, color: PALETTE.emerald },
  'Средняя': { filled: 2, color: PALETTE.blue },
  'Сложная': { filled: 3, color: PALETTE.gold },
  'Эксперт': { filled: 4, color: PALETTE.red },
};

function DifficultyMeter({
  level,
  scale = 3,
}: {
  level: string;
  scale?: number;
}) {
  const style = DIFFICULTY_STYLE[level] ?? DIFFICULTY_STYLE['Средняя'];
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 backdrop-blur"
      style={{
        borderColor: `${style.color}55`,
        background: `${style.color}1f`,
      }}
      title={`Сложность: ${level}`}
    >
      <span className="flex items-end gap-[2px]" aria-hidden>
        {Array.from({ length: scale }, (_, index) => index + 1).map((bar) => (
          <span
            key={bar}
            className="w-[3px] rounded-sm transition-colors"
            style={{
              height: 3 + bar * 2,
              background:
                bar <= style.filled
                  ? style.color
                  : 'rgba(255,255,255,0.2)',
            }}
          />
        ))}
      </span>
      <span
        className="text-[8px] font-bold uppercase tracking-[0.14em]"
        style={{ color: style.color }}
      >
        {level}
      </span>
    </span>
  );
}

export default function GamesPage() {
  useDocumentTitle('Мини-игры');
  const reduceMotion = useReducedMotion();
  const [category, setCategory] = useState<GameCategory>('all');
  const recentGameCodes = useUserStore((state) => state.recentGameCodes);
  const bestScores = useUserStore((state) => state.bestScores);
  const userId = useAuthStore((state) => state.user?.id);

  const { data: games, isLoading } = useQuery({
    queryKey: ['games'],
    queryFn: gameService.list,
    staleTime: 60_000,
  });
  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });

  const activeCodes = new Set(games?.map((game) => game.code) ?? []);
  const visibleGames = GAME_ORDER.filter((code) => {
    if (!GAME_META[code]) {
      return false;
    }
    if (category !== 'all' && GAME_META[code].category !== category) {
      return false;
    }
    return games === undefined || activeCodes.has(code);
  });
  const heroCode = visibleGames[0] ?? GAME_ORDER[0];
  const heroMeta = GAME_META[heroCode];
  const heroRating = myRating?.games.find((game) => game.game_code === heroCode);

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Игровые режимы"
        title="Арена мини-игр"
        subtitle="Шесть футбольных испытаний: проверьте знания, реакцию и умение собирать состав."
        actions={
          <Link to="/app/competitions">
            <Button variant="secondary" leftIcon={<Swords className="h-4 w-4" />}>
              PvP-соревнования
            </Button>
          </Link>
        }
      />

      {/* Cinematic catalogue hero */}
      <section
        className="premium-panel relative min-h-[400px] overflow-hidden rounded-[2rem]"
        style={{ '--game-accent': heroMeta.accentColor } as CSSProperties}
      >
        <GameCover code={heroCode} fill showGlyph={false} />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/62 to-bg-primary/10" />
        <span className="game-card__accent pointer-events-none absolute inset-x-0 top-0 z-20 h-[2px]" />
        <div
          className="pointer-events-none absolute -left-24 -top-24 h-80 w-80 rounded-full blur-3xl animate-spotlight"
          style={{ background: `${heroMeta.accentColor}26` }}
        />
        <div className="relative flex h-full min-h-[400px] flex-col justify-center gap-5 p-6 sm:p-9 lg:p-12">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success" dot>
              Каталог игр
            </Badge>
            <span className="rounded-full border border-white/15 bg-black/40 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-white/70 backdrop-blur">
              Featured · {CATEGORY_LABEL[heroMeta.category]}
            </span>
          </div>
          <div className="max-w-2xl">
            <h2 className="font-display text-4xl font-extrabold leading-[1.02] text-white text-shadow-hero sm:text-5xl lg:text-6xl">
              {heroMeta.title}
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/75 sm:text-base">
              {heroMeta.description}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link to={heroMeta.route}>
              <Button
                size="lg"
                leftIcon={<Play className="h-4 w-4 fill-current" />}
                className="shadow-glow-emerald"
              >
                Запустить режим
              </Button>
            </Link>
            <div className="flex items-center gap-2">
              {heroMeta.modes.map((mode) => (
                <span
                  key={mode.value}
                  className="rounded-full border border-white/15 bg-black/35 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide text-white/70 backdrop-blur"
                >
                  {mode.label}
                </span>
              ))}
            </div>
          </div>
          <div className="grid max-w-md grid-cols-3 gap-2">
            {[
              { label: 'Рейтинг', value: heroRating?.rating ? formatNumber(heroRating.rating) : '—' },
              { label: 'Матчи', value: heroRating?.matches_played ?? 0 },
              {
                label: 'Рекорд',
                value:
                  userId && bestScores[bestScoreKey(userId, heroCode)] !== undefined
                    ? formatNumber(bestScores[bestScoreKey(userId, heroCode)])
                    : '—',
              },
            ].map((stat) => (
              <div
                key={stat.label}
                className="rounded-2xl border border-white/15 bg-black/40 px-3 py-2 backdrop-blur"
              >
                <p className="font-score text-lg font-bold text-white">{stat.value}</p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/50">
                  {stat.label}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <Tabs
        items={GAME_CATEGORIES.map((item) => ({
          value: item.value,
          label: item.label,
        }))}
        value={category}
        onChange={setCategory}
        scrollable
        className="w-fit max-w-full"
      />

      {isLoading ? (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-96" />
          ))}
        </div>
      ) : (
        <motion.div
          variants={reduceMotion ? undefined : staggerContainer(0.05)}
          initial={reduceMotion ? false : 'hidden'}
          animate="show"
          className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3"
        >
          {visibleGames.map((code) => {
            const meta = GAME_META[code];
            const rating = myRating?.games.find((game) => game.game_code === code);
            const best = userId ? bestScores[bestScoreKey(userId, code)] : undefined;
            const isNew = !recentGameCodes.includes(code) && !rating?.matches_played;
            const stats = [
              {
                label: 'Рейтинг',
                value: rating?.rating ? formatNumber(rating.rating) : '—',
                tone: 'text-text-primary',
              },
              {
                label: 'Игр',
                value: rating?.matches_played ?? 0,
                tone: 'text-text-primary',
              },
              {
                label: 'Рекорд',
                value: best === undefined ? '—' : formatNumber(best),
                tone: 'text-gold',
              },
            ];
            return (
              <motion.div
                key={code}
                variants={fadeUp}
                style={{ '--game-accent': meta.accentColor } as CSSProperties}
                className="game-card group relative flex flex-col overflow-hidden rounded-[1.85rem] border border-white/10 hover:-translate-y-1.5"
              >
                <span className="game-card__accent pointer-events-none absolute inset-x-0 top-0 z-40 h-[2px]" />
                <GameCover code={code} className="h-72 shrink-0 sm:h-80">
                  <div className="absolute inset-x-0 top-0 flex items-start justify-between gap-2 p-4">
                    <Badge className="border-white/25 bg-black/50 text-white backdrop-blur">
                      {CATEGORY_LABEL[meta.category]}
                    </Badge>
                    <DifficultyMeter level={meta.difficulty} />
                  </div>
                  <div className="absolute inset-x-0 bottom-0 p-4 sm:p-5">
                    <div className="flex items-end justify-between gap-3">
                      <div className="min-w-0">
                        {recentGameCodes.includes(code) || isNew ? (
                          <div className="mb-2 flex flex-wrap gap-1.5">
                            {recentGameCodes.includes(code) && (
                              <Badge variant="success" dot>
                                Недавно
                              </Badge>
                            )}
                            {isNew && (
                              <Badge variant="gold" dot>
                                Новое
                              </Badge>
                            )}
                          </div>
                        ) : null}
                        <h2 className="font-display text-2xl font-extrabold leading-tight text-white drop-shadow-[0_2px_14px_rgba(0,0,0,0.65)] transition-transform duration-500 group-hover:-translate-y-0.5 sm:text-[1.7rem]">
                          {meta.title}
                        </h2>
                        <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed text-white/75">
                          {meta.description}
                        </p>
                      </div>
                      <GameIcon code={code} size="lg" className="shrink-0" />
                    </div>
                  </div>
                </GameCover>
                <span className="card-sheen pointer-events-none absolute inset-y-0 -left-1/3 z-30 w-2/3" />

                <div className="flex flex-1 flex-col p-4 sm:p-5">
                  <div className="grid grid-cols-3 divide-x divide-border/70 overflow-hidden rounded-xl border border-border/80 bg-bg-secondary/70">
                    {stats.map((stat) => (
                      <div key={stat.label} className="px-2 py-2 text-center">
                        <p className={`font-score text-sm font-bold ${stat.tone}`}>
                          {stat.value}
                        </p>
                        <p className="text-[9px] font-semibold uppercase tracking-[0.14em] text-text-muted">
                          {stat.label}
                        </p>
                      </div>
                    ))}
                  </div>

                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                    {meta.modes.map((mode) => (
                      <span
                        key={mode.value}
                        className="rounded-full border border-border-strong/80 bg-white/[0.035] px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-text-secondary"
                      >
                        {mode.label}
                      </span>
                    ))}
                    <span className="ml-auto flex items-center gap-1 text-[10px] font-semibold text-text-muted">
                      <Sparkles className="h-3 w-3" style={{ color: meta.accentColor }} />
                      Solo
                    </span>
                  </div>

                  <Link to={meta.route} className="mt-auto block pt-4">
                    <Button
                      fullWidth
                      size="lg"
                      leftIcon={<Play className="h-4 w-4 fill-current" />}
                      rightIcon={
                        <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1" />
                      }
                      className="group-hover:shadow-glow-emerald"
                    >
                      Играть
                    </Button>
                  </Link>
                </div>
              </motion.div>
            );
          })}
          {visibleGames.length === 0 && (
            <div className="col-span-full rounded-3xl border border-dashed border-border bg-bg-card/50 px-6 py-14 text-center">
              <Gamepad2 className="mx-auto h-9 w-9 text-text-muted" />
              <p className="mt-3 text-sm font-semibold text-text-primary">
                В этой категории пока нет игр
              </p>
            </div>
          )}
        </motion.div>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          {
            icon: Coins,
            title: 'Монеты за игру',
            text: 'Награда рассчитывается сервером по итогам сессии.',
          },
          {
            icon: Sparkles,
            title: 'XP и уровни',
            text: 'Опыт повышает уровень и открывает новые возможности.',
          },
          {
            icon: Trophy,
            title: 'Рейтинг режима',
            text: 'Результаты попадают в общие и игровые таблицы лидеров.',
          },
        ].map((item) => (
          <div key={item.title} className="premium-panel rounded-2xl p-4">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-primary/10 text-accent-primary">
              <item.icon className="h-4.5 w-4.5" />
            </span>
            <p className="mt-3 text-sm font-bold text-text-primary">{item.title}</p>
            <p className="mt-1 text-xs text-text-secondary">{item.text}</p>
          </div>
        ))}
      </div>

      <section className="premium-panel relative overflow-hidden rounded-3xl p-5 sm:p-6">
        <div className="pointer-events-none absolute -right-10 -top-16 h-56 w-56 rounded-full bg-blue/10 blur-3xl" />
        <div className="relative flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-blue/30 bg-blue/10 text-blue">
              <Users className="h-6 w-6" />
            </span>
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-blue">
                PvP-арена
              </p>
              <p className="mt-1 text-lg font-extrabold text-text-primary">
                Сразись с живым соперником
              </p>
              <p className="mt-1 max-w-lg text-xs text-text-secondary">
                Быстрый матч или комната по коду: пенальти и футбольная викторина
                с ELO-рейтингом и таймером раунда.
              </p>
            </div>
          </div>
          <Link to="/app/competitions">
            <Button variant="secondary" rightIcon={<ArrowRight className="h-4 w-4" />}>
              К соревнованиям
            </Button>
          </Link>
        </div>
      </section>
    </div>
  );
}
