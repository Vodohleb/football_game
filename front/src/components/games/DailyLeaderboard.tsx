import { useQuery } from '@tanstack/react-query';
import { CalendarDays, Crown, Trophy } from 'lucide-react';

import { Skeleton } from '@/components/ui/Skeleton';
import { ratingService } from '@/services/ratingService';
import { useAuthStore } from '@/stores/authStore';
import { formatNumber } from '@/utils/format';

interface DailyLeaderboardProps {
  gameCode: string;
}

export function DailyLeaderboard({ gameCode }: DailyLeaderboardProps) {
  const userId = useAuthStore((state) => state.user?.id);
  const { data, isLoading, isError } = useQuery({
    queryKey: ['leaderboard', 'daily', gameCode],
    queryFn: () => ratingService.daily(gameCode, 1, 5),
    staleTime: 60_000,
  });
  const entries = data?.data ?? [];

  return (
    <div className="rounded-3xl border border-border bg-bg-card p-5">
      <div className="flex items-center gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gold/15 text-gold">
          <CalendarDays className="h-4 w-4" />
        </span>
        <div>
          <p className="text-sm font-bold text-text-primary">
            Daily Challenge
          </p>
          <p className="text-[10px] text-text-muted">
            Рейтинг за сегодня · UTC
          </p>
        </div>
        <Trophy className="ml-auto h-4 w-4 text-text-muted" />
      </div>

      {isLoading ? (
        <div className="mt-4 space-y-2">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-9 w-full rounded-lg" />
          ))}
        </div>
      ) : isError ? (
        <p className="mt-4 rounded-xl border border-dashed border-border px-3 py-4 text-center text-xs text-text-muted">
          Не удалось загрузить рейтинг
        </p>
      ) : entries.length === 0 ? (
        <p className="mt-4 rounded-xl border border-dashed border-border px-3 py-4 text-center text-xs text-text-muted">
          Сегодня ещё нет результатов. Сыграйте Daily первым.
        </p>
      ) : (
        <ol className="mt-4 space-y-1.5">
          {entries.map((entry) => {
            const own = entry.user_id === userId;
            return (
              <li
                key={entry.user_id}
                className={`flex items-center gap-2 rounded-lg border px-2.5 py-2 ${
                  own
                    ? 'border-gold/40 bg-gold/[0.07]'
                    : 'border-white/10 bg-black/20'
                }`}
              >
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md bg-black/30 text-[10px] font-black text-text-secondary">
                  {entry.rank === 1 ? (
                    <Crown className="h-3.5 w-3.5 text-gold" />
                  ) : (
                    entry.rank
                  )}
                </span>
                <span className="min-w-0 flex-1 truncate text-xs font-semibold text-text-primary">
                  {entry.display_name || entry.username}
                </span>
                <span className="shrink-0 text-xs font-extrabold text-gold">
                  {formatNumber(entry.score)}
                </span>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
