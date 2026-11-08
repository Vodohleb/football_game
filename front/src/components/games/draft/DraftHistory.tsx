import { History, Trophy, Zap } from 'lucide-react';

import { Badge } from '@/components/ui/Badge';
import type { DraftHistoryItem } from '@/types/api';
import { MODE_LABELS } from '@/utils/draft';
import { formatDateTime, formatNumber } from '@/utils/format';

interface DraftHistoryProps {
  items: DraftHistoryItem[];
  loading?: boolean;
}

export function DraftHistory({ items, loading = false }: DraftHistoryProps) {
  return (
    <section className="rounded-3xl border border-border bg-bg-card p-5">
      <div className="flex items-center justify-between gap-2">
        <h2 className="flex items-center gap-2 text-sm font-bold text-text-primary">
          <History className="h-4 w-4 text-accent-primary" />
          История драфтов
        </h2>
        <span className="text-[10px] uppercase tracking-wide text-text-muted">
          Последние 5
        </span>
      </div>

      {loading ? (
        <p className="mt-4 text-sm text-text-muted">Загружаем историю...</p>
      ) : items.length === 0 ? (
        <p className="mt-4 rounded-2xl border border-dashed border-border bg-bg-secondary/40 px-4 py-6 text-center text-sm text-text-secondary">
          Пока нет завершённых драфтов. Соберите первый состав.
        </p>
      ) : (
        <div className="mt-4 grid gap-2 sm:grid-cols-2 xl:grid-cols-5">
          {items.map((item) => {
            const data = item.result_data;
            return (
              <div
                key={item.session_id}
                className="rounded-2xl border border-border bg-bg-secondary p-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="info">
                    {MODE_LABELS[item.mode ?? 'classic'] ?? item.mode}
                  </Badge>
                  <span className="text-[10px] text-text-muted">
                    {formatDateTime(item.completed_at)}
                  </span>
                </div>
                <p className="mt-2 flex items-center gap-1 font-score text-lg font-bold text-text-primary">
                  <Trophy className="h-3.5 w-3.5 text-gold" />
                  {data.overall_rating ?? '—'}
                  <span className="ml-1 text-[10px] font-normal text-text-muted">
                    OVR
                  </span>
                </p>
                <div className="mt-1 flex items-center gap-2 text-[10px] text-text-secondary">
                  <span>{data.formation ?? '—'}</span>
                  <span className="text-accent-primary">
                    CHM {data.chemistry ?? 0}
                  </span>
                  {data.conditions_passed && (
                    <span className="text-accent-primary">условия ✓</span>
                  )}
                </div>
                <div className="mt-1.5 flex items-center gap-2 text-[10px] text-text-muted">
                  <span className="inline-flex items-center gap-0.5">
                    <Zap className="h-2.5 w-2.5 text-gold" />
                    {formatNumber(item.coins_earned)}
                  </span>
                  <span>{formatNumber(item.xp_earned)} XP</span>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
