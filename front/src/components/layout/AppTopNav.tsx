import {
  Gamepad2,
  Shield,
  ShoppingBag,
  Sparkles,
  Swords,
  Trophy,
  type LucideIcon,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';

import { PALETTE } from '@/constants/palette';
import { cn } from '@/utils/cn';

interface TopNavItem {
  to: string;
  label: string;
  short: string;
  icon: LucideIcon;
  accent: string;
}

const ITEMS: TopNavItem[] = [
  { to: '/app/games', label: 'Играть', short: 'Play', icon: Gamepad2, accent: PALETTE.emerald },
  { to: '/app/club/squad', label: 'My Club', short: 'Club', icon: Shield, accent: PALETTE.purple },
  {
    to: '/app/club/collection',
    label: 'Коллекция',
    short: 'Cards',
    icon: Sparkles,
    accent: PALETTE.cyan,
  },
  { to: '/app/shop/packs', label: 'Паки', short: 'Packs', icon: ShoppingBag, accent: PALETTE.gold },
  {
    to: '/app/competitions',
    label: 'Competitions',
    short: 'PvP',
    icon: Swords,
    accent: PALETTE.blue,
  },
  { to: '/app/leaderboard', label: 'Рейтинг', short: 'Rank', icon: Trophy, accent: PALETTE.gold },
];

export function AppTopNav() {
  return (
    <nav className="hidden items-center gap-1 lg:flex" aria-label="Основная навигация">
      {ITEMS.map((item) => (
        <NavLink
          key={item.to}
          to={item.to}
          className={({ isActive }) =>
            cn(
              'group relative flex items-center gap-2 rounded-xl px-2.5 py-2 text-xs font-semibold transition-all duration-200',
              isActive
                ? 'bg-white/[0.06] text-white'
                : 'text-text-secondary hover:bg-white/[0.04] hover:text-white',
            )
          }
        >
          {({ isActive }) => (
            <>
              <item.icon
                className="h-4 w-4 transition-transform group-hover:scale-110"
                style={{ color: isActive ? item.accent : undefined }}
              />
              <span className="hidden xl:block">{item.label}</span>
              <span className="xl:hidden">{item.short}</span>
              <span
                className={cn(
                  'absolute inset-x-2 -bottom-px h-0.5 rounded-full transition-opacity',
                  isActive ? 'opacity-100' : 'opacity-0 group-hover:opacity-40',
                )}
                style={{ background: item.accent }}
              />
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}
