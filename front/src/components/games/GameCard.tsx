import { ArrowRight, Sparkles } from 'lucide-react';
import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';

import { GameCover } from '@/components/games/GameCover';
import { GameIcon } from '@/components/games/GameIcon';
import { Badge } from '@/components/ui/Badge';
import { GAME_META, type GameCategory } from '@/constants/games';
import { cn } from '@/utils/cn';

const CATEGORY_LABEL: Record<GameCategory, string> = {
  all: 'Все игры',
  knowledge: 'Знания',
  reaction: 'Реакция',
  squad: 'Состав',
};

const DIFFICULTY_TONE: Record<string, 'success' | 'warning' | 'danger'> = {
  'Лёгкая': 'success',
  'Средняя': 'warning',
  'Сложная': 'danger',
};

interface GameCardProps {
  code: string;
  to?: string;
  className?: string;
  compact?: boolean;
}

export function GameCard({ code, to, className, compact = false }: GameCardProps) {
  const meta = GAME_META[code];

  if (!meta) {
    return null;
  }

  return (
    <Link
      to={to ?? meta.route}
      className={cn(
        'game-card group flex flex-col overflow-hidden rounded-3xl border border-white/10',
        className,
      )}
      style={{ '--game-accent': meta.accentColor } as CSSProperties}
    >
      <GameCover
        code={code}
        className={cn('shrink-0', compact ? 'h-40' : 'h-52')}
      >
        <div className="absolute inset-x-0 top-0 flex items-start justify-between gap-2 p-3">
          <Badge className="border-white/25 bg-black/50 text-white backdrop-blur">
            {CATEGORY_LABEL[meta.category]}
          </Badge>
          <Badge variant={DIFFICULTY_TONE[meta.difficulty] ?? 'warning'}>
            {meta.difficulty}
          </Badge>
        </div>
        <div className="absolute inset-x-0 bottom-0 flex items-end justify-between gap-3 p-3">
          <h3 className="font-display text-xl font-black uppercase italic leading-none tracking-tight text-white drop-shadow-[0_4px_14px_rgba(0,0,0,0.9)]">
            {meta.title}
          </h3>
          <GameIcon code={code} size={compact ? 'md' : 'lg'} className="shrink-0" />
        </div>
      </GameCover>

      <div className="flex flex-1 flex-col gap-2 p-4">
        <p className="line-clamp-2 text-sm text-text-secondary">{meta.description}</p>
        <div className="mt-auto flex items-center justify-between gap-2 pt-2">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-text-muted">
            <Sparkles className="h-3 w-3" style={{ color: meta.accentColor }} />
            {meta.modes.map((mode) => mode.label).join(' · ')}
          </span>
          <span className="inline-flex items-center gap-1 text-xs font-bold text-accent-primary">
            Играть
            <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-1" />
          </span>
        </div>
      </div>
    </Link>
  );
}
