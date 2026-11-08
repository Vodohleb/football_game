import { Coins, Trophy, Zap } from 'lucide-react';
import type { ReactNode } from 'react';

import { Avatar } from '@/components/ui/Avatar';
import { Badge } from '@/components/ui/Badge';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { cn } from '@/utils/cn';
import { formatNumber } from '@/utils/format';

export interface ProfileCardStat {
  label: string;
  value: string | number;
  icon?: 'coins' | 'trophy' | 'zap';
  tone?: 'lime' | 'blue' | 'purple' | 'gold';
}

const TONE_CLASS: Record<NonNullable<ProfileCardStat['tone']>, string> = {
  lime: 'border-accent-primary/20 bg-accent-primary/5 text-accent-primary',
  blue: 'border-blue/20 bg-blue/5 text-blue',
  purple: 'border-purple/20 bg-purple/5 text-purple',
  gold: 'border-gold/20 bg-gold/5 text-gold',
};

const STAT_ICONS = {
  coins: Coins,
  trophy: Trophy,
  zap: Zap,
} as const;

interface ProfileCardProps {
  username: string;
  displayName?: string | null;
  avatarUrl?: string | null;
  level: number;
  xp: number;
  nextLevelXp: number;
  league?: { name: string; className: string } | null;
  role?: string;
  joinedAt?: string | null;
  stats?: ProfileCardStat[];
  actions?: ReactNode;
  className?: string;
}

export function ProfileCard({
  username,
  displayName,
  avatarUrl,
  level,
  xp,
  nextLevelXp,
  league,
  role,
  joinedAt,
  stats = [],
  actions,
  className,
}: ProfileCardProps) {
  return (
    <section
      className={cn(
        'metal-panel relative overflow-hidden rounded-3xl p-5',
        className,
      )}
    >
      <div className="relative flex flex-col gap-5 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex min-w-0 items-center gap-4">
          <div className="relative">
            <Avatar name={username} src={avatarUrl} size="xl" />
            <span className="absolute -bottom-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full border-2 border-bg-card bg-accent-primary text-[10px] font-extrabold text-text-inverse">
              {level}
            </span>
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="truncate text-xl font-extrabold text-text-primary">
                {displayName ?? username}
              </h2>
              {league && <Badge className={league.className}>{league.name}</Badge>}
              {role && role !== 'user' && <Badge variant="gold">{role}</Badge>}
            </div>
            <p className="mt-1 text-xs text-text-muted">
              @{username}
              {joinedAt ? ` · в игре с ${joinedAt}` : ''}
            </p>
            <div className="mt-3 w-full max-w-sm">
              <div className="mb-1 flex justify-between text-[10px] font-semibold uppercase tracking-wide text-text-secondary">
                <span>До следующего уровня</span>
                <span className="font-score">
                  {formatNumber(xp)} / {formatNumber(nextLevelXp)} XP
                </span>
              </div>
              <ProgressBar value={xp} max={Math.max(1, nextLevelXp)} />
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 lg:justify-end">
          {stats.map((stat) => {
            const StatIcon = stat.icon ? STAT_ICONS[stat.icon] : null;
            return (
              <div
                key={stat.label}
                className={cn(
                  'rounded-2xl border px-4 py-3',
                  TONE_CLASS[stat.tone ?? 'lime'],
                )}
              >
                <p className="flex items-center gap-1 text-[9px] uppercase tracking-wide text-text-muted">
                  {StatIcon && <StatIcon className="h-3 w-3" />}
                  {stat.label}
                </p>
                <p className="mt-1 font-score text-lg font-bold">{stat.value}</p>
              </div>
            );
          })}
          {actions}
        </div>
      </div>
    </section>
  );
}
