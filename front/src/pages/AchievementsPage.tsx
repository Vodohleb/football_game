import { useQuery } from '@tanstack/react-query';
import {
  Award,
  CheckCircle2,
  Coins,
  Gamepad2,
  Layers,
  Lock,
  PackageOpen,
  Sparkles,
  Target,
  Trophy,
  Zap,
} from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { achievementService } from '@/services/achievementService';
import type { Achievement, AchievementProgress } from '@/types/api';
import { cn } from '@/utils/cn';
import { formatDate, formatNumber } from '@/utils/format';

type TabValue = 'all' | 'mine';
type Category = 'all' | 'games' | 'score' | 'packs' | 'pvp';

const CATEGORIES: Record<
  Exclude<Category, 'all'>,
  {
    label: string;
    short: string;
    icon: typeof Gamepad2;
    accent: string;
    surface: string;
  }
> = {
  games: {
    label: 'Игры',
    short: 'Сыграно игр',
    icon: Gamepad2,
    accent: '#35e3a0',
    surface: 'linear-gradient(145deg, rgba(72,213,151,0.16), rgba(0,0,0,0.25))',
  },
  score: {
    label: 'Очки',
    short: 'Набрано очков',
    icon: Target,
    accent: '#5ba7ff',
    surface: 'linear-gradient(145deg, rgba(77,158,255,0.16), rgba(0,0,0,0.25))',
  },
  packs: {
    label: 'Паки',
    short: 'Открыто паков',
    icon: PackageOpen,
    accent: '#ffd166',
    surface: 'linear-gradient(145deg, rgba(242,199,106,0.16), rgba(0,0,0,0.25))',
  },
  pvp: {
    label: 'PvP',
    short: 'Победы в PvP',
    icon: Trophy,
    accent: '#b18cff',
    surface: 'linear-gradient(145deg, rgba(166,122,245,0.18), rgba(0,0,0,0.25))',
  },
};

function categoryFor(conditionType: string): Exclude<Category, 'all'> {
  if (conditionType === 'GAMES_PLAYED') {
    return 'games';
  }
  if (conditionType === 'SCORE_POINTS') {
    return 'score';
  }
  if (conditionType === 'PACKS_OPENED') {
    return 'packs';
  }
  if (conditionType === 'PVP_WINS') {
    return 'pvp';
  }
  return 'score';
}

