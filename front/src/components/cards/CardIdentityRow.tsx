import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import type { PlayerCardData } from '@/components/cards/playerCardData';
import { cn } from '@/utils/cn';

const ICON_SIZE = {
  xs: 'xs',
  sm: 'sm',
  md: 'md',
  lg: 'lg',
} as const;

interface CardIdentityRowProps {
  data: PlayerCardData;
  compact?: boolean;
  showLeague?: boolean;
  showNames?: boolean;
  size?: keyof typeof ICON_SIZE;
  className?: string;
}

export function CardIdentityRow({
  data,
  compact = false,
  showLeague = true,
  showNames = false,
  size = 'xs',
  className,
}: CardIdentityRowProps) {
  const iconSize = ICON_SIZE[size];

  return (
    <div
      className={cn(
        'flex min-w-0 items-center gap-1.5 rounded-lg bg-black/20 px-1.5 py-1 backdrop-blur-sm',
        compact ? 'text-[9px]' : 'text-[11px]',
        className,
      )}
    >
      <span className="inline-flex shrink-0 items-center gap-1">
        <CountryFlag
          nationality={data.nationality}
          code={data.nationalityCode}
          flagUrl={data.flagUrl}
          size={iconSize}
        />
        {showNames && (
          <span className="max-w-16 truncate text-white/70">
            {data.nationality}
          </span>
        )}
      </span>

      <span className="inline-flex min-w-0 items-center gap-1">
        <EntityCrest
          kind="club"
          name={data.club}
          shortName={data.clubShortName}
          logoUrl={data.clubLogoUrl}
          size={iconSize}
        />
        {showNames && (
          <span className="truncate text-white/75">{data.club}</span>
        )}
      </span>

      {showLeague && (
        <span className="inline-flex min-w-0 items-center gap-1">
          <EntityCrest
            kind="league"
            name={data.league}
            shortName={data.leagueShortName}
            logoUrl={data.leagueLogoUrl}
            size={iconSize}
          />
          {showNames && (
            <span className="truncate text-white/45">{data.league}</span>
          )}
        </span>
      )}
    </div>
  );
}
