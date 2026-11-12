import { motion } from 'framer-motion';

import { EntityCrest } from '@/components/players/EntityCrest';
import type { CareerEntry } from '@/types/api';
import { cn } from '@/utils/cn';

interface CareerTimelineProps {
  entries: CareerEntry[];
  compact?: boolean;
}

export function CareerTimeline({ entries, compact = false }: CareerTimelineProps) {
  if (entries.length === 0) {
    return (
      <p className="rounded-xl border border-dashed border-border px-3 py-4 text-center text-xs text-text-muted">
        Карьера пока недоступна
      </p>
    );
  }

  return (
    <div
      className={cn(
        'grid gap-2',
        compact
          ? 'grid-cols-1 sm:grid-cols-2'
          : 'grid-cols-1 sm:grid-cols-2 xl:grid-cols-3',
      )}
    >
      {entries.map((entry, index) => (
        <motion.div
          key={`${entry.team}-${entry.start_year ?? 'now'}-${index}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: Math.min(index * 0.035, 0.3), duration: 0.3 }}
          className="relative flex min-w-0 items-center gap-2.5 rounded-xl border border-white/10 bg-black/25 p-2.5"
        >
          <span className="w-14 shrink-0 text-[10px] font-bold uppercase tracking-wide text-text-muted">
            {entry.years || '—'}
          </span>
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/10 bg-black/35 p-1">
            <EntityCrest kind="club" name={entry.team} size="fill" />
          </span>
          <div className="min-w-0 flex-1">
            <p className="truncate text-xs font-bold text-text-primary">
              {entry.team}
            </p>
            <div className="mt-0.5 flex flex-wrap items-center gap-1">
              {entry.current && (
                <span className="rounded bg-accent-primary/15 px-1.5 py-0.5 text-[8px] font-extrabold uppercase tracking-wide text-accent-primary">
                  сейчас
                </span>
              )}
              {entry.loan && (
                <span className="rounded bg-white/10 px-1.5 py-0.5 text-[8px] font-bold uppercase tracking-wide text-text-secondary">
                  аренда
                </span>
              )}
              {entry.league && (
                <span className="truncate text-[9px] text-text-muted">
                  {entry.league}
                </span>
              )}
              {entry.country && (
                <span className="truncate text-[9px] text-text-muted">
                  {entry.country}
                </span>
              )}
              {entry.position && (
                <span className="shrink-0 rounded border border-white/10 px-1 text-[8px] font-bold text-text-secondary">
                  {entry.position}
                </span>
              )}
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  );
}
