import { Check, Shield } from 'lucide-react';
import { useReducedMotion } from 'framer-motion';
import {
  useCallback,
  useState,
  type CSSProperties,
  type PointerEvent,
  type ReactNode,
} from 'react';

import { CardIdentityRow } from '@/components/cards/CardIdentityRow';
import { normalizeCard } from '@/components/cards/playerCardData';
import { PlayerPortrait, initials } from '@/components/players/PlayerPortrait';
import { RarityBadge } from '@/components/ui/RarityBadge';
import { playSfx } from '@/services/soundService';
import { cn } from '@/utils/cn';
import { rarityStyle } from '@/utils/rarity';
import type { Card, CardSnapshot } from '@/types/api';

export type PlayerCardSize = 'xs' | 'sm' | 'md' | 'lg';

export interface PlayerCardProps {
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
  showRarity?: boolean;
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
    padding: string;
  }
> = {
  xs: {
    wrapper: 'rounded-xl',
    rating: 'text-lg',
    position: 'text-[7px]',
    name: 'text-[10px]',
    meta: 'text-[8px]',
    stats: 'text-[9px]',
    chip: 'px-1 py-0 text-[7px]',
    portrait: 'h-9 w-9',
    showPortrait: false,
    padding: 'p-1.5',
  },
  sm: {
    wrapper: 'aspect-[5/7] rounded-2xl',
    rating: 'text-2xl sm:text-3xl',
    position: 'text-[9px]',
    name: 'text-xs',
    meta: 'text-[9px]',
    stats: 'text-[10px]',
    chip: 'px-1.5 py-0 text-[8px]',
    portrait: 'h-full w-full',
    showPortrait: true,
    padding: 'p-2.5',
  },
  md: {
    wrapper: 'aspect-[5/7] rounded-[1.35rem]',
    rating: 'text-4xl',
    position: 'text-[10px]',
    name: 'text-sm',
    meta: 'text-[10px]',
    stats: 'text-xs',
    chip: 'px-2 py-0.5 text-[9px]',
    portrait: 'h-full w-full',
    showPortrait: true,
    padding: 'p-3.5',
  },
  lg: {
    wrapper: 'aspect-[5/7] rounded-[1.7rem]',
    rating: 'text-5xl',
    position: 'text-[11px]',
    name: 'text-lg',
    meta: 'text-[11px]',
    stats: 'text-sm',
    chip: 'px-2.5 py-0.5 text-[10px]',
    portrait: 'h-full w-full',
    showPortrait: true,
    padding: 'p-5',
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

function PatternLayer({ pattern }: { pattern: string }) {
  if (pattern === 'none') {
    return null;
  }
  const className =
    pattern === 'grid'
      ? 'grid-pattern opacity-40'
      : pattern === 'rays'
        ? 'radial-rays opacity-60'
        : pattern === 'hex'
          ? 'opacity-30 [background-image:radial-gradient(circle_at_25%_25%,rgba(255,255,255,0.16)_0_1px,transparent_1.5px),radial-gradient(circle_at_75%_75%,rgba(255,255,255,0.14)_0_1px,transparent_1.5px)] [background-size:18px_18px]'
          : pattern === 'cosmic'
            ? 'opacity-60 [background-image:radial-gradient(circle_at_20%_30%,rgba(255,255,255,0.4)_0_1px,transparent_1.6px),radial-gradient(circle_at_70%_15%,rgba(255,255,255,0.3)_0_1px,transparent_1.6px),radial-gradient(circle_at_55%_75%,rgba(255,255,255,0.24)_0_1px,transparent_1.6px)] [background-size:57px_57px,83px_83px,101px_101px]'
            : 'diagonal-pattern opacity-40';
  return <div className={cn('pointer-events-none absolute inset-0', className)} />;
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
      <span className={cn('font-semibold uppercase tracking-wide text-white/45', compact && 'text-[8px]')}>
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
  showRarity = true,
}: PlayerCardProps) {
  const data = normalizeCard(card);
  const style = rarityStyle(data.rarity);
  const sizing = SIZES[size];
  const reduceMotion = useReducedMotion();
  const [tilt, setTilt] = useState({ x: 0, y: 0 });
  const [glare, setGlare] = useState({ x: 50, y: 0 });
  const [hovered, setHovered] = useState(false);

  const canTilt = (interactive ?? true) && size !== 'xs' && !reduceMotion && !disabled;
  const isTopTier = data.rarity === 'legend' || data.rarity === 'icon';

  const handlePointerMove = useCallback(
    (event: PointerEvent<HTMLElement>) => {
      if (!canTilt) {
        return;
      }
      const node = event.currentTarget;
      const rect = node.getBoundingClientRect();
      const px = (event.clientX - rect.left) / rect.width;
      const py = (event.clientY - rect.top) / rect.height;
      setTilt({ x: -(py - 0.5) * 11, y: (px - 0.5) * 13 });
      setGlare({ x: px * 100, y: py * 100 });
    },
    [canTilt],
  );

  const handlePointerEnter = useCallback(() => setHovered(true), []);

  const handlePointerLeave = useCallback(() => {
    setTilt({ x: 0, y: 0 });
    setGlare({ x: 50, y: 0 });
    setHovered(false);
  }, []);

  const content = (
    <>
      <div
        className="pointer-events-none absolute inset-0"
        style={{ background: style.surface }}
      />
      <PatternLayer pattern={style.pattern} />
      <div className="pointer-events-none absolute inset-0 holo-foil animate-holo opacity-40" />
      <div
        className="pointer-events-none absolute inset-0 opacity-80"
        style={{
          background:
            'linear-gradient(160deg, rgba(255,255,255,0.16) 0%, transparent 30%, transparent 70%, rgba(0,0,0,0.5) 100%)',
        }}
      />
      <div
        className="pointer-events-none absolute inset-x-0 top-0 h-px"
        style={{ background: `linear-gradient(90deg, transparent, ${style.edge}, transparent)` }}
      />
      <div className="card-sheen pointer-events-none absolute inset-y-0 -left-1/3 z-20 w-2/3" />
      {canTilt && (
        <div
          className="card-tilt-glare pointer-events-none absolute inset-0 z-10 transition-opacity duration-300"
          style={
            {
              '--glare-x': `${glare.x}%`,
              '--glare-y': `${glare.y}%`,
              opacity: hovered ? 1 : 0,
            } as CSSProperties
          }
        />
      )}

      {/* top bar */}
      <div className="relative z-10 flex items-start justify-between gap-2">
        <div className="flex items-end gap-1.5">
          <span
            className={cn(
              'font-score font-bold leading-none text-white drop-shadow-[0_2px_10px_rgba(0,0,0,0.6)]',
              sizing.rating,
            )}
          >
            {data.rating > 0 ? data.rating : '?'}
          </span>
          <span
            className={cn(
              'mb-0.5 rounded-md border px-1 py-0.5 font-bold uppercase tracking-[0.16em]',
              sizing.position,
              'border-white/15 bg-black/30 text-white/75 backdrop-blur',
            )}
          >
            {data.position}
          </span>
        </div>
        <div className="flex min-w-0 flex-col items-end gap-1">
          {badge}
          {showRarity && (
            <RarityBadge rarity={data.rarity} compact={size === 'xs' || size === 'sm'} />
          )}
        </div>
      </div>

      {sizing.showPortrait ? (
        <div className="relative z-0 -mx-1 mt-1.5 min-h-0 flex-1 overflow-hidden rounded-xl [mask-image:linear-gradient(180deg,black_78%,transparent_100%)]">
          <div className="absolute inset-0 bg-black/10" />
          <div className="absolute inset-0 flex items-end justify-center px-[9%] pb-[1%]">
            <div
              className="pointer-events-none absolute inset-x-[10%] bottom-[6%] h-[66%] rounded-full blur-2xl"
              style={{
                background: `radial-gradient(circle, ${style.accentSoft}, transparent 72%)`,
              }}
            />
            <div className="relative h-[90%] w-full">
              <PlayerPortrait
                name={data.name}
                photoUrl={data.photoUrl}
                club={data.club}
                accent={style.accent}
                accentSoft={style.accentSoft}
                className="transition-transform duration-500"
                imageClassName="object-contain object-bottom"
              />
            </div>
          </div>
          <div
            className="pointer-events-none absolute inset-x-0 top-0 h-16"
            style={{
              background: `linear-gradient(180deg, ${style.accentSoft}, transparent)`,
              opacity: 0.5,
            }}
          />
          {isTopTier && (
            <div className="pointer-events-none absolute inset-0 rarity-aurora animate-breathe" />
          )}
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-14 bg-gradient-to-t from-black/75 to-transparent" />
        </div>
      ) : (
        <div className="relative z-10 mt-1.5 flex items-center gap-2">
          <div className="relative shrink-0 overflow-hidden rounded-full border border-white/20 bg-white/10">
            <div className={cn('relative', sizing.portrait)}>
              <PlayerPortrait
                name={data.name}
                photoUrl={data.photoUrl}
                club={data.club}
                accent={style.accent}
                accentSoft={style.accentSoft}
              />
            </div>
          </div>
          <div className="min-w-0 flex-1">
            <div className={cn('truncate font-display font-bold text-white', sizing.name)}>
              {data.name}
            </div>
            <CardIdentityRow
              data={data}
              size="xs"
              showLeague
              className="mt-0.5"
            />
          </div>
        </div>
      )}

      {sizing.showPortrait && (
        <div className="relative z-10 mt-1.5">
          <div
            className={cn(
              'truncate font-display font-extrabold uppercase tracking-tight text-white',
              sizing.name,
            )}
          >
            {data.name}
          </div>
          {data.specialName && (
            <div
              className="truncate text-[9px] font-bold uppercase tracking-wide"
              style={{ color: style.accent }}
            >
              {data.specialName}
            </div>
          )}
          <CardIdentityRow
            data={data}
            size={
              size === 'lg' ? 'lg' : size === 'md' ? 'md' : 'sm'
            }
            compact={size !== 'lg'}
            showLeague={size !== 'xs'}
            className="mt-1"
          />
        </div>
      )}

      {showStats && (
        <div
          className={cn(
            'relative z-10 mt-1.5 grid grid-cols-3 gap-x-2 gap-y-0.5 border-t border-white/10 pt-1.5',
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

      {footer && <div className="relative z-10 mt-2">{footer}</div>}

      {selected && (
        <span className="pointer-events-none absolute inset-0 z-20 rounded-[inherit] ring-2 ring-accent-primary">
          <span className="absolute right-2 top-1/2 flex h-7 w-7 -translate-y-1/2 items-center justify-center rounded-full bg-accent-primary text-bg-primary shadow-lg">
            <Check className="h-4 w-4" strokeWidth={3} />
          </span>
        </span>
      )}
    </>
  );

  const classes = cn(
    'group relative isolate flex w-full flex-col overflow-hidden border text-left transition-[transform,box-shadow,border-color] duration-300 ease-out',
    'shadow-[0_26px_54px_-26px_rgba(0,0,0,0.95)]',
    style.border,
    style.glow,
    sizing.wrapper,
    sizing.padding,
    canTilt && 'will-change-transform',
    onClick && !disabled && 'cursor-pointer hover:shadow-[0_40px_80px_-30px_rgba(0,0,0,1)]',
    disabled && 'opacity-60 saturate-50',
    selected && 'ring-2 ring-accent-primary',
    className,
  );

  const transform = canTilt
    ? `perspective(1100px) rotateX(${tilt.x}deg) rotateY(${tilt.y}deg) scale(${tilt.x || tilt.y ? 1.03 : 1})`
    : undefined;

  const sharedProps = {
    onPointerMove: handlePointerMove,
    onPointerEnter: handlePointerEnter,
    onPointerLeave: handlePointerLeave,
    'data-rarity': data.rarity,
    'data-player-card': 'true',
  } as const;

  if (onClick) {
    return (
      <button
        type="button"
        onClick={() => {
          playSfx('pick');
          onClick();
        }}
        disabled={disabled}
        style={{ transform }}
        className={classes}
        {...sharedProps}
      >
        {content}
      </button>
    );
  }

  return (
    <div style={{ transform }} className={classes} {...sharedProps}>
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
      onClick={() => {
        playSfx('pick');
        onClick?.();
      }}
      className={cn(
        'relative flex h-full min-h-24 w-full flex-col items-center justify-center gap-1.5 overflow-hidden rounded-2xl border border-dashed border-white/20 bg-black/25 text-white/40 transition-all hover:border-accent-primary/60 hover:bg-accent-primary/5 hover:text-accent-primary',
        className,
      )}
    >
      <span className="pointer-events-none absolute inset-0 grid-pattern opacity-30" />
      <span className="pointer-events-none absolute inset-0 metal-panel opacity-30" />
      <span className="relative flex h-8 w-8 items-center justify-center rounded-full border border-white/15 bg-white/5 transition-colors">
        <Shield className="h-4 w-4" />
      </span>
      <span className="relative text-[9px] font-bold uppercase tracking-[0.15em]">
        {position}
      </span>
      <span className="relative font-score text-[8px] uppercase tracking-widest text-white/25">
        {initials(position)}
      </span>
    </button>
  );
}
