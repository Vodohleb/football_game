import { useQuery } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { ArrowRight, Coins, Gamepad2, Sparkles, Swords, Trophy } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { GameCover } from '@/components/games/GameCover';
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

const CATEGORY_LABEL: Record<GameCategory, string> = {
  all: 'Все игры',
  knowledge: 'Знания',
  reaction: 'Реакция',
  squad: 'Состав',
};

export default function GamesPage() {
  useDocumentTitle('Мини-игры');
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

      <div className="pitch-banner relative overflow-hidden rounded-3xl border border-white/10 px-5 py-6 sm:px-7">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="relative flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-gold/30 bg-gold/10 text-gold shadow-lg shadow-gold/10">
              <Trophy className="h-6 w-6" />
            </span>
            <div>
              <p className="text-[11px] font-bold uppercase tracking-[0.2em] text-gold">
                Соревновательный сезон
              </p>
              <p className="mt-1 text-lg font-extrabold text-text-primary">
                Рейтинг по каждой игре
              </p>
              <p className="mt-1 max-w-md text-xs text-text-secondary">
                Побеждайте, набирайте очки и поднимайтесь в таблицах лидеров по
                каждому режиму. Награды рассчитываются сервером.
              </p>
            </div>
          </div>
          <Link to="/app/leaderboard">
            <Button size="sm" variant="gold" rightIcon={<ArrowRight className="h-3.5 w-3.5" />}>
              Таблицы лидеров
            </Button>
          </Link>
        </div>
      </div>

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
            <Skeleton key={index} className="h-80" />
          ))}
        </div>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
          {visibleGames.map((code, index) => {
            const meta = GAME_META[code];
            const rating = myRating?.games.find(
              (game) => game.game_code === code,
            );
            const best = userId
              ? bestScores[bestScoreKey(userId, code)]
              : undefined;
            return (
              <motion.div
                key={code}
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.045 }}
                className="group relative flex flex-col overflow-hidden rounded-3xl border border-border bg-bg-card shadow-[0_30px_60px_-40px_rgba(0,0,0,1)] transition-[border-color,transform] duration-300 hover:-translate-y-1 hover:border-white/20"
              >
                <GameCover code={code} className="h-44 shrink-0">
                  <div className="absolute inset-x-0 top-0 flex items-start justify-between gap-2 p-4">
                    <Badge
                      className="border-white/20 bg-black/40 text-white backdrop-blur"
                    >
                      {CATEGORY_LABEL[meta.category]}
                    </Badge>
                    <div className="flex flex-col items-end gap-1">
                      {recentGameCodes.includes(code) && (
                        <Badge variant="success" dot>
                          Недавно
                        </Badge>
                      )}
                      <span className="rounded-full border border-white/10 bg-black/40 px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-white/70 backdrop-blur">
                        {meta.difficulty}
                      </span>
                    </div>
                  </div>
                  <div className="absolute inset-x-0 bottom-0 p-4">
                    <h2 className="font-display text-xl font-extrabold leading-tight text-white drop-shadow">
                      {meta.title}
                    </h2>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-white/65">
                      {meta.description}
                    </p>
                  </div>
                </GameCover>

                <div className="flex flex-1 flex-col p-4">
                  <div className="grid grid-cols-3 gap-2 rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2.5">
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">
                        Рейтинг
                      </p>
                      <p className="font-score text-sm font-bold text-text-primary">
                        {rating?.rating ? formatNumber(rating.rating) : '—'}
                      </p>
                    </div>
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">
                        Игр
                      </p>
                      <p className="font-score text-sm font-bold text-text-primary">
                        {rating?.matches_played ?? 0}
                      </p>
                    </div>
                    <div>
                      <p className="text-[9px] uppercase tracking-wide text-text-muted">
                        Рекорд
                      </p>
                      <p className="font-score text-sm font-bold text-gold">
                        {best === undefined ? '—' : formatNumber(best)}
                      </p>
                    </div>
                  </div>

                  <div className="mt-2 flex items-center gap-1.5 text-[10px] text-text-muted">
                    <Sparkles className="h-3 w-3" style={{ color: meta.accentColor }} />
                    {meta.modes.map((mode) => mode.label).join(' · ')}
                  </div>

                  <Link to={meta.route} className="mt-5 block">
                    <Button
                      fullWidth
                      variant="secondary"
                      rightIcon={<ArrowRight className="h-4 w-4" />}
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
        </div>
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
          <div
            key={item.title}
            className="premium-panel rounded-2xl p-4"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-primary/10 text-accent-primary">
              <item.icon className="h-4.5 w-4.5" />
            </span>
            <p className="mt-3 text-sm font-bold text-text-primary">
              {item.title}
            </p>
            <p className="mt-1 text-xs text-text-secondary">{item.text}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
