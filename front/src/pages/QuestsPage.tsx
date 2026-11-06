import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  CalendarDays,
  CheckCircle2,
  ClipboardList,
  Coins,
  Gamepad2,
  Gift,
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
import { Pagination } from '@/components/ui/Pagination';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { Skeleton } from '@/components/ui/Skeleton';
import { Tabs } from '@/components/ui/Tabs';
import { useDocumentTitle } from '@/hooks/useDocumentTitle';
import { questService } from '@/services/questService';
import { notify } from '@/stores/notificationStore';
import { useWalletStore } from '@/stores/walletStore';
import type { Quest } from '@/types/api';
import { cn } from '@/utils/cn';
import { errorMessage } from '@/utils/errors';
import { formatDate, formatNumber } from '@/utils/format';

type TabValue = 'daily' | 'weekly' | 'history';

const STATUS_LABELS: Record<string, string> = {
  AVAILABLE: 'Доступно',
  IN_PROGRESS: 'В процессе',
  COMPLETED: 'Выполнено',
  CLAIMED: 'Получено',
  EXPIRED: 'Истекло',
};

const EVENT_CONFIG: Record<
  string,
  {
    label: string;
    icon: typeof Gamepad2;
    accent: string;
  }
> = {
  PLAY_GAME: {
    label: 'Игры',
    icon: Gamepad2,
    accent: '#48d597',
  },
  SCORE_POINTS: {
    label: 'Очки',
    icon: Target,
    accent: '#4d9eff',
  },
  OPEN_PACK: {
    label: 'Паки',
    icon: PackageOpen,
    accent: '#f2c76a',
  },
  WIN_GAME: {
    label: 'Победы',
    icon: Trophy,
    accent: '#a67af5',
  },
};

function configFor(eventType: string) {
  return (
    EVENT_CONFIG[eventType] ?? {
      label: 'Прогресс',
      icon: Sparkles,
      accent: '#48d597',
    }
  );
}

