import { motion } from 'framer-motion';
import { Trophy } from 'lucide-react';

import { AnimatedNumber } from '@/components/ui/AnimatedNumber';
import { cn } from '@/utils/cn';

interface RatingBadgeProps {
  rating: number | null | undefined;
  rank?: number | null;
  className?: string;
  compact?: boolean;
}

export function RatingBadge({
  rating,
  rank,
  className,
  compact = false,
}: RatingBadgeProps) {
  const known = rating !== null && rating !== undefined;
  return (
    <span
      className={cn(
        'inline-flex items-center gap-2 rounded-full border border-blue/25 bg-blue/10 font-semibold text-blue',
        compact ? 'px-2.5 py-1 text-xs' : 'px-3 py-1.5 text-sm',
        className,
      )}
      title="ELO рейтинг"
    >
      <motion.span
        key={known ? rating : 'empty'}
        initial={known ? { scale: 0.82, rotate: -8 } : false}
        animate={{ scale: 1, rotate: 0 }}
        transition={{ type: 'spring', stiffness: 420, damping: 20 }}
        className="inline-flex"
      >
        <Trophy className={compact ? 'h-3.5 w-3.5' : 'h-4 w-4'} />
      </motion.span>
      {known ? <AnimatedNumber value={rating} /> : '—'}
      {rank !== null && rank !== undefined && (
        <span className="text-[10px] font-medium text-blue/60">#{rank}</span>
      )}
    </span>
  );
}
