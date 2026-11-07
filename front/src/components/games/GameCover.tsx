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
          className="absolute inset-0 h-full w-full scale-[1.06] object-cover opacity-75 blur-[1.5px] saturate-[0.85] transition-[scale,opacity,filter] duration-[1100ms] ease-out group-hover/cover:scale-[1.11] group-hover/cover:opacity-90 group-hover/cover:blur-[0.6px]"
          style={parallax(-3)}
        />
      </div>

      <div
        className="pointer-events-none absolute inset-0 transition-opacity duration-500 group-hover/cover:opacity-100"
        style={{
          background: `radial-gradient(110% 120% at 82% 4%, ${meta.accentColor}45, transparent 55%), linear-gradient(180deg, rgba(8,11,16,0.34) 0%, rgba(8,11,16,0.58) 54%, rgba(8,11,16,0.97) 100%)`,
          opacity: 1,
        }}
      />
      <CoverPattern kind={PATTERNS[code] ?? 'diagonal'} />

      <div
        className="pointer-events-none absolute -right-10 -top-12 h-44 w-44 rounded-full blur-3xl transition-all duration-700 group-hover/cover:opacity-100"
        style={{ background: meta.accentColor, opacity: 0.24 }}
      />
      <div
        className="pointer-events-none absolute inset-x-0 top-0 h-1/2 opacity-60"
        style={{
          background: `linear-gradient(180deg, rgba(255,255,255,0.09), transparent 70%)`,
        }}
      />

      <div
        className="pointer-events-none absolute inset-x-0 bottom-0 h-2/3"
        style={{
          background:
            'linear-gradient(180deg, transparent 0%, rgba(6,9,14,0.32) 58%, rgba(6,9,14,0.92) 100%)',
        }}
      />

      <GameCoverArt code={code} />

      <div className="cover-noise pointer-events-none absolute inset-0 opacity-[0.14]" />

      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'linear-gradient(90deg, rgba(6,9,14,0.82) 0%, rgba(6,9,14,0.48) 34%, transparent 62%)',
        }}
      />

      {showGlyph && (
        <Glyph
          className="pointer-events-none absolute -left-4 -top-4 h-28 w-28 opacity-[0.055] transition-transform duration-700 group-hover/cover:rotate-6 group-hover/cover:scale-110"
          style={{ color: meta.accentColor }}
          strokeWidth={1.2}
        />
      )}

      {children}
    </div>
  );
}