function QuestCard({
  quest,
  onClaim,
  claiming,
  showClaim = true,
}: {
  quest: Quest;
  onClaim: (id: string) => void;
  claiming: boolean;
  showClaim?: boolean;
}) {
  const percent = Math.min(
    100,
    quest.target_value > 0
      ? (quest.progress / quest.target_value) * 100
      : 0,
  );
  const completed = quest.status === 'COMPLETED';
  const claimed = quest.status === 'CLAIMED';
  const expired = quest.status === 'EXPIRED';
  const config = configFor(quest.event_type);
  const Icon = config.icon;

  return (
    <motion.div
      layout
      className={cn(
        'premium-panel relative overflow-hidden rounded-3xl p-4 transition-transform duration-300 hover:-translate-y-0.5',
        completed && 'border-accent-primary/40',
        (claimed || expired) && 'opacity-80',
      )}
    >
      <div
        className="pointer-events-none absolute -right-10 -top-12 h-32 w-32 rounded-full blur-2xl"
        style={{
          background: completed
            ? 'rgba(72,213,151,0.16)'
            : `${config.accent}12`,
        }}
      />
      <div className="relative flex items-start justify-between gap-3">
        <span
          className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl border"
          style={{
            color: config.accent,
            borderColor: `${config.accent}33`,
            background: `linear-gradient(145deg, ${config.accent}20, rgba(0,0,0,0.25))`,
            boxShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 12px 24px -16px ${config.accent}88`,
          }}
        >
          <Icon className="h-5 w-5" />
        </span>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h3 className="text-sm font-bold text-text-primary">
              {quest.title}
            </h3>
            <Badge
              variant={
                completed
                  ? 'success'
                  : claimed
                    ? 'default'
                    : expired
                      ? 'danger'
                      : quest.status === 'IN_PROGRESS'
                        ? 'info'
                        : 'warning'
              }
            >
              {STATUS_LABELS[quest.status] ?? quest.status}
            </Badge>
          </div>
          <p className="mt-1 text-[11px] font-semibold uppercase tracking-wide text-text-muted">
            {config.label} · {quest.period === 'weekly' ? 'Неделя' : 'День'}
          </p>
          {quest.description && (
            <p className="mt-1 line-clamp-2 text-xs text-text-secondary">
              {quest.description}
            </p>
          )}
        </div>
        <div className="flex shrink-0 flex-col items-end gap-1 text-xs">
          <span className="flex items-center gap-1 font-bold text-gold">
            <Coins className="h-3.5 w-3.5" />
            {formatNumber(quest.reward_coins)}
          </span>
          <span className="flex items-center gap-1 text-text-secondary">
            <Zap className="h-3 w-3 text-accent-primary" />
            {formatNumber(quest.reward_xp)} XP
          </span>
        </div>
      </div>

      <div className="relative mt-3 flex items-center gap-2">
        <ProgressBar value={percent} max={100} className="flex-1" />
        <span className="w-16 text-right font-score text-[11px] text-text-secondary">
          {Math.min(quest.progress, quest.target_value)}/
          {quest.target_value}
        </span>
      </div>

      {(completed || claimed || expired) && (
        <div className="relative mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
          <span className="text-[11px] text-text-muted">
            {claimed
              ? `Получено ${quest.claimed_at ? formatDate(quest.claimed_at) : ''}`
              : completed
                ? `Выполнено ${quest.completed_at ? formatDate(quest.completed_at) : ''}`
                : `Истекло ${quest.claimed_at ? formatDate(quest.claimed_at) : ''}`}
          </span>
          {completed && showClaim && (
            <Button
              size="sm"
              variant="gold"
              loading={claiming}
              onClick={() => onClaim(quest.user_quest_id)}
              leftIcon={<Gift className="h-3.5 w-3.5" />}
            >
              Забрать награду
            </Button>
          )}
          {claimed && (
            <span className="flex items-center gap-1 text-xs font-semibold text-accent-primary">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Награда получена
            </span>
          )}
        </div>
      )}
    </motion.div>
  );
}

export default function QuestsPage() {
  useDocumentTitle('Задания');
  const queryClient = useQueryClient();
  const setBalance = useWalletStore((state) => state.setBalance);
  const [tab, setTab] = useState<TabValue>('daily');
  const [historyPage, setHistoryPage] = useState(1);
  const [claimingId, setClaimingId] = useState<string | null>(null);

  const dailyQuery = useQuery({
    queryKey: ['quests', 'daily'],
    queryFn: questService.daily,
  });
  const weeklyQuery = useQuery({
    queryKey: ['quests', 'weekly'],
    queryFn: questService.weekly,
  });
  const historyQuery = useQuery({
    queryKey: ['quests', 'history', historyPage],
    queryFn: () => questService.history(historyPage, 20),
    enabled: tab === 'history',
  });

  const claimMutation = useMutation({
    mutationFn: (id: string) => {
      setClaimingId(id);
      return questService.claim(id);
    },
    onSuccess: (data) => {
      setBalance(useWalletStore.getState().balance + data.coins_earned);
      queryClient.invalidateQueries({ queryKey: ['quests'] });
      queryClient.invalidateQueries({ queryKey: ['users', 'me'] });
      queryClient.invalidateQueries({ queryKey: ['economy'] });
      queryClient.invalidateQueries({ queryKey: ['achievements'] });
      notify.success(
        'Награда получена!',
        `+${data.coins_earned} монет · +${data.xp_earned} XP`,
      );
    },
    onError: (error) =>
      notify.error('Не удалось получить награду', errorMessage(error)),
    onSettled: () => setClaimingId(null),
  });

  const daily = dailyQuery.data?.data ?? [];
  const weekly = weeklyQuery.data?.data ?? [];
  const allActive = [...daily, ...weekly];

  const activeQuery =
    tab === 'daily' ? dailyQuery : tab === 'weekly' ? weeklyQuery : historyQuery;
  const rawQuests = activeQuery.data?.data ?? [];
  const quests =
    tab === 'history'
      ? rawQuests
      : [...rawQuests].sort((a, b) => {
          const rank = (quest: Quest) =>
            quest.status === 'COMPLETED'
              ? 0
              : quest.status === 'IN_PROGRESS' || quest.status === 'AVAILABLE'
                ? 1
                : 2;
          return rank(a) - rank(b);
        });

  const claimable = allActive.filter((quest) => quest.status === 'COMPLETED');
  const claimableCoins = claimable.reduce(
    (sum, quest) => sum + quest.reward_coins,
    0,
  );
  const claimableXp = claimable.reduce(
    (sum, quest) => sum + quest.reward_xp,
    0,
  );
  const activeCount = allActive.filter(
    (quest) => quest.status !== 'CLAIMED' && quest.status !== 'EXPIRED',
  ).length;
  const totalActive = allActive.length;

  return (
    <div className="space-y-5">
      <section className="hero-stadium noise-overlay relative overflow-hidden rounded-[2rem] border border-white/10">
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-bg-primary/95 via-bg-primary/60 to-transparent" />
        <div className="pointer-events-none absolute -left-20 -top-24 h-72 w-72 rounded-full bg-accent-primary/15 blur-3xl animate-spotlight" />
        <div className="pointer-events-none absolute right-1/4 top-0 h-64 w-64 rounded-full bg-gold/10 blur-3xl" />

        <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[1.3fr_0.7fr] lg:items-center lg:p-9">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="success" dot>
                Прогресс
              </Badge>
              <span className="rounded-full border border-white/10 bg-black/30 px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-white/60 backdrop-blur">
                Ежедневные и еженедельные цели
              </span>
            </div>
            <h1 className="mt-4 font-display text-3xl font-extrabold leading-[1.05] text-white sm:text-4xl lg:text-5xl">
              Ежедневные <span className="text-gradient">задания</span>
            </h1>
            <p className="mt-3 max-w-xl text-sm leading-relaxed text-text-secondary sm:text-base">
              Завершайте игровые цели, открывайте паки и забирайте монеты с
              опытом. Прогресс обновляется сервером после каждого действия.
            </p>

            <div className="mt-6 flex flex-col gap-2.5 sm:flex-row">
              <Link to="/app/games">
                <Button size="lg" leftIcon={<Gamepad2 className="h-4 w-4" />}>
                  Играть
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

            <div className="mt-6 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Gift className="h-4 w-4 text-gold" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(claimableCoins)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Монет к получению
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <Zap className="h-4 w-4 text-accent-primary" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {formatNumber(claimableXp)}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  XP к получению
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <CheckCircle2 className="h-4 w-4 text-blue" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {claimable.length}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Готово к получению
                </p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-black/25 px-3 py-2.5 backdrop-blur-sm">
                <ClipboardList className="h-4 w-4 text-purple" />
                <p className="mt-2 font-score text-lg font-bold text-white">
                  {activeCount} / {totalActive}
                </p>
                <p className="text-[9px] font-semibold uppercase tracking-[0.16em] text-white/45">
                  Активных заданий
                </p>
              </div>
            </div>
          </div>

          <div className="relative flex flex-col items-center justify-center">
            <div className="pointer-events-none absolute inset-x-8 top-8 h-44 rounded-full bg-accent-primary/15 blur-3xl" />
            <div className="pointer-events-none absolute inset-0 radial-rays opacity-10" />
            <div className="relative flex h-28 w-28 items-center justify-center rounded-full border border-white/10 bg-black/30 backdrop-blur">
              <div className="text-center">
                <p className="font-score text-3xl font-bold text-white">
                  {claimable.length > 0 ? claimable.length : activeCount}
                </p>
                <p className="text-[9px] font-bold uppercase tracking-[0.18em] text-white/45">
                  {claimable.length > 0 ? 'награды' : 'цели'}
                </p>
              </div>
            </div>
            <p className="relative mt-3 max-w-[220px] text-center text-[11px] text-white/55">
              {claimable.length > 0
                ? 'Награды уже доступны — заберите их до обновления периода.'
                : 'Выполняйте задания, чтобы получать монеты и опыт.'}
            </p>
          </div>
        </div>
      </section>

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <Tabs
          items={[
            { value: 'daily', label: 'Ежедневные', count: daily.length },
            { value: 'weekly', label: 'Еженедельные', count: weekly.length },
            {
              value: 'history',
              label: 'История',
              count: historyQuery.data?.meta?.total,
            },
          ]}
          value={tab}
          onChange={(value) => setTab(value as TabValue)}
          scrollable
          className="w-fit max-w-full"
        />
        {claimable.length > 0 && (
          <Badge variant="success" dot>
            {claimable.length} готово к получению
          </Badge>
        )}
      </div>

      {tab !== 'history' && activeQuery.isLoading ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-44" />
          ))}
        </div>
      ) : activeQuery.isError ? (
        <ErrorState
          error={activeQuery.error}
          onRetry={() => activeQuery.refetch()}
        />
      ) : quests.length === 0 ? (
        <EmptyState
          icon={<ClipboardList className="h-6 w-6" />}
          title={tab === 'history' ? 'История пуста' : 'Заданий пока нет'}
          description={
            tab === 'history'
              ? 'Полученные и истёкшие задания появятся здесь.'
              : 'Задания обновляются по расписанию платформы. Загляните позже.'
          }
        />
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-2">
            {quests.map((quest) => (
              <QuestCard
                key={quest.user_quest_id}
                quest={quest}
                onClaim={(id) => claimMutation.mutate(id)}
                claiming={claimingId === quest.user_quest_id}
                showClaim={tab !== 'history'}
              />
            ))}
          </div>
          {tab === 'history' && (
            <Pagination
              meta={activeQuery.data?.meta}
              onPageChange={setHistoryPage}
            />
          )}
        </>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        {[
          {
            icon: Gamepad2,
            title: 'Играйте',
            text: 'Завершайте мини-игры и PvP-матчи — прогресс обновляется автоматически.',
          },
          {
            icon: Gift,
            title: 'Забирайте',
            text: 'Награда доступна после выполнения цели и начисляется один раз.',
          },
          {
            icon: CalendarDays,
            title: 'Следите за периодом',
            text: 'Ежедневные задания обновляются каждый день, еженедельные — по понедельникам.',
          },
        ].map((item) => (
          <div key={item.title} className="premium-panel rounded-2xl p-4">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent-primary/10 text-accent-primary">
              <item.icon className="h-4 w-4" />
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
