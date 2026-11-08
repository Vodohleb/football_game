import { Shield, Trophy } from 'lucide-react';

import { clubPalette, initials } from '@/components/players/PlayerPortrait';
import { cn } from '@/utils/cn';

const SIZES = {
  xs: 'h-4 w-4 text-[7px]',
  sm: 'h-6 w-6 text-[9px]',
  md: 'h-10 w-10 text-xs',
  lg: 'h-14 w-14 text-sm',
} as const;

interface EntityCrestProps {
  name: string;
  shortName?: string | null;
  logoUrl?: string | null;
  kind?: 'club' | 'league';
  size?: keyof typeof SIZES;
  className?: string;
}

export function EntityCrest({
  name,
  shortName,
  logoUrl,
  kind = 'club',
  size = 'sm',
  className,
}: EntityCrestProps) {
  const palette = clubPalette(name);
  const label = initials(shortName || name) || (kind === 'club' ? 'FC' : 'LG');
  const Icon = kind === 'club' ? Shield : Trophy;

  if (logoUrl) {
    const opaque = /\.(jpe?g)$/i.test(logoUrl);
    return (
      <img
        src={logoUrl}
        alt={name}
        title={name}
        loading="lazy"
        decoding="async"
        className={cn(
          'shrink-0 object-contain drop-shadow-[0_2px_6px_rgba(0,0,0,0.6)]',
          opaque && 'rounded-[3px] bg-white/95 p-0.5',
          SIZES[size],
          className,
        )}
      />
    );
  }

  return (
    <span
      title={name}
      aria-label={`${kind === 'club' ? 'Клуб' : 'Лига'}: ${name}`}
      className={cn(
        'inline-flex shrink-0 items-center justify-center border border-white/20 font-display font-extrabold uppercase tracking-tight text-white/90 shadow-[inset_0_1px_0_rgba(255,255,255,0.18)]',
        kind === 'club' ? 'rounded-[4px]' : 'rounded-full',
        SIZES[size],
        className,
      )}
      style={{
        background: `linear-gradient(145deg, ${palette.primary}, ${palette.secondary})`,
        borderColor: `${palette.accent}66`,
      }}
    >
      {label || <Icon className="h-3 w-3" />}
    </span>
  );
}
