import {
  ArrowUpDown,
  EyeOff,
  Grid3X3,
  HelpCircle,
  Layers3,
  Target,
  type LucideIcon,
} from 'lucide-react';

import { GAME_META } from '@/constants/games';
import { PALETTE } from '@/constants/palette';
import { cn } from '@/utils/cn';

const ICONS: Record<string, LucideIcon> = {
  draft: Layers3,
  guess_player: HelpCircle,
  penalty: Target,
  tiki_taka_toe: Grid3X3,
  higher_lower: ArrowUpDown,
  mystery_player: EyeOff,
  pvp_penalty: Target,
  pvp_quiz: HelpCircle,
};

interface GameIconProps {
  code: string;
  className?: string;
  size?: 'sm' | 'md' | 'lg';
}

const SIZES = {
  sm: 'h-9 w-9 rounded-xl [&>svg]:h-4 [&>svg]:w-4',
  md: 'h-12 w-12 rounded-2xl [&>svg]:h-6 [&>svg]:w-6',
  lg: 'h-16 w-16 rounded-2xl [&>svg]:h-8 [&>svg]:w-8',
};

export function GameIcon({ code, className, size = 'md' }: GameIconProps) {
  const Icon = ICONS[code] ?? Target;
  const accent = GAME_META[code]?.accentColor ?? PALETTE.emerald;
  return (
    <span
      className={cn(
        'inline-flex items-center justify-center border',
        SIZES[size],
        className,
      )}
      style={{
        color: accent,
        borderColor: `${accent}33`,
        background: `linear-gradient(145deg, ${accent}1f, rgba(0,0,0,0.25))`,
        boxShadow: `inset 0 1px 0 rgba(255,255,255,0.08), 0 12px 24px -16px ${accent}88`,
      }}
    >
      <Icon />
    </span>
  );
}
