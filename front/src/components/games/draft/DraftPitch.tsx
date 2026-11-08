import { motion } from 'framer-motion';
import { Sparkles } from 'lucide-react';

import { CardPlaceholder, PlayerCard } from '@/components/cards/PlayerCard';
import type { DraftChemistryLink, DraftPick } from '@/types/api';
import { cn } from '@/utils/cn';
import { buildSlotLayout, linkColor } from '@/utils/draft';

interface DraftPitchProps {
  positions: string[];
  slotIds: string[];
  picks: DraftPick[];
  links?: DraftChemistryLink[];
  activeIndex?: number;
  finished?: boolean;
  compact?: boolean;
  pendingCardId?: string | null;
  className?: string;
}

function percent(value: string | undefined): number {
  if (!value) return 50;
  return Number.parseFloat(value.replace('%', '')) || 50;
}

export function DraftPitch({
  positions,
  slotIds,
  picks,
  links = [],
  activeIndex = -1,
  finished = false,
  compact = false,
  pendingCardId,
  className,
}: DraftPitchProps) {
  const layout = buildSlotLayout(positions);
  const bestRating =
    picks.length > 0
      ? Math.max(...picks.map((pick) => pick.overall_rating))
      : 0;

  return (
    <div
      className={cn(
        'pitch-premium relative min-h-[430px] overflow-hidden rounded-3xl border border-white/10 p-4 sm:min-h-[500px]',
        className,
      )}
    >
      <div className="pointer-events-none absolute inset-3 rounded-2xl border border-white/15" />
      <div className="pointer-events-none absolute left-1/2 top-3 h-20 w-40 -translate-x-1/2 rounded-b-2xl border border-white/15 sm:h-24 sm:w-56" />
      <div className="pointer-events-none absolute bottom-3 left-1/2 h-20 w-40 -translate-x-1/2 rounded-t-2xl border border-white/15 sm:h-24 sm:w-56" />
      <div className="pointer-events-none absolute left-1/2 top-1/2 h-24 w-24 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/15 sm:h-28 sm:w-28" />

      <svg
        className="pointer-events-none absolute inset-0 h-full w-full"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        aria-hidden="true"
      >
        {links.map((link) => {
          const from = layout[link.from_index];
          const to = layout[link.to_index];
          if (!from || !to) return null;
          return (
            <line
              key={`${link.from_slot}-${link.to_slot}`}
              x1={percent(from.left)}
              y1={percent(from.top)}
              x2={percent(to.left)}
              y2={percent(to.top)}
              stroke={linkColor(link.color)}
              strokeWidth={0.8 + link.strength / 45}
              strokeLinecap="round"
              opacity={0.35 + link.strength / 180}
            />
          );
        })}
      </svg>

      {positions.map((position, index) => {
        const coords = layout[index] ?? {
          top: `${20 + index * 7}%`,
          left: '50%',
        };
        const pick = picks[index];
        const current = index === activeIndex && !finished;
        const isBest =
          pick !== undefined && pick.overall_rating === bestRating && finished;
        return (
          <div
            key={slotIds[index] ?? `${position}-${index}`}
            className={cn(
              'absolute -translate-x-1/2 -translate-y-1/2',
              compact
                ? 'w-[26%] min-w-16 max-w-28'
                : 'w-[28%] min-w-20 max-w-36 sm:w-32',
              current ? 'animate-pulse-ring rounded-2xl' : '',
            )}
            style={coords}
          >
            {pick ? (
              <motion.div
                layoutId={
                  pendingCardId === pick.card_id
                    ? `draft-card-${pick.card_id}`
                    : undefined
                }
                transition={{ type: 'spring', stiffness: 300, damping: 28 }}
                className={cn(
                  isBest &&
                    'rounded-[1.1rem] ring-1 ring-gold/70 shadow-[0_0_28px_-8px_rgba(242,199,106,0.65)]',
                )}
              >
                <PlayerCard
                  card={pick}
                  size="xs"
                  showStats={false}
                  interactive={false}
                />
              </motion.div>
            ) : (
              <CardPlaceholder
                position={position}
                className={compact ? 'h-24 sm:h-28' : 'h-24 sm:h-28'}
              />
            )}
            {pick ? (
              <p className="mt-1 text-center text-[9px] font-bold uppercase tracking-wider text-white/50">
                {position}
              </p>
            ) : null}
            {isBest && (
              <span className="absolute -right-1 -top-1 flex items-center gap-0.5 rounded-full bg-gold px-1.5 py-0.5 text-[7px] font-extrabold uppercase tracking-wide text-[#2a1d00] shadow">
                <Sparkles className="h-2 w-2" />
                MVP
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
