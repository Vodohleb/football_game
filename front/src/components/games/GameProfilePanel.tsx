import type { ReactNode } from 'react';

import { QuizPlayerPhoto } from '@/components/games/QuizPlayerPhoto';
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
  const years =
    profile.career_start_year && profile.career_end_year
      ? `${profile.career_start_year}–${profile.career_end_year}`
      : profile.career_start_year
        ? `${profile.career_start_year}–н.в.`
        : null;

  return (
    <div
      className={cn(
        'overflow-hidden rounded-2xl border border-white/10 bg-black/20',
        className,
      )}
    >
      <div className="grid gap-4 p-4 sm:grid-cols-[132px_minmax(0,1fr)]">
        <QuizPlayerPhoto
          name={profile.name}
          photoUrl={profile.photo_url}
          revealed
          className="sm:h-full"
        />
        <div className="min-w-0">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div className="min-w-0">
              <p className="truncate text-lg font-extrabold text-text-primary">
                {profile.name}
              </p>
              <p className="text-xs text-text-secondary">
                {profile.position} · {profile.nationality}
              </p>
            </div>
            {profile.is_retired && (
              <span className="rounded-full border border-white/15 bg-white/5 px-2 py-0.5 text-[9px] font-bold uppercase tracking-wide text-text-secondary">
                Завершил карьеру
              </span>
            )}
          </div>
          {years && (
            <p className="mt-1 text-[11px] font-semibold text-text-muted">
              Карьера: {years}
            </p>
          )}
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
      </div>
    </div>
  );
}
