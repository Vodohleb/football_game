import { Check, Shield, Sparkles } from 'lucide-react';
import { useReducedMotion } from 'framer-motion';
import { useCallback, useId, useState, type PointerEvent, type ReactNode } from 'react';

import { normalizeCard } from '@/components/cards/playerCardData';
import { cn } from '@/utils/cn';
import { rarityStyle } from '@/utils/rarity';
import type { Card, CardSnapshot } from '@/types/api';

export type PlayerCardSize = 'xs' | 'sm' | 'md' | 'lg';

interface PlayerCardProps {
  card: Card | CardSnapshot;
  size?: PlayerCardSize;
  selected?: boolean;
  onClick?: () => void;
  disabled?: boolean;
  footer?: ReactNode;
  badge?: ReactNode;
  showStats?: boolean;
  className?: string;
  highlightStat?: string;
  interactive?: boolean;
}

const SIZES: Record<
  PlayerCardSize,
  {
    wrapper: string;
    rating: string;
    position: string;
    name: string;
    meta: string;
    stats: string;
    chip: string;
    portrait: string;
    showPortrait: boolean;
  }
> = {
  xs: {
    wrapper: 'p-2 rounded-xl',
    rating: 'text-xl',
    position: 'text-[8px]',
    name: 'text-[10px]',
    meta: 'text-[8px]',
    stats: 'text-[9px]',
    chip: 'px-1.5 py-0 text-[8px]',
    portrait: 'h-9 w-9',
    showPortrait: false,
  },
  sm: {
    wrapper: 'p-2.5 rounded-2xl aspect-[5/7]',
    rating: 'text-2xl sm:text-3xl',
    position: 'text-[9px]',
    name: 'text-xs',
    meta: 'text-[9px]',
    stats: 'text-[10px]',
    chip: 'px-1.5 py-0 text-[8px]',
    portrait: 'h-full w-full',
    showPortrait: true,
  },
  md: {
    wrapper: 'p-3.5 rounded-2xl aspect-[5/7]',
    rating: 'text-4xl',
    position: 'text-[10px]',
    name: 'text-sm',
    meta: 'text-[10px]',
    stats: 'text-xs',
    chip: 'px-2 py-0.5 text-[9px]',
    portrait: 'h-full w-full',
    showPortrait: true,
  },
  lg: {
    wrapper: 'p-5 rounded-3xl aspect-[5/7]',
    rating: 'text-5xl',
    position: 'text-[11px]',
    name: 'text-lg',
    meta: 'text-[11px]',
    stats: 'text-sm',
    chip: 'px-2.5 py-0.5 text-[10px]',
    portrait: 'h-full w-full',
    showPortrait: true,
  },
};

const STAT_COLUMNS = [
  { key: 'pace', label: 'PAC' },
  { key: 'shooting', label: 'SHO' },
  { key: 'passing', label: 'PAS' },
  { key: 'dribbling', label: 'DRI' },
  { key: 'defending', label: 'DEF' },
  { key: 'physical', label: 'PHY' },
] as const;

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

function PatternLayer({ pattern }: { pattern: string }) {
  if (pattern === 'none') {
    return null;
  }
  const className =
    pattern === 'grid'
      ? 'grid-pattern opacity-50'
      : pattern === 'rays'
        ? 'radial-rays opacity-70'
        : pattern === 'hex'
          ? 'opacity-40 [background-image:radial-gradient(circle_at_25%_25%,rgba(255,255,255,0.12)_0_1px,transparent_1.5px),radial-gradient(circle_at_75%_75%,rgba(255,255,255,0.1)_0_1px,transparent_1.5px)] [background-size:18px_18px]'
          : pattern === 'cosmic'
            ? 'opacity-50 [background-image:radial-gradient(circle_at_20%_30%,rgba(255,255,255,0.35)_0_1px,transparent_1.6px),radial-gradient(circle_at_70%_15%,rgba(255,255,255,0.25)_0_1px,transparent_1.6px),radial-gradient(circle_at_55%_75%,rgba(255,255,255,0.2)_0_1px,transparent_1.6px)] [background-size:57px_57px,83px_83px,101px_101px]'
            : 'diagonal-pattern opacity-50';
  return <div className={cn('pointer-events-none absolute inset-0', className)} />;
}

