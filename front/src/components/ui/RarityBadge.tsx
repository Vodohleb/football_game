import { Sparkles, Star } from 'lucide-react';

import { cn } from '@/utils/cn';
import { rarityStyle } from '@/utils/rarity';

interface RarityBadgeProps {
  rarity: string;
  className?: string;
  compact?: boolean;
}

export function RarityBadge({ rarity, className, compact = false }: RarityBadgeProps) {
  const style = rarityStyle(rarity);
  const isTopTier = rarity === 'legend' || rarity === 'icon';

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border font-bold uppercase tracking-wider backdrop-blur',
        compact ? 'px-1.5 py-0 text-[8px]' : 'px-2.5 py-0.5 text-[10px]',
        style.chip,
        className,
      )}
    >
      {isTopTier &&
        (rarity === 'legend' ? (
          <Star className={compact ? 'h-2 w-2' : 'h-2.5 w-2.5'} />
        ) : (
          <Sparkles className={compact ? 'h-2 w-2' : 'h-2.5 w-2.5'} />
        ))}
      {style.label}
    </span>
  );
}
