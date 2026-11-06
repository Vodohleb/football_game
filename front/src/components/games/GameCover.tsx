import {
  ArrowUpDown,
  EyeOff,
  Grid3X3,
  HelpCircle,
  Layers3,
  Target,
  type LucideIcon,
} from 'lucide-react';
import type { ReactNode } from 'react';

import { GAME_META } from '@/constants/games';
import { cn } from '@/utils/cn';

const GLYPHS: Record<string, LucideIcon> = {
  draft: Layers3,
  guess_player: HelpCircle,
  penalty: Target,
  tiki_taka_toe: Grid3X3,
  higher_lower: ArrowUpDown,
  mystery_player: EyeOff,
};

const PATTERNS: Record<string, string> = {
  draft: 'diagonal',
  guess_player: 'rays',
  penalty: 'grid',
  tiki_taka_toe: 'tic-tac-toe',
  higher_lower: 'split',
  mystery_player: 'scan',
};

function CoverPattern({ kind }: { kind: string }) {
  if (kind === 'rays') {
    return <div className="radial-rays pointer-events-none absolute inset-0 opacity-30" />;
  }
  if (kind === 'grid') {
    return <div className="grid-pattern pointer-events-none absolute inset-0 opacity-40" />;
  }
  if (kind === 'diagonal') {
    return <div className="diagonal-pattern pointer-events-none absolute inset-0 opacity-40" />;
  }
  if (kind === 'tic-tac-toe') {
    return (
      <div className="pointer-events-none absolute inset-0 opacity-25">
        <div className="absolute inset-y-0 left-1/3 w-px bg-white" />
        <div className="absolute inset-y-0 left-2/3 w-px bg-white" />
        <div className="absolute inset-x-0 top-1/3 h-px bg-white" />
        <div className="absolute inset-x-0 top-2/3 h-px bg-white" />
      </div>
    );
  }
  if (kind === 'split') {
    return (
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-gradient-to-b from-transparent via-white/40 to-transparent" />
      </div>
    );
  }
  return (
    <div className="pointer-events-none absolute inset-0 opacity-25 [background-image:repeating-linear-gradient(0deg,rgba(255,255,255,0.16)_0px,rgba(255,255,255,0.16)_1px,transparent_1px,transparent_6px)]" />
  );
}

interface GameCoverProps {
  code: string;
  className?: string;
  children?: ReactNode;
  showGlyph?: boolean;
  fill?: boolean;
}

export function GameCover({
  code,
  className,
  children,
  showGlyph = true,
  fill = false,
}: GameCoverProps) {
  const meta = GAME_META[code];
  if (!meta) {
    return null;
  }
  const Glyph = GLYPHS[code] ?? Target;

  return (
    <div
      className={cn(
        'isolate overflow-hidden',
        fill ? 'absolute inset-0' : 'relative',
        className,
      )}
    >
      <img
        src={meta.cover}
        alt=""
        loading="lazy"
        decoding="async"
        className="absolute inset-0 h-full w-full object-cover opacity-90 transition-transform duration-[900ms] ease-out group-hover:scale-110"
      />
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background: `radial-gradient(110% 120% at 85% 0%, ${meta.accentColor}45, transparent 55%), linear-gradient(180deg, rgba(8,11,16,0.1) 0%, rgba(8,11,16,0.45) 55%, rgba(8,11,16,0.95) 100%)`,
        }}
      />
      <CoverPattern kind={PATTERNS[code] ?? 'diagonal'} />
      <div
        className="pointer-events-none absolute -right-8 -top-10 h-36 w-36 rounded-full blur-3xl transition-opacity duration-500 group-hover:opacity-90"
        style={{ background: meta.accentColor, opacity: 0.28 }}
      />
      {showGlyph && (
        <>
          <Glyph
            className="pointer-events-none absolute -right-3 -top-2 h-28 w-28 opacity-[0.12] transition-transform duration-700 group-hover:rotate-6 group-hover:scale-110"
            style={{ color: meta.accentColor }}
            strokeWidth={1.2}
          />
          <span
            className="pointer-events-none absolute bottom-3 right-4 font-display text-5xl font-extrabold opacity-[0.08]"
            style={{ color: meta.accentColor }}
          >
            {meta.short.slice(0, 2).toUpperCase()}
          </span>
        </>
      )}
      {children}
    </div>
  );
}
