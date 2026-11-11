import {
  ArrowUpDown,
  EyeOff,
  Grid3X3,
  HelpCircle,
  Layers3,
  Target,
  type LucideIcon,
} from 'lucide-react';
import { useReducedMotion } from 'framer-motion';
import { useCallback, useRef, type CSSProperties, type PointerEvent, type ReactNode } from 'react';

import { GameCoverArt } from '@/components/games/GameCoverArt';
import { GAME_META } from '@/constants/games';
import { useLowEffectsRef } from '@/hooks/useLowEffects';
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
    return <div className="radial-rays pointer-events-none absolute inset-0 opacity-25" />;
  }
  if (kind === 'grid') {
    return <div className="grid-pattern pointer-events-none absolute inset-0 opacity-30" />;
  }
  if (kind === 'diagonal') {
    return <div className="diagonal-pattern pointer-events-none absolute inset-0 opacity-30" />;
  }
  if (kind === 'tic-tac-toe') {
    return (
      <div className="pointer-events-none absolute inset-0 opacity-20">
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
        <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-gradient-to-b from-transparent via-white/30 to-transparent" />
      </div>
    );
  }
  return (
    <div className="pointer-events-none absolute inset-0 opacity-20 [background-image:repeating-linear-gradient(0deg,rgba(255,255,255,0.16)_0px,rgba(255,255,255,0.16)_1px,transparent_1px,transparent_6px)]" />
  );
}

function parallax(depth: number): CSSProperties {
  return {
    translate: `calc(var(--cover-px, 0) * ${depth}px) calc(var(--cover-py, 0) * ${depth * 0.72}px)`,
  };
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
  const reduceMotion = useReducedMotion();
  const lowEffects = useLowEffectsRef();
  const rootRef = useRef<HTMLDivElement>(null);
  const finePointerRef = useRef<boolean | null>(null);

  const handlePointerMove = useCallback(
    (event: PointerEvent<HTMLDivElement>) => {
      if (reduceMotion || lowEffects) {
        return;
      }
      if (finePointerRef.current === null) {
        finePointerRef.current =
          typeof window === 'undefined' ||
          typeof window.matchMedia !== 'function' ||
          window.matchMedia('(pointer: fine)').matches;
      }
      if (!finePointerRef.current) {
        return;
      }
      const node = rootRef.current;
      if (!node) {
        return;
      }
      const rect = node.getBoundingClientRect();
      const px = (event.clientX - rect.left) / rect.width - 0.5;
      const py = (event.clientY - rect.top) / rect.height - 0.5;
      node.style.setProperty('--cover-px', px.toFixed(3));
      node.style.setProperty('--cover-py', py.toFixed(3));
    },
    [reduceMotion, lowEffects],
  );

  const handlePointerLeave = useCallback(() => {
    const node = rootRef.current;
    if (!node) {
      return;
    }
    node.style.setProperty('--cover-px', '0');
    node.style.setProperty('--cover-py', '0');
  }, []);

  if (!meta) {
    return null;
  }
  const Glyph = GLYPHS[code] ?? Target;

  return (
    <div
      ref={rootRef}
      data-game-cover={code}
      onPointerMove={handlePointerMove}
      onPointerLeave={handlePointerLeave}
      className={cn(
        'group/cover isolate overflow-hidden',
        fill ? 'absolute inset-0' : 'relative',
        className,
      )}
      style={
        {
          '--cover-px': 0,
          '--cover-py': 0,
        } as CSSProperties
      }
    >
      <div className="cover-backdrop absolute inset-0 overflow-hidden">
        <img
          src={meta.cover}
          alt=""
          loading="lazy"
          decoding="async"
          className="game-card__cover-zoom absolute inset-0 h-full w-full scale-[1.03] object-cover opacity-100 saturate-[1.08] group-hover/cover:scale-[1.1] group-hover/cover:saturate-[1.18]"
          style={parallax(-3)}
        />
      </div>

      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background: `linear-gradient(135deg, ${meta.accentColor}52 0%, transparent 46%), linear-gradient(180deg, rgba(4,8,12,0.02) 0%, rgba(4,8,12,0.24) 52%, rgba(4,8,12,0.9) 100%)`,
        }}
      />
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'radial-gradient(130% 110% at 52% -10%, transparent 30%, rgba(2,5,9,0.55) 100%)',
        }}
      />
      <CoverPattern kind={PATTERNS[code] ?? 'diagonal'} />

      <div
        className="pointer-events-none absolute -right-10 -top-12 h-44 w-44 rounded-full blur-3xl transition-opacity duration-700 group-hover/cover:opacity-90"
        style={{ background: meta.accentColor, opacity: 0.26 }}
      />
      <div
        className="pointer-events-none absolute -left-1/3 top-0 h-full w-1/2 -skew-x-12 opacity-70"
        style={{
          background:
            'linear-gradient(90deg, transparent, rgba(255,255,255,0.13), transparent)',
        }}
      />

      <div className="pointer-events-none absolute inset-0 opacity-55">
        <GameCoverArt code={code} />
      </div>

      <div className="cover-noise pointer-events-none absolute inset-0 opacity-[0.12]" />

      <div
        className="pointer-events-none absolute inset-x-0 top-0 h-[3px]"
        style={{
          background: `linear-gradient(90deg, ${meta.accentColor}, transparent 72%)`,
        }}
      />

      {showGlyph && (
        <Glyph
          className="pointer-events-none absolute -left-4 -top-4 h-28 w-28 opacity-[0.05] transition-transform duration-700 group-hover/cover:rotate-6 group-hover/cover:scale-110"
          style={{ color: meta.accentColor }}
          strokeWidth={1.2}
        />
      )}

      {children}
    </div>
  );
}
