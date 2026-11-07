import { Star } from 'lucide-react';

import { cn } from '@/utils/cn';

interface PenaltyDifficultyStarsProps {
  stars: number;
  color: string;
  className?: string;
  size?: 'sm' | 'md';
}

export function PenaltyDifficultyStars({
  stars,
  color,
  className,
  size = 'sm',
}: PenaltyDifficultyStarsProps) {
  return (
    <span
      className={cn('inline-flex items-center gap-0.5', className)}
      aria-label={`Сложность ${stars} из 4`}
    >
      {[1, 2, 3, 4].map((star) => {
        const active = star <= stars;
        return (
          <Star
            key={star}
            className={size === 'sm' ? 'h-3 w-3' : 'h-4 w-4'}
            style={{ color: active ? color : 'rgba(255,255,255,0.18)' }}
            fill={active ? color : 'transparent'}
            strokeWidth={1.6}
            aria-hidden
          />
        );
      })}
    </span>
  );
}
