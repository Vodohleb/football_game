import type { ReactNode } from 'react';

import { CountryFlag } from '@/components/players/CountryFlag';
import { EntityCrest } from '@/components/players/EntityCrest';
import type { MiniGamePlayerProfile } from '@/types/api';
import { cn } from '@/utils/cn';

interface GameProfilePanelProps {
  profile: MiniGamePlayerProfile;
  className?: string;
}

function Emblem({
  children,
  label,
}: {
  children: ReactNode;
  label: string;
}) {
  return (
    <div className="flex min-w-0 items-center gap-2 rounded-lg border border-white/10 bg-black/25 px-2 py-1.5">
      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-white/10 bg-black/35 p-1">
        {children}
      </span>
      <span className="truncate text-[10px] font-semibold text-text-secondary">
        {label}
      </span>
    </div>
  );
}

export function GameProfilePanel({
  profile,
  className,
}: GameProfilePanelProps) {
  return (
    <div
      className={cn(
        'rounded-2xl border border-white/10 bg-black/20 p-4',
        className,
      )}
    >
      <div className="flex items-center gap-3">
        <div className="flex h-14 w-14 shrink-0 flex-col items-center justify-center rounded-xl border border-accent-primary/30 bg-accent-primary/10">
          <span className="text-xl font-black leading-none text-accent-primary">
            {profile.overall_rating}
          </span>
          <span className="mt-0.5 text-[7px] font-bold uppercase tracking-[0.18em] text-accent-primary/70">
            OVR
          </span>
        </div>
        <div className="min-w-0">
          <p className="truncate text-base font-extrabold text-text-primary">
            {profile.name}
          </p>
          <p className="text-xs text-text-secondary">
            {profile.position} · {profile.nationality}
          </p>
        </div>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-1.5 sm:grid-cols-3">
        <Emblem label={profile.nationality}>
          <CountryFlag
            nationality={profile.nationality}
            code={profile.nationality_code}
            size="fill"
            className="rounded-[2px]"
          />
        </Emblem>
        <Emblem label={profile.club}>
          <EntityCrest
            kind="club"
            name={profile.club}
            shortName={profile.club_short_name}
            size="fill"
          />
        </Emblem>
        <Emblem label={profile.league || 'Лига не указана'}>
          <EntityCrest
            kind="league"
            name={profile.league || ''}
            shortName={profile.league_short_name}
            size="fill"
          />
        </Emblem>
      </div>
    </div>
  );
}
