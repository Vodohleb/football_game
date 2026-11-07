import type { ReactNode } from 'react';

import { cn } from '@/utils/cn';

type BadgeVariant =
  | 'default'
  | 'success'
  | 'warning'
  | 'danger'
  | 'info'
  | 'purple'
  | 'gold';

const VARIANTS: Record<BadgeVariant, string> = {
  default: 'bg-bg-elevated text-text-secondary border-border-strong',
  success: 'bg-accent-primary/15 text-accent-primary border-accent-primary/35',
  warning: 'bg-gold/15 text-gold border-gold/35',
  danger: 'bg-red/15 text-red border-red/35',
  info: 'bg-blue/15 text-blue border-blue/35',
  purple: 'bg-purple/15 text-purple border-purple/35',
  gold: 'bg-gold/20 text-gold border-gold/40',
};

interface BadgeProps {
  children: ReactNode;
  variant?: BadgeVariant;
  className?: string;
  dot?: boolean;
}

export function Badge({
  children,
  variant = 'default',
  className,
  dot = false,
}: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide',
        VARIANTS[variant],
        className,
      )}
    >
      {dot && <span className="h-1.5 w-1.5 rounded-full bg-current" />}
      {children}
    </span>
  );
}