function AchievementCard({
  achievement,
  progress,
  unlockedAt,
}: {
  achievement: Achievement;
  progress?: AchievementProgress;
  unlockedAt?: string;
}) {
  const category = categoryFor(achievement.condition_type);
  const config = CATEGORIES[category];
  const Icon = config.icon;
  const isUnlocked = Boolean(unlockedAt);
  const current = isUnlocked
    ? achievement.condition_value
    : progress?.current_value ?? 0;
  const target = achievement.condition_value || 1;
  const percent = isUnlocked
    ? 100
    : Math.min(100, progress?.progress_percent ?? (current / target) * 100);

  return (
    <div
      className={cn(
        'premium-panel relative overflow-hidden rounded-3xl p-4 transition-transform duration-300 hover:-translate-y-0.5',
        isUnlocked ? 'border-gold/40' : 'border-border',
      )}
    >
      <div
        className="pointer-events-none absolute -right-10 -top-12 h-32 w-32 rounded-full blur-2xl"
        style={{
          background: isUnlocked ? 'rgba(242,199,106,0.18)' : `${config.accent}14`,
        }}
      />
      <div className="relative flex items-start justify-between gap-3">
        <span
          className="flex h-12 w-12 items-center justify-center rounded-2xl border"
          style={{
            color: isUnlocked ? '#ffd166' : config.accent,
            borderColor: isUnlocked ? 'rgba(242,199,106,0.35)' : `${config.accent}33`,
            background: isUnlocked
              ? 'linear-gradient(145deg, rgba(242,199,106,0.2), rgba(0,0,0,0.25))'
              : config.surface,
            boxShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 12px 24px -16px ${config.accent}88`,
          }}
        >
          {isUnlocked ? (
            <Trophy className="h-6 w-6" />
          ) : (
            <Icon className="h-5 w-5" />
          )}
        </span>
        <div className="flex flex-col items-end gap-1">
          {isUnlocked ? (
            <Badge variant="success">
              <CheckCircle2 className="h-3 w-3" />
              Открыто
            </Badge>
          ) : (
            <Badge variant="default">
              <Lock className="h-3 w-3" />
              Закрыто
            </Badge>
          )}
          <span className="text-[9px] font-bold uppercase tracking-[0.16em] text-text-muted">
            {config.label}
          </span>
        </div>
      </div>

      <h3
        className={cn(
          'relative mt-3 font-display text-base font-bold',
          isUnlocked ? 'text-text-primary' : 'text-text-secondary',
        )}
      >
        {achievement.title}
      </h3>
      <p className="relative mt-1 min-h-9 text-xs text-text-secondary">
        {achievement.description ?? 'Особое достижение платформы'}
      </p>

      <div className="relative mt-3 rounded-xl border border-border/70 bg-bg-secondary/60 px-3 py-2">
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-text-muted">{config.short}</span>
          <span className="font-score font-bold text-text-primary">
            {formatNumber(current)} / {formatNumber(target)}
          </span>
        </div>
        <ProgressBar
          value={percent}
          max={100}
          className="mt-1.5"
          barClassName={
            isUnlocked
              ? 'from-gold/70 to-gold'
              : 'from-accent-secondary to-accent-primary'
          }
        />
      </div>

      <div className="relative mt-3 flex items-center justify-between border-t border-border pt-3 text-xs">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1 font-semibold text-gold">
            <Coins className="h-3.5 w-3.5" />
            {formatNumber(achievement.reward_coins)}
          </span>
          <span className="flex items-center gap-1 text-text-secondary">
            <Zap className="h-3.5 w-3.5 text-accent-primary" />
            {formatNumber(achievement.reward_xp)}
          </span>
        </div>
        <span className="text-[10px] text-text-muted">
          {unlockedAt
            ? formatDate(unlockedAt)
            : progress
              ? `${Math.round(percent)}%`
              : '—'}
        </span>
      </div>
    </div>
  );
}

export default function AchievementsPage() {
  useDocumentTitle('Достижения');
  const [tab, setTab] = useState<TabValue>('all');
  const [category, setCategory] = useState<Category>('all');

  const allQuery = useQuery({
    queryKey: ['achievements'],
    queryFn: achievementService.list,
    staleTime: 5 * 60_000,
  });
  const mineQuery = useQuery({
    queryKey: ['achievements', 'me'],
    queryFn: achievementService.mine,
  });
  const progressQuery = useQuery({
    queryKey: ['achievements', 'me', 'progress'],
    queryFn: achievementService.progress,
  });

  const achievements = allQuery.data ?? [];
  const unlocked = new Map(
    (mineQuery.data ?? []).map((item) => [item.code, item]),
  );
  const progress = new Map(
    (progressQuery.data ?? []).map((item) => [item.code, item]),
  );
  const visible = achievements.filter((achievement) => {
    if (tab === 'mine' && !unlocked.has(achievement.code)) {
      return false;
    }
    if (
      category !== 'all' &&
      categoryFor(achievement.condition_type) !== category
    ) {
      return false;
    }
    return true;
  });

  const completion =
    achievements.length > 0
      ? Math.round((unlocked.size / achievements.length) * 100)
      : 0;
  const earnedCoins = [...unlocked.values()].reduce(
    (sum, item) => sum + item.reward_coins,
    0,
  );
  const earnedXp = [...unlocked.values()].reduce(
    (sum, item) => sum + item.reward_xp,
    0,
  );
  const next = achievements
    .filter((achievement) => !unlocked.has(achievement.code))
    .map((achievement) => ({
      achievement,
      progress: progress.get(achievement.code),
    }))
    .filter((item) => item.progress)
    .sort(
      (a, b) =>
        (b.progress?.progress_percent ?? 0) -
        (a.progress?.progress_percent ?? 0),
    )[0];

  const categoryCounts = (Object.keys(CATEGORIES) as Array<
    Exclude<Category, 'all'>
  >).reduce(
    (counts, key) => {
      counts[key] = achievements.filter(
        (achievement) => categoryFor(achievement.condition_type) === key,
      ).length;
      return counts;
    },
    {} as Record<Exclude<Category, 'all'>, number>,
  );

  return (
    <div className="space-y-5">
      <section className="tunnel-banner noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-bg-primary/20" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-gold/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/4 top-0 h-64 w-64 rounded-full bg-purple/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.25fr_0.75fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="gold" dot>
                Прогресс
              </Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                Достижения платформы
              </span>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              Зал <span className="text-gradient-gold">достижений</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Играйте, открывайте паки и побеждайте в PvP. Каждое достижение
              выдаёт монеты и опыт, а прогресс проверяется сервером.
            </p>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/games">
                <Button size="lg" leftIcon={<Gamepad2 className="h-4 w-4" />}>
                  К играм
                </Button>
              </Link>
              <Link to="/app/shop/packs">
                <Button
                  size="lg"
                  variant="secondary"
                  leftIcon={<PackageOpen className="h-4 w-4" />}
                >
                  Открыть пак
                </Button>
              </Link>
            </div>

            <div className="mt-6 grid grid-cols-3 gap-2.5">
              {[
                {
                  icon: CheckCircle2,
                  value: `${unlocked.size} / ${achievements.length}`,
                  label: 'Открыто',
                  color: '#35e3a0',
                },
                {
                  icon: Coins,
                  value: formatNumber(earnedCoins),
                  label: 'Монет',
                  color: '#ffd166',
                },
                {
                  icon: Sparkles,
                  value: formatNumber(earnedXp),
                  label: 'XP',
                  color: '#b18cff',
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

          <div className="flex flex-col items-center gap-4">
            <div
              className="relative flex h-36 w-36 items-center justify-center rounded-full p-1.5"
              style={{
                background: `conic-gradient(#ffd166 ${completion}%, rgba(255,255,255,0.08) 0)`,
              }}
            >
              <div className="flex h-full w-full flex-col items-center justify-center rounded-full border border-white/10 bg-bg-primary/90 backdrop-blur">
                <span className="font-score text-3xl font-bold text-white">
                  {completion}%
                </span>
                <span className="text-[9px] font-bold uppercase tracking-[0.18em] text-white/45">
                  Коллекция
                </span>
              </div>
            </div>
            {next?.progress ? (
              <div className="w-full max-w-xs rounded-2xl border border-white/10 bg-black/30 px-3 py-2.5 backdrop-blur">
                <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-white/45">
                  Следующая цель
                </p>
                <p className="mt-1 truncate text-xs font-bold text-white">
                  {next.achievement.title}
                </p>
                <div className="mt-2 flex items-center justify-between text-[10px] text-white/55">
                  <span>
                    {next.progress.current_value} /{' '}
                    {next.progress.target_value}
                  </span>
                  <span>{Math.round(next.progress.progress_percent)}%</span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-gold/70 to-gold"
                    style={{ width: `${next.progress.progress_percent}%` }}
                  />
                </div>
              </div>
            ) : (
              <div className="w-full max-w-xs rounded-2xl border border-white/10 bg-black/30 px-3 py-2.5 text-center text-[11px] text-white/55 backdrop-blur">
                Все доступные достижения открыты
              </div>
            )}
          </div>
        </div>
      </section>

      <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <Tabs
          items={[
            { value: 'all', label: 'Все достижения', count: achievements.length },
            { value: 'mine', label: 'Мои', count: unlocked.size },
          ]}
          value={tab}
          onChange={(value) => setTab(value as TabValue)}
          className="w-fit"
        />
        <div className="no-scrollbar flex gap-1.5 overflow-x-auto">
          <button
            type="button"
            onClick={() => setCategory('all')}
            className={cn(
              'flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors',
              category === 'all'
                ? 'border-accent-primary/40 bg-accent-primary/10 text-accent-primary'
                : 'border-border bg-bg-card text-text-secondary hover:text-text-primary',
            )}
          >
            <Layers className="h-3.5 w-3.5" />
            Все · {achievements.length}
          </button>
          {(Object.keys(CATEGORIES) as Array<Exclude<Category, 'all'>>).map(
            (key) => {
              const config = CATEGORIES[key];
              const Icon = config.icon;
              const active = category === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => setCategory(key)}
                  className={cn(
                    'flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-semibold transition-colors',
                    active
                      ? 'border-white/20 bg-white/10 text-text-primary'
                      : 'border-border bg-bg-card text-text-secondary hover:text-text-primary',
                  )}
                >
                  <Icon
                    className="h-3.5 w-3.5"
                    style={{ color: active ? config.accent : undefined }}
                  />
                  {config.label} · {categoryCounts[key]}
                </button>
              );
            },
          )}
        </div>
      </div>

      {allQuery.isLoading || mineQuery.isLoading || progressQuery.isLoading ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton key={index} className="h-56" />
          ))}
        </div>
      ) : allQuery.isError ? (
        <ErrorState error={allQuery.error} onRetry={() => allQuery.refetch()} />
      ) : visible.length === 0 ? (
        <EmptyState
          icon={<Award className="h-6 w-6" />}
          title={
            tab === 'mine' ? 'Пока нет открытых достижений' : 'Достижений нет'
          }
          description={
            tab === 'mine'
              ? 'Сыграйте первую игру, чтобы открыть первое достижение.'
              : 'Достижения появятся после настройки платформы.'
          }
        />
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {visible.map((achievement) => {
            const mine = unlocked.get(achievement.code);
            return (
              <AchievementCard
                key={achievement.code}
                achievement={achievement}
                progress={progress.get(achievement.code)}
                unlockedAt={mine?.unlocked_at}
              />
            );
          })}
        </div>
      )}

      <div className="premium-panel flex items-start gap-3 rounded-2xl p-4">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-gold/10 text-gold">
          <Award className="h-5 w-5" />
        </span>
        <div className="text-xs text-text-secondary">
          <p className="text-sm font-semibold text-text-primary">
            Условия проверяются сервером
          </p>
          <p className="mt-1">
            Прогресс достижений пересчитывается после игровых событий и
            открытия паков. Награды начисляются через общий Reward Service и
            выдаются только один раз.
          </p>
        </div>
      </div>
    </div>
  );
}
