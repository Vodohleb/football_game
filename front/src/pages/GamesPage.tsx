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
import { useState } from 'react';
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

const DIFFICULTY_LEVEL: Record<string, number> = {
  'Лёгкая': 1,
  'Средняя': 2,
  'Сложная': 3,
};

function DifficultyMeter({ level }: { level: string }) {
  const filled = DIFFICULTY_LEVEL[level] ?? 2;
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border border-white/15 bg-black/45 px-2 py-0.5 backdrop-blur"
      title={`Сложность: ${level}`}
    >
      <span className="flex items-end gap-[2px]" aria-hidden>
        {[1, 2, 3].map((bar) => (
          <span
            key={bar}
            className="w-[3px] rounded-sm transition-colors"
            style={{
              height: 3 + bar * 2,
              background:
                bar <= filled ? 'rgba(255,255,255,0.85)' : 'rgba(255,255,255,0.18)',
            }}
          />
        ))}
      </span>
      <span className="text-[8px] font-bold uppercase tracking-[0.14em] text-white/65">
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
      <section className="premium-panel relative min-h-[360px] overflow-hidden rounded-[2rem]">
        <GameCover code={heroCode} fill showGlyph={false} />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/98 via-bg-primary/72 to-bg-primary/20" />
        <div className="pointer-events-none absolute -left-24 -top-24 h-80 w-80 rounded-full bg-accent-primary/15 blur-3xl animate-spotlight" />
        <div className="relative flex h-full min-h-[360px] flex-col justify-center gap-5 p-6 sm:p-9">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="success" dot>
              Каталог игр
            </Badge>
            <span className="rounded-full border border-white/10 bg-black/35 px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.18em] text-white/60 backdrop-blur">
              Featured · {CATEGORY_LABEL[heroMeta.category]}
            </span>
          </div>
          <div className="max-w-2xl">
            <h2 className="font-display text-4xl font-extrabold leading-[1.02] text-white text-shadow-hero sm:text-5xl">
              {heroMeta.title}
            </h2>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-white/65 sm:text-base">
              {heroMeta.description}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Link to={heroMeta.route}>
              <Button size="lg" leftIcon={<Play className="h-4 w-4 fill-current" />}>
                Запустить режим
              </Button>
            </Link>
            <div className="flex items-center gap-2">
              {heroMeta.modes.map((mode) => (
                <span
                  key={mode.value}
                  className="rounded-full border border-white/10 bg-black/30 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide text-white/55 backdrop-blur"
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
                className="rounded-2xl border border-white/10 bg-black/30 px-3 py-2 backdrop-blur"
              >
                <p className="font-score text-lg font-bold text-white">{stat.value}</p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/40">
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
            return (
              <motion.div
                key={code}
                variants={fadeUp}
                className="group relative flex flex-col overflow-hidden rounded-[1.75rem] border border-white/10 bg-bg-card shadow-[0_34px_70px_-44px_rgba(0,0,0,1)] transition-[border-color,transform,box-shadow] duration-300 hover:-translate-y-1.5 hover:border-white/25 hover:shadow-[0_48px_90px_-46px_rgba(0,0,0,1)]"
              >
                <GameCover code={code} className="h-60 shrink-0 sm:h-64">
                  <div className="absolute inset-x-0 top-0 flex items-start justify-between gap-2 p-4">
                    <Badge className="border-white/20 bg-black/45 text-white backdrop-blur">
                      {CATEGORY_LABEL[meta.category]}
                    </Badge>
                    <DifficultyMeter level={meta.difficulty} />
                  </div>
                  <div className="absolute inset-x-0 bottom-0 p-4">
                    <div className="flex items-end justify-between gap-2">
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
                        <h2 className="font-display text-2xl font-extrabold leading-tight text-white drop-shadow transition-transform duration-500 group-hover:-translate-y-0.5">
                          {meta.title}
                        </h2>
                        <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-white/65">
                          {meta.description}
                        </p>
                      </div>
                      <GameIcon code={code} size="lg" className="shrink-0" />
                    </div>
                  </div>
                </GameCover>
                <span className="card-sheen pointer-events-none absolute inset-y-0 -left-1/3 z-30 w-2/3" />

                <div className="flex flex-1 flex-col p-4">
                  <div className="grid grid-cols-3 gap-2 rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2.5">
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">Рейтинг</p>
                      <p className="font-score text-sm font-bold text-text-primary">
                        {rating?.rating ? formatNumber(rating.rating) : '—'}
                      </p>
                    </div>
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">Игр</p>
                      <p className="font-score text-sm font-bold text-text-primary">
                        {rating?.matches_played ?? 0}
                      </p>
                    </div>
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">Рекорд</p>
                      <p className="font-score text-sm font-bold text-gold">
                        {best === undefined ? '—' : formatNumber(best)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                    {meta.modes.map((mode) => (
                      <span
                        key={mode.value}
                        className="rounded-full border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-text-secondary"
                      >
                        {mode.label}
                      </span>
                    ))}
                    <span className="ml-auto flex items-center gap-1 text-[10px] text-text-muted">
                      <Sparkles className="h-3 w-3" style={{ color: meta.accentColor }} />
                      Solo
                    </span>
                  </div>

                  <Link to={meta.route} className="mt-4 block">
                    <Button
                      fullWidth
                      variant="secondary"
                      rightIcon={
                        <ArrowRight className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1" />
                      }
                      className="group-hover:border-white/20 group-hover:bg-white/10"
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
