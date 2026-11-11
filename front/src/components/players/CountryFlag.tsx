import { Globe2 } from 'lucide-react';

import { cn } from '@/utils/cn';
import { flagEmoji, nationalityToCode } from '@/utils/country';

const SIZES = {
  xs: 'h-3.5 w-5 text-[9px]',
  sm: 'h-4 w-6 text-[11px]',
  md: 'h-5 w-7 text-sm',
  lg: 'h-7 w-9 text-base',
  fill: 'h-full w-full text-[9px]',
} as const;

interface CountryFlagProps {
  nationality: string;
  code?: string | null;
  flagUrl?: string | null;
  size?: keyof typeof SIZES;
  className?: string;
}

export function CountryFlag({
  nationality,
  code,
  flagUrl,
  size = 'sm',
  className,
}: CountryFlagProps) {
  const resolvedCode = code ?? nationalityToCode(nationality);
  const emoji = flagEmoji(resolvedCode);

  if (flagUrl) {
    return (
      <img
        src={flagUrl}
        alt={nationality}
        title={nationality}
        loading="lazy"
        decoding="async"
        className={cn(
          'shrink-0 rounded-[3px] border border-white/20 object-contain',
          SIZES[size],
          className,
        )}
      />
    );
  }

  if (resolvedCode) {
    return (
      <img
        src={`/images/flags/${resolvedCode.toLowerCase()}.png`}
        alt={nationality}
        title={nationality}
        loading="lazy"
        decoding="async"
        className={cn(
          'shrink-0 rounded-[2px] border border-white/15 object-cover',
          SIZES[size],
          className,
        )}
      />
    );
  }

  if (emoji) {
    return (
      <span
        role="img"
        aria-label={`Флаг: ${nationality}`}
        title={nationality}
        className={cn(
          'inline-flex shrink-0 items-center justify-center rounded-[3px] border border-white/15 bg-white/5 leading-none',
          SIZES[size],
          className,
        )}
      >
        {emoji}
      </span>
    );
  }

  return (
    <span
      title={nationality}
      aria-label={`Национальность: ${nationality}`}
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-[3px] border border-white/15 bg-white/5 text-white/50',
        SIZES[size],
        className,
      )}
    >
      <Globe2 className="h-3 w-3" />
    </span>
  );
}
