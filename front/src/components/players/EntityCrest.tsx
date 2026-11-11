import { useId } from 'react';
import { Star, Trophy } from 'lucide-react';

import { clubEmblemUrl, leagueEmblemUrl } from '@/components/players/emblemAssets';
import { clubPalette } from '@/components/players/PlayerPortrait';
import { cn } from '@/utils/cn';

const SIZES = {
  xs: 'h-4 w-4',
  sm: 'h-6 w-6',
  md: 'h-10 w-10',
  lg: 'h-14 w-14',
  fill: 'h-full w-full',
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
  logoUrl,
  kind = 'club',
  size = 'sm',
  className,
}: EntityCrestProps) {
  const gradientId = useId().replace(/:/g, '');
  const palette = clubPalette(name);
  const resolvedLogo =
    logoUrl ?? (kind === 'club' ? clubEmblemUrl(name) : leagueEmblemUrl(name));

  if (resolvedLogo) {
    const opaque = /\.(jpe?g)$/i.test(resolvedLogo);
    return (
      <img
        src={resolvedLogo}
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
        'relative inline-flex shrink-0 items-center justify-center drop-shadow-[0_2px_6px_rgba(0,0,0,0.55)]',
        SIZES[size],
        className,
      )}
    >
      <svg
        viewBox={kind === 'club' ? '0 0 48 56' : '0 0 48 48'}
        className="h-full w-full"
        role="presentation"
      >
        <defs>
          <linearGradient id={gradientId} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor={palette.primary} />
            <stop offset="100%" stopColor={palette.secondary} />
          </linearGradient>
        </defs>
        {kind === 'club' ? (
          <path
            d="M24 2 45 9v20c0 11-9 20-21 25C12 49 3 40 3 29V9Z"
            fill={`url(#${gradientId})`}
            stroke={palette.accent}
            strokeOpacity="0.75"
            strokeWidth="2.5"
          />
        ) : (
          <circle
            cx="24"
            cy="24"
            r="21"
            fill={`url(#${gradientId})`}
            stroke={palette.accent}
            strokeOpacity="0.75"
            strokeWidth="2.5"
          />
        )}
      </svg>
      {kind === 'club' ? (
        <Star
          className="absolute inset-0 m-auto h-[52%] w-[52%] text-white/85"
          strokeWidth={2.4}
        />
      ) : (
        <Trophy
          className="absolute inset-0 m-auto h-[52%] w-[52%] text-white/85"
          strokeWidth={2.4}
        />
      )}
    </span>
  );
}