function PlayerSilhouette({
  accent,
  accentSoft,
  name,
}: {
  accent: string;
  accentSoft: string;
  name: string;
}) {
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '');
  return (
    <div className="absolute inset-0 overflow-hidden">
      <div
        className="absolute inset-0"
        style={{
          background: `radial-gradient(70% 68% at 50% 82%, ${accentSoft}, transparent 72%)`,
        }}
      />
      <span
        className="pointer-events-none absolute -bottom-2 left-1/2 -translate-x-1/2 select-none font-display text-[clamp(2rem,9vw,4.5rem)] font-extrabold leading-none tracking-tighter text-white/[0.06]"
        aria-hidden
      >
        {initials(name)}
      </span>
      <svg
        viewBox="18 18 164 214"
        preserveAspectRatio="xMidYMax meet"
        className="absolute inset-0 h-full w-full drop-shadow-[0_18px_24px_rgba(0,0,0,0.55)]"
        aria-hidden
      >
        <defs>
          <linearGradient id={`jersey-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={accent} stopOpacity="0.95" />
            <stop offset="0.55" stopColor={accent} stopOpacity="0.42" />
            <stop offset="1" stopColor="#0b1016" stopOpacity="0.98" />
          </linearGradient>
          <linearGradient id={`skin-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#d5dde5" />
            <stop offset="1" stopColor="#7c8896" />
          </linearGradient>
          <linearGradient id={`rim-${uid}`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#fff" stopOpacity="0.5" />
            <stop offset="0.5" stopColor="#fff" stopOpacity="0" />
            <stop offset="1" stopColor="#fff" stopOpacity="0.22" />
          </linearGradient>
        </defs>
        <ellipse cx="100" cy="224" rx="62" ry="10" fill="#000" opacity="0.4" />
        <circle cx="100" cy="60" r="28" fill={`url(#skin-${uid})`} opacity="0.92" />
        <circle cx="100" cy="60" r="28" fill="none" stroke={`url(#rim-${uid})`} strokeWidth="2" opacity="0.6" />
        <path d="M99 85 L99 101 L107 106 L93 106 L101 85Z" fill="#9aa7b4" opacity="0.9" />
        <path d="M71 91 Q100 78 129 91 L146 108 L156 176 L129 184 L124 126 L76 126 L71 184 L44 176 L54 108 Z" fill={`url(#jersey-${uid})`} />
        <path d="M71 91 Q100 78 129 91 L132 101 Q100 90 68 101 Z" fill="#fff" opacity="0.2" />
        <path d="M88 126 L88 184 M112 126 L112 184" stroke="#fff" strokeOpacity="0.14" strokeWidth="2" />
        <path d="M44 176 L71 184 L76 126 L62 122 Z" fill="#000" opacity="0.18" />
        <path d="M156 176 L129 184 L124 126 L138 122 Z" fill="#000" opacity="0.18" />
        <circle cx="100" cy="148" r="13" fill="rgba(0,0,0,0.28)" stroke="#fff" strokeOpacity="0.24" strokeWidth="2" />
        <text
          x="100"
          y="152"
          textAnchor="middle"
          fill="#fff"
          fillOpacity="0.72"
          fontFamily="Manrope, sans-serif"
          fontSize="10"
          fontWeight="800"
          letterSpacing="0.5"
        >
          {initials(name)}
        </text>
      </svg>
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background: `radial-gradient(120% 70% at 50% 0%, transparent 40%, rgba(0,0,0,0.55) 100%)`,
        }}
      />
    </div>
  );
}

