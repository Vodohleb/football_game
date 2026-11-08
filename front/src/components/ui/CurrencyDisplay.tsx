import { Coins, Sparkles, Zap } from 'lucide-react';

import { cn } from '@/utils/cn';
import { formatNumber } from '@/utils/format';

export type CurrencyKind = 'coins' | 'xp' | 'gems';

const ICONS = {
  coins: Coins,
  xp: Zap,
  gems: Sparkles,
} as const;

const STYLES: Record<CurrencyKind, string> = {
  coins: 'border-gold/30 bg-gold/10 text-gold',
  xp: 'border-accent-primary/30 bg-accent-primary/10 text-accent-primary',
  gems: 'border-purple/30 bg-purple/10 text-purple',
};

const LABELS: Record<CurrencyKind, string> = {
  coins: 'Монеты',
  xp: 'XP',
  gems: 'Кристаллы',
};

const SIZES = {
  sm: 'h-7 gap-1 px-2 text-[11px]',
  md: 'h-9 gap-1.5 px-2.5 text-sm',
  lg: 'h-11 gap-2 px-3 text-base',
} as const;

interface CurrencyDisplayProps {
  amount: number | null | undefined;
  currency?: CurrencyKind;
  size?: keyof typeof SIZES;
  showLabel?: boolean;
  className?: string;
}

export function CurrencyDisplay({
  amount,
  currency = 'coins',
  size = 'md',
  showLabel = false,
  className,
}: CurrencyDisplayProps) {
  const Icon = ICONS[currency];
  const known = amount !== null && amount !== undefined;

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border font-bold tabular-nums',
        STYLES[currency],
        SIZES[size],
        className,
      )}
      title={LABELS[currency]}
    >
      <Icon className={size === 'lg' ? 'h-4.5 w-4.5' : 'h-3.5 w-3.5'} />
      {showLabel && <span className="font-medium opacity-70">{LABELS[currency]}</span>}
      <span>{known ? formatNumber(amount) : '—'}</span>
    </span>
  );
}
