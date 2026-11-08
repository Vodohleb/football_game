import { useId, useState } from 'react';

import { cn } from '@/utils/cn';

export interface PlayerPortraitProps {
  name: string;
  photoUrl?: string | null;
  club?: string;
  accent?: string;
  accentSoft?: string;
  className?: string;
  imageClassName?: string;
  sizes?: string;
  loading?: 'lazy' | 'eager';
  priority?: boolean;
}

export function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('');
}

function hash(value: string): number {
  let result = 0;
  for (let index = 0; index < value.length; index += 1) {
    result = (result * 31 + value.charCodeAt(index)) % 360;
  }
  return result;
}

export function clubPalette(club: string | undefined): {
  primary: string;
  secondary: string;
  accent: string;
} {
  const base = hash(club ?? 'football-arena');
  return {
    primary: `hsl(${base} 68% 42%)`,
    secondary: `hsl(${(base + 28) % 360} 62% 26%)`,
    accent: `hsl(${(base + 180) % 360} 72% 62%)`,
  };
}

/**
 * Renders a real player photo when available and a deterministic,
 * club-coloured portrait bust as the fallback. Keeps the card layout
 * stable while images stream in and avoids empty grey placeholders.
 */
export function PlayerPortrait({
  name,
  photoUrl,
  club,
  accent,
  accentSoft,
  className,
  imageClassName,
  sizes,
  loading = 'lazy',
  priority = false,
}: PlayerPortraitProps) {
  const [failed, setFailed] = useState(false);
  const uid = useId().replace(/[^a-zA-Z0-9_-]/g, '');
  const palette = clubPalette(club);
  const jersey = accent ?? palette.primary;
  const jerseyDark = palette.secondary;
  const rim = palette.accent;
  const light = accentSoft ?? 'rgba(255,255,255,0.18)';

  if (photoUrl && !failed) {
    return (
      <div className={cn('relative h-full w-full overflow-hidden', className)}>
        <div
          className="pointer-events-none absolute inset-0"
          style={{
            background: `radial-gradient(62% 50% at 50% 76%, ${light}, transparent 70%)`,
          }}
        />
        <img
          src={photoUrl}
          alt={name}
          loading={priority ? 'eager' : loading}
          decoding="async"
          sizes={sizes}
          fetchPriority={priority ? 'high' : 'auto'}
          onError={() => setFailed(true)}
          className={cn('h-full w-full object-cover object-top', imageClassName)}
        />
        <div
          className="pointer-events-none absolute inset-0"
          style={{
            background: `radial-gradient(120% 70% at 50% 0%, transparent 45%, rgba(0,0,0,0.45) 100%)`,
          }}
        />
      </div>
    );
  }

  return (
    <div className={cn('relative h-full w-full overflow-hidden', className)}>
      <div
        className="absolute inset-0"
        style={{
          background: `radial-gradient(75% 62% at 50% 78%, ${light}, transparent 74%), linear-gradient(180deg, transparent 30%, rgba(0,0,0,0.35) 100%)`,
        }}
      />
      <span
        aria-hidden
        className="pointer-events-none absolute -bottom-3 left-1/2 -translate-x-1/2 select-none font-display text-[clamp(2.4rem,11vw,5rem)] font-extrabold leading-none tracking-tighter text-white/[0.07]"
      >
        {initials(name)}
      </span>
      <svg
        viewBox="0 0 200 240"
        preserveAspectRatio="xMidYMax meet"
        className="absolute inset-0 h-full w-full"
        aria-hidden
      >
        <defs>
          <linearGradient id={`jersey-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor={jersey} stopOpacity="0.96" />
            <stop offset="0.58" stopColor={jersey} stopOpacity="0.55" />
            <stop offset="1" stopColor={jerseyDark} stopOpacity="0.98" />
          </linearGradient>
          <linearGradient id={`skin-${uid}`} x1="0" y1="0" x2="1" y2="1">
            <stop offset="0" stopColor="#f0d9c4" />
            <stop offset="0.6" stopColor="#c9a98f" />
            <stop offset="1" stopColor="#8d6c57" />
          </linearGradient>
          <linearGradient id={`hair-${uid}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0" stopColor="#1d2129" />
            <stop offset="1" stopColor="#080a0e" />
          </linearGradient>
          <linearGradient id={`rim-${uid}`} x1="0" y1="0" x2="1" y2="0">
            <stop offset="0" stopColor="#ffffff" stopOpacity="0.55" />
            <stop offset="0.4" stopColor="#ffffff" stopOpacity="0.05" />
            <stop offset="1" stopColor={rim} stopOpacity="0.4" />
          </linearGradient>
          <radialGradient id={`halo-${uid}`} cx="0.5" cy="0.4" r="0.6">
            <stop offset="0" stopColor={rim} stopOpacity="0.5" />
            <stop offset="1" stopColor={rim} stopOpacity="0" />
          </radialGradient>
        </defs>

        <ellipse cx="100" cy="160" rx="86" ry="90" fill={`url(#halo-${uid})`} opacity="0.35" />

        <ellipse cx="100" cy="238" rx="72" ry="12" fill="#000" opacity="0.45" />

        {/* shoulders and jersey */}
        <path
          d="M42 240 Q44 168 78 150 L122 150 Q156 168 158 240 Z"
          fill={`url(#jersey-${uid})`}
        />
        <path
          d="M42 240 Q44 168 78 150 L86 240 Z"
          fill="#000"
          opacity="0.18"
        />
        <path
          d="M158 240 Q156 168 122 150 L114 240 Z"
          fill="#fff"
          opacity="0.07"
        />
        <path d="M44 240 Q48 180 78 160" stroke={`url(#rim-${uid})`} strokeWidth="3" fill="none" opacity="0.7" />

        {/* collar */}
        <path d="M78 150 Q100 166 122 150 L128 162 Q100 182 72 162 Z" fill={jerseyDark} opacity="0.95" />
        <path d="M78 150 Q100 166 122 150" stroke="#fff" strokeOpacity="0.35" strokeWidth="2" fill="none" />

        {/* neck */}
        <path d="M88 132 L112 132 L116 158 L84 158 Z" fill={`url(#skin-${uid})`} />
        <path d="M88 132 L112 132 L112 142 Q100 150 88 142 Z" fill="#000" opacity="0.16" />

        {/* head */}
        <ellipse cx="100" cy="92" rx="35" ry="42" fill={`url(#skin-${uid})`} />
        <ellipse cx="100" cy="92" rx="35" ry="42" fill="none" stroke={`url(#rim-${uid})`} strokeWidth="2.5" opacity="0.8" />

        {/* ears */}
        <ellipse cx="66" cy="96" rx="7" ry="11" fill={`url(#skin-${uid})`} />
        <ellipse cx="134" cy="96" rx="7" ry="11" fill={`url(#skin-${uid})`} />

        {/* hair */}
        <path
          d="M64 86 Q64 44 100 42 Q138 44 137 88 Q127 66 100 62 Q76 62 64 86 Z"
          fill={`url(#hair-${uid})`}
        />
        <path d="M64 86 Q68 100 72 104 Q66 88 74 74 Z" fill={`url(#hair-${uid})`} />
        <path d="M136 86 Q132 100 128 104 Q134 88 126 74 Z" fill={`url(#hair-${uid})`} />

        {/* features */}
        <g fill="#1a1114" opacity="0.75">
          <ellipse cx="87" cy="94" rx="3.4" ry="2.4" />
          <ellipse cx="113" cy="94" rx="3.4" ry="2.4" />
          <path d="M93 112 Q100 117 107 112" stroke="#1a1114" strokeWidth="2" fill="none" opacity="0.55" />
          <path d="M94 105 Q100 103 106 105" stroke="#1a1114" strokeWidth="1.6" fill="none" opacity="0.35" />
        </g>

        {/* jersey details */}
        <path d="M100 178 L100 240" stroke="#fff" strokeOpacity="0.14" strokeWidth="2" />
        <circle cx="100" cy="198" r="16" fill="rgba(0,0,0,0.28)" stroke="#fff" strokeOpacity="0.22" strokeWidth="2" />
        <text
          x="100"
          y="203"
          textAnchor="middle"
          fill="#fff"
          fillOpacity="0.7"
          fontFamily="Manrope, sans-serif"
          fontSize="11"
          fontWeight="800"
          letterSpacing="0.5"
        >
          {initials(name)}
        </text>
      </svg>
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'radial-gradient(120% 72% at 50% 0%, transparent 42%, rgba(0,0,0,0.52) 100%)',
        }}
      />
    </div>
  );
}
