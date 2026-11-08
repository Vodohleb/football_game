import { ArrowLeftRight } from 'lucide-react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { RarityBadge } from '@/components/ui/RarityBadge';
import type { CardComparison } from '@/types/api';
import { cn } from '@/utils/cn';

function DeltaValue({ value, delta }: { value: number; delta: number }) {
  return (
    <span
      className={cn(
        'font-score text-sm font-bold tabular-nums',
        delta > 0 && 'text-accent-primary',
        delta < 0 && 'text-red',
        delta === 0 && 'text-text-primary',
      )}
    >
      {value}
    </span>
  );
}

export function CardComparisonPanel({ comparison }: { comparison: CardComparison }) {
  const { card_a: cardA, card_b: cardB } = comparison;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 sm:gap-5">
        {[cardA, cardB].map((card, index) => (
          <div key={card.id} className="min-w-0">
            <PlayerCard card={card} size="sm" showStats={false} className="mx-auto max-w-[180px]" />
            <div className="mt-3 min-w-0 text-center">
              <p className="truncate text-sm font-bold text-text-primary">
                {card.player_full_name}
              </p>
              <p className="mt-0.5 text-[11px] text-text-muted">
                {card.club} · {card.position}
              </p>
              <div className="mt-2 flex justify-center">
                <RarityBadge rarity={card.rarity} compact />
              </div>
              <p className="mt-1 text-[10px] uppercase tracking-wide text-text-muted">
                {index === 0 ? 'Текущая карточка' : 'Сравнение'}
              </p>
            </div>
          </div>
        ))}
      </div>

      <div className="flex items-center justify-center gap-2 rounded-2xl border border-border bg-bg-secondary px-4 py-3">
        <ArrowLeftRight className="h-4 w-4 text-text-muted" />
        <span className="text-xs font-semibold uppercase tracking-wide text-text-secondary">
          Разница OVR
        </span>
        <span
          className={cn(
            'font-score text-xl font-bold',
            comparison.overall_delta > 0 && 'text-accent-primary',
            comparison.overall_delta < 0 && 'text-red',
            comparison.overall_delta === 0 && 'text-text-primary',
          )}
        >
          {comparison.overall_delta > 0 ? '+' : ''}
          {comparison.overall_delta}
        </span>
      </div>

      <div className="overflow-hidden rounded-2xl border border-border bg-bg-secondary/70">
        <div className="grid grid-cols-[4rem_1fr_4rem] items-center gap-2 border-b border-border px-4 py-2 text-[10px] font-bold uppercase tracking-wide text-text-muted">
          <span className="text-left">{cardA.player_name}</span>
          <span className="text-center">Показатель</span>
          <span className="text-right">{cardB.player_name}</span>
        </div>
        {comparison.stat_deltas.map((stat) => (
          <div
            key={stat.stat}
            className="grid grid-cols-[4rem_1fr_4rem] items-center gap-2 border-b border-border/60 px-4 py-2.5 last:border-b-0"
          >
            <div className="text-left">
              <DeltaValue value={stat.card_a} delta={stat.delta} />
            </div>
            <div className="flex items-center gap-2">
              <span className="w-10 shrink-0 text-[10px] font-bold uppercase tracking-wide text-text-secondary">
                {stat.label}
              </span>
              <div className="relative h-1.5 flex-1 overflow-hidden rounded-full bg-bg-hover">
                <div
                  className="absolute left-0 top-0 h-full rounded-full bg-blue/70"
                  style={{ width: `${stat.card_a}%` }}
                />
                <div
                  className="absolute right-0 top-0 h-full rounded-full bg-accent-primary/70"
                  style={{ width: `${stat.card_b}%` }}
                />
              </div>
            </div>
            <div className="text-right">
              <DeltaValue value={stat.card_b} delta={-stat.delta} />
            </div>
          </div>
        ))}
      </div>

      <p className="text-center text-[11px] text-text-muted">
        Синий — текущая карточка, лайм — выбранная для сравнения.
      </p>
    </div>
  );
}
