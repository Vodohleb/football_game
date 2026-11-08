import { Crown, Stars } from 'lucide-react';

import { PlayerCard } from '@/components/cards/PlayerCard';
import { Badge } from '@/components/ui/Badge';
import type { DraftCaptainOption } from '@/types/api';
import { cn } from '@/utils/cn';

interface DraftCaptainPickerProps {
  captains: DraftCaptainOption[];
  selectedId?: string | null;
  acting?: boolean;
  onSelect: (cardId: string) => void;
}

export function DraftCaptainPicker({
  captains,
  selectedId,
  acting = false,
  onSelect,
}: DraftCaptainPickerProps) {
  return (
    <section className="rounded-3xl border border-gold/25 bg-gradient-to-b from-gold/10 to-bg-card p-5">
      <div className="text-center">
        <Badge variant="gold">
          <Crown className="h-3 w-3" />
          Шаг 4 · Капитан
        </Badge>
        <h2 className="mt-3 font-display text-2xl font-extrabold text-text-primary">
          Выберите капитана
        </h2>
        <p className="mx-auto mt-1 max-w-xl text-sm text-text-secondary">
          Капитан даёт бонус к сыгранности или к одной из линий. Выбрать можно
          одного из трёх — до первого выбора футболиста.
        </p>
      </div>

      <div className="mt-5 grid gap-4 sm:grid-cols-3">
        {captains.map((captain) => {
          const selected = captain.card_id === selectedId;
          return (
            <div
              key={captain.card_id}
              className={cn(
                'rounded-2xl border p-3 transition-all',
                selected
                  ? 'border-gold/60 bg-gold/10 shadow-[0_0_30px_-12px_rgba(255,209,102,0.7)]'
                  : 'border-border bg-bg-secondary hover:border-gold/35',
              )}
            >
              <PlayerCard
                card={captain}
                size="sm"
                showStats={false}
                interactive={false}
              />
              <div className="mt-3 text-center">
                <p className="text-sm font-bold text-gold">
                  {captain.captain_bonus_label}
                </p>
                <p className="mt-1 text-[11px] leading-snug text-text-muted">
                  {captain.captain_bonus_description}
                </p>
              </div>
              <button
                type="button"
                disabled={acting}
                onClick={() => onSelect(captain.card_id)}
                className={cn(
                  'mt-3 flex w-full items-center justify-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-bold transition-colors',
                  selected
                    ? 'border-gold/50 bg-gold text-[#2a1d00]'
                    : 'border-gold/30 bg-gold/10 text-gold hover:bg-gold/20',
                  acting && 'opacity-60',
                )}
              >
                <Stars className="h-3.5 w-3.5" />
                {selected ? 'Капитан выбран' : 'Выбрать капитаном'}
              </button>
            </div>
          );
        })}
      </div>
    </section>
  );
}
