import { useQuery } from '@tanstack/react-query';
import { Menu, Zap } from 'lucide-react';
import { Link } from 'react-router-dom';

import { AppTopNav } from '@/components/layout/AppTopNav';
import { Logo } from '@/components/layout/Logo';
import { UserMenu } from '@/components/layout/UserMenu';
import { CoinBalance } from '@/components/economy/CoinBalance';
import { RatingBadge } from '@/components/economy/RatingBadge';
import { SoundToggle } from '@/components/ui/SoundToggle';
import { Tooltip } from '@/components/ui/Tooltip';
import { economyService } from '@/services/economyService';
import { ratingService } from '@/services/ratingService';
import { useMe } from '@/hooks/useMe';
import { useUiStore } from '@/stores/uiStore';
import { formatNumber } from '@/utils/format';

export function Header() {
  const setMobileMenuOpen = useUiStore((state) => state.setMobileMenuOpen);
  const { data: me } = useMe();
  const { data: progress } = useQuery({
    queryKey: ['economy', 'progress'],
    queryFn: economyService.progress,
    staleTime: 30_000,
  });
  const { data: myRating } = useQuery({
    queryKey: ['leaderboard', 'me'],
    queryFn: ratingService.me,
    staleTime: 60_000,
  });

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-bg-primary/80 shadow-[0_18px_44px_-32px_rgba(0,0,0,0.95)] backdrop-blur-2xl">
      <div className="pointer-events-none absolute inset-x-0 bottom-0 h-px bg-gradient-to-r from-transparent via-accent-primary/25 to-transparent" />
      <div className="mx-auto flex h-16 w-full max-w-[1680px] items-center gap-2 px-3 sm:gap-3 sm:px-5 lg:px-10 xl:px-12">
        <button
          type="button"
          onClick={() => setMobileMenuOpen(true)}
          className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-border bg-bg-card text-text-secondary transition-colors hover:text-text-primary lg:hidden"
          aria-label="Открыть меню"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="shrink-0 lg:hidden">
          <Logo compact />
        </div>
        <div className="hidden shrink-0 lg:block">
          <Logo />
        </div>

        <div className="mx-auto flex min-w-0 items-center">
          <AppTopNav />
        </div>

        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          <div className="hidden items-center gap-2 md:flex">
            <Tooltip content="Уровень и накопленный опыт">
              <span className="flex items-center gap-1.5 rounded-full border border-accent-primary/20 bg-accent-primary/10 px-2.5 py-1.5 text-xs font-bold text-accent-primary">
                <Zap className="h-3.5 w-3.5" />
                LVL {me?.profile?.level ?? progress?.level ?? '—'}
              </span>
            </Tooltip>
            <span className="hidden text-xs text-text-muted xl:block">
              {formatNumber(me?.profile?.xp ?? progress?.xp)} XP
            </span>
          </div>
          <Link to="/app/leaderboard" className="hidden sm:block">
            <RatingBadge
              rating={myRating?.global_rating}
              rank={myRating?.global_rank}
              compact
            />
          </Link>
          <SoundToggle className="hidden sm:flex" />
          <Link to="/app/shop/packs">
            <CoinBalance size="sm" className="sm:h-9 sm:px-3" />
          </Link>
          <UserMenu />
        </div>
      </div>
    </header>
  );
}
