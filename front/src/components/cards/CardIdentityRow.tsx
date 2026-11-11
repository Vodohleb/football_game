import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import type { PlayerCardData } from '@/components/cards/playerCardData';
import { cn } from '@/utils/cn';

const TILE = {
  xs: 'h-4 w-4 p-px',
  sm: 'h-6 w-6 p-0.5',
  md: 'h-7 w-7 p-[3px]',
  lg: 'h-9 w-9 p-1',
} as const;

const GAP = {
  xs: 'gap-1',
  sm: 'gap-1.5',
  md: 'gap-2',
  lg: 'gap-2',
} as const;

interface CardIdentityRowProps {
  data: PlayerCardData;
  showLeague?: boolean;
  size?: keyof typeof TILE;
  className?: string;
}

function EmblemTile({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <span
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-md border border-white/15 bg-black/35 shadow-[inset_0_1px_0_rgba(255,255,255,0.08)]',
        className,
      )}
    >
      {children}
    </span>
  );
}

export function CardIdentityRow({
  data,
  showLeague = true,
  size = 'xs',
  className,
}: CardIdentityRowProps) {
  return (
    <div
      className={cn(
        'flex min-w-0 flex-nowrap items-center rounded-lg bg-black/25 px-1.5 py-1 backdrop-blur-sm',
        GAP[size],
        className,
      )}
    >
      <EmblemTile className={TILE[size]}>
        <CountryFlag
          nationality={data.nationality}
          code={data.nationalityCode}
          flagUrl={data.flagUrl}
          size="fill"
          className="rounded-[2px]"
        />
      </EmblemTile>

      <EmblemTile className={TILE[size]}>
        <EntityCrest
          kind="club"
          name={data.club}
          shortName={data.clubShortName}
          logoUrl={data.clubLogoUrl}
          size="fill"
        />
      </EmblemTile>

      {showLeague && (
        <EmblemTile className={TILE[size]}>
          <EntityCrest
            kind="league"
            name={data.league}
            shortName={data.leagueShortName}
            logoUrl={data.leagueLogoUrl}
            size="fill"
          />
        </EmblemTile>
      )}
    </div>
  );
}