function StatRow({
  label,
  value,
  highlighted,
  accent,
  compact,
}: {
  label: string;
  value: number | null | undefined;
  highlighted?: boolean;
  accent: string;
  compact?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-1.5">
      <span className={cn('font-semibold uppercase tracking-wide text-white/50', compact && 'text-[8px]')}>
        {label}
      </span>
      <span
        className={cn(
          'font-score font-bold tabular-nums',
          highlighted ? 'text-white' : 'text-white/90',
          compact && 'text-[10px]',
        )}
        style={highlighted ? { color: accent } : undefined}
      >
        {value === null || value === undefined ? '?' : value}
      </span>
    </div>
  );
}

export function PlayerCard({
  card,
  size = 'md',
  selected = false,
  onClick,
  disabled = false,
  footer,
  badge,
  showStats = true,
  className,
  highlightStat,
  interactive,
}: PlayerCardProps) {
  const data = normalizeCard(card);
  const style = rarityStyle(data.rarity);
  const sizing = SIZES[size];
  const reduceMotion = useReducedMotion();
  const [imageFailed, setImageFailed] = useState(false);
  const [tilt, setTilt] = useState({ x: 0, y: 0 });

  const canTilt = (interactive ?? true) && size !== 'xs' && !reduceMotion && !disabled;

  const handlePointerMove = useCallback(
    (event: PointerEvent<HTMLElement>) => {
      if (!canTilt) {
        return;
      }
      const node = event.currentTarget;
      const rect = node.getBoundingClientRect();
      const px = (event.clientX - rect.left) / rect.width - 0.5;
      const py = (event.clientY - rect.top) / rect.height - 0.5;
      setTilt({ x: -py * 9, y: px * 11 });
    },
    [canTilt],
  );

  const handlePointerLeave = useCallback(() => {
    setTilt({ x: 0, y: 0 });
  }, []);

  const showPhoto = Boolean(data.photoUrl) && !imageFailed && sizing.showPortrait;

  const content = (
    <>
      <div
        className="pointer-events-none absolute inset-0"
        style={{ background: style.surface }}
      />
      <PatternLayer pattern={style.pattern} />
      <div
        className="pointer-events-none absolute inset-0 opacity-80"
        style={{
          background: `linear-gradient(160deg, rgba(255,255,255,0.14) 0%, transparent 28%, transparent 72%, rgba(0,0,0,0.45) 100%)`,
        }}
      />
      <div
        className="pointer-events-none absolute inset-x-0 top-0 h-px"
        style={{ background: `linear-gradient(90deg, transparent, ${style.edge}, transparent)` }}
      />
      <div className="card-sheen pointer-events-none absolute inset-y-0 -left-1/3 w-2/3" />
      <div className="foil pointer-events-none absolute inset-0 opacity-50" />

      <div className="relative flex items-start justify-between gap-2">
        <div className="flex items-end gap-1.5">
          <span
            className={cn('font-score font-bold leading-none text-white drop-shadow', sizing.rating)}
          >
            {data.rating > 0 ? data.rating : '?'}
          </span>
          <span
            className={cn(
              'mb-0.5 rounded-md border px-1 py-0.5 font-bold uppercase tracking-[0.16em]',
              sizing.position,
              'border-white/15 bg-black/25 text-white/70',
            )}
          >
            {data.position}
          </span>
        </div>
        <div className="flex min-w-0 flex-col items-end gap-1">
          {badge}
          <span
            className={cn(
              'inline-flex items-center gap-1 rounded-full border font-bold uppercase tracking-wider',
              sizing.chip,
              style.chip,
            )}
          >
            {data.rarity === 'legend' || data.rarity === 'icon' ? (
              <Sparkles className="h-2.5 w-2.5" />
            ) : null}
            {style.label}
          </span>
        </div>
      </div>

      {sizing.showPortrait ? (
        <div className="relative -mx-1 mt-1.5 min-h-0 flex-1 overflow-hidden rounded-xl">
          <div className="absolute inset-0 bg-black/10" />
          <div className={cn('absolute inset-0', sizing.portrait)}>
            {showPhoto ? (
              <img
                src={data.photoUrl ?? ''}
                alt={data.fullName}
                loading="lazy"
                decoding="async"
                className="h-full w-full object-cover object-top"
                onError={() => setImageFailed(true)}
              />
            ) : (
              <PlayerSilhouette
                accent={style.accent}
                accentSoft={style.accentSoft}
                name={data.name}
              />
            )}
          </div>
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-12 bg-gradient-to-t from-black/70 to-transparent" />
        </div>
      ) : (
        <div className="relative mt-1.5 flex items-center gap-2">
          <div
            className={cn(
              'flex shrink-0 items-center justify-center rounded-full border border-white/20 bg-white/10 font-display font-bold text-white backdrop-blur',
              sizing.portrait,
            )}
          >
            {initials(data.name)}
          </div>
          <div className="min-w-0 flex-1">
            <div className={cn('truncate font-display font-bold text-white', sizing.name)}>
              {data.name}
            </div>
            <div className={cn('truncate text-white/50', sizing.meta)}>
              {data.nationality} · {data.club}
            </div>
          </div>
        </div>
      )}

      {sizing.showPortrait && (
        <div className="relative mt-1.5">
          <div className={cn('truncate font-display font-extrabold text-white', sizing.name)}>
            {data.name}
          </div>
          <div className={cn('mt-0.5 flex items-center gap-1 truncate text-white/50', sizing.meta)}>
            <span className="truncate">{data.club}</span>
            <span className="opacity-40">·</span>
            <span className="shrink-0">{data.nationality}</span>
          </div>
        </div>
      )}

      {showStats && (
        <div
          className={cn(
            'relative mt-1.5 grid grid-cols-3 gap-x-2 gap-y-0.5 border-t border-white/10 pt-1.5',
            sizing.stats,
          )}
        >
          {STAT_COLUMNS.map((stat) => (
            <StatRow
              key={stat.key}
              label={stat.label}
              value={data.stats[stat.key]}
              highlighted={highlightStat === stat.key}
              accent={style.accent}
              compact={size === 'xs'}
            />
          ))}
        </div>
      )}

      {footer && <div className="relative mt-2">{footer}</div>}

      {selected && (
        <span className="absolute inset-0 rounded-[inherit] ring-2 ring-accent-primary">
          <span className="absolute right-2 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-accent-primary text-bg-primary shadow-lg">
            <Check className="h-4 w-4" strokeWidth={3} />
          </span>
        </span>
      )}
    </>
  );

  const classes = cn(
    'group relative isolate flex w-full flex-col overflow-hidden border text-left transition-[transform,box-shadow,border-color] duration-300 ease-out',
    'shadow-[0_24px_50px_-26px_rgba(0,0,0,0.95)]',
    style.border,
    style.glow,
    sizing.wrapper,
    canTilt && 'will-change-transform',
    onClick && !disabled && 'cursor-pointer hover:shadow-[0_36px_70px_-30px_rgba(0,0,0,1)]',
    disabled && 'opacity-60 saturate-50',
    selected && 'ring-2 ring-accent-primary',
    className,
  );

  const transform = canTilt
    ? `perspective(1000px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg) scale(${tilt.x || tilt.y ? 1.015 : 1})`
    : undefined;

  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        disabled={disabled}
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        style={{ transform }}
        className={classes}
      >
        {content}
      </button>
    );
  }

  return (
    <div
      onPointerMove={handlePointerMove}
      onPointerLeave={handlePointerLeave}
      style={{ transform }}
      className={classes}
    >
      {content}
    </div>
  );
}

export function CardPlaceholder({
  position,
  className,
  onClick,
}: {
  position: string;
  className?: string;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={cn(
        'relative flex h-full min-h-24 w-full flex-col items-center justify-center gap-1.5 overflow-hidden rounded-2xl border border-dashed border-white/20 bg-black/25 text-white/40 transition-all hover:border-accent-primary/60 hover:bg-accent-primary/5 hover:text-accent-primary',
        className,
      )}
    >
      <span className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
      <span className="relative flex h-8 w-8 items-center justify-center rounded-full border border-white/15 bg-white/5 transition-colors hover:border-accent-primary/40">
        <Shield className="h-4 w-4" />
      </span>
      <span className="relative text-[9px] font-bold uppercase tracking-[0.15em]">
        {position}
      </span>
    </button>
  );
}
