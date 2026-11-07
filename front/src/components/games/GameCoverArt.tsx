import type { CSSProperties, ReactNode } from 'react';

import { GAME_META } from '@/constants/games';
import { cn } from '@/utils/cn';

/**
 * Interactive foreground vignettes for the six game covers.
 *
 * The static SVG backdrop supplies the stadium / board / room environment.
 * These layers add a near-field focal composition on top of it so every mode
 * has its own silhouette, depth and hover choreography without duplicating the
 * artwork. All motion is tied to real UI state only (hover / reduced motion).
 */

function parallax(depth: number): CSSProperties {
  return {
    translate: `calc(var(--cover-px, 0) * ${depth}px) calc(var(--cover-py, 0) * ${depth * 0.72}px)`,
  };
}

type CardTone = 'gold' | 'emerald' | 'blue' | 'cyan' | 'dark';

const CARD_TONES: Record<
  CardTone,
  { shell: string; surface: string; edge: string; ink: string; glow: string }
> = {
  gold: {
    shell: 'border-[#f2c76a]/80',
    surface:
      'linear-gradient(155deg, #fff4d2 0%, #f2c76a 38%, #b47c1d 78%, #6d470c 100%)',
    edge: 'rgba(255,246,214,0.9)',
    ink: 'rgba(62,39,2,0.78)',
    glow: '0 18px 45px -18px rgba(242,199,106,0.9)',
  },
  emerald: {
    shell: 'border-[#48d597]/55',
    surface:
      'linear-gradient(155deg, #6df0b9 0%, #2fa378 38%, #13563f 78%, #061d15 100%)',
    edge: 'rgba(155,255,214,0.8)',
    ink: 'rgba(3,32,23,0.8)',
    glow: '0 18px 40px -22px rgba(72,213,151,0.8)',
  },
  blue: {
    shell: 'border-[#4d9eff]/55',
    surface:
      'linear-gradient(155deg, #bcdcff 0%, #4d9eff 38%, #1d4f92 78%, #071b33 100%)',
    edge: 'rgba(188,220,255,0.85)',
    ink: 'rgba(5,20,40,0.82)',
    glow: '0 18px 40px -22px rgba(77,158,255,0.85)',
  },
  cyan: {
    shell: 'border-[#5be3c0]/55',
    surface:
      'linear-gradient(155deg, #d9fff5 0%, #5be3c0 34%, #1c8c74 72%, #06231c 100%)',
    edge: 'rgba(217,255,245,0.8)',
    ink: 'rgba(3,30,24,0.8)',
    glow: '0 18px 40px -22px rgba(91,227,192,0.8)',
  },
  dark: {
    shell: 'border-white/20',
    surface:
      'linear-gradient(155deg, #34485e 0%, #1a2735 42%, #0b121b 100%)',
    edge: 'rgba(255,255,255,0.35)',
    ink: 'rgba(255,255,255,0.66)',
    glow: '0 16px 34px -22px rgba(0,0,0,0.9)',
  },
};

function CoverCard({
  tone = 'gold',
  rating,
  position = 'ST',
  className,
  style,
  revealed = false,
  label,
}: {
  tone?: CardTone;
  rating: string;
  position?: string;
  className?: string;
  style?: CSSProperties;
  revealed?: boolean;
  label?: string;
}) {
  const theme = CARD_TONES[tone];
  return (
    <div
      className={cn(
        'relative flex aspect-[5/7] flex-col overflow-hidden rounded-[9%/7%] border-2 shadow-2xl',
        theme.shell,
        className,
      )}
      style={{ background: theme.surface, boxShadow: theme.glow, ...style }}
    >
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            'linear-gradient(160deg, rgba(255,255,255,0.42) 0%, transparent 38%, transparent 72%, rgba(0,0,0,0.38) 100%)',
        }}
      />
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          backgroundImage: `repeating-linear-gradient(112deg, ${theme.edge} 0 1px, transparent 1px 9px)`,
        }}
      />
      <div className="relative flex items-start justify-between px-[8%] pt-[6%]">
        <span
          className="font-score text-[2.9cqw] font-extrabold leading-none"
          style={{ color: theme.ink }}
        >
          {rating}
        </span>
        <span
          className="rounded-[3px] border px-[6%] py-[2%] font-bold uppercase tracking-wider text-[1.7cqw]"
          style={{ color: theme.ink, borderColor: theme.ink }}
        >
          {position}
        </span>
      </div>
      <div className="relative mt-[4%] flex flex-1 items-end justify-center">
        {revealed ? (
          <span
            className="absolute inset-x-[10%] bottom-0 top-[6%] rounded-full"
            style={{
              background: `radial-gradient(60% 55% at 50% 34%, rgba(255,255,255,0.5), transparent 70%), ${theme.edge}`,
              opacity: 0.28,
            }}
          />
        ) : null}
        <svg viewBox="0 0 100 100" className="relative h-[74%] w-[74%]">
          <circle cx="50" cy="35" r="21" fill={theme.ink} opacity="0.9" />
          <path
            d="M18 100 Q20 58 50 54 Q80 58 82 100 Z"
            fill={theme.ink}
            opacity="0.9"
          />
        </svg>
      </div>
      <div className="relative px-[8%] pb-[8%]">
        <div
          className="h-[1px] w-full"
          style={{ background: theme.ink, opacity: 0.35 }}
        />
        <div
          className="mt-[6%] h-[5%] w-[62%] rounded-full"
          style={{ background: theme.ink, opacity: 0.42 }}
        />
        <div
          className="mt-[4%] h-[4%] w-[44%] rounded-full"
          style={{ background: theme.ink, opacity: 0.28 }}
        />
      </div>
      {label ? (
        <span
          className="absolute left-[8%] top-[28%] rounded-full border px-[7%] py-[2%] text-[1.6cqw] font-bold uppercase tracking-[0.18em]"
          style={{ borderColor: theme.edge, color: theme.ink }}
        >
          {label}
        </span>
      ) : null}
    </div>
  );
}

function Sparkles({ color, className }: { color: string; className?: string }) {
  const points = [
    { left: '12%', top: '18%', size: 2 },
    { left: '34%', top: '8%', size: 1.4 },
    { left: '58%', top: '26%', size: 2.2 },
    { left: '82%', top: '12%', size: 1.6 },
    { left: '70%', top: '62%', size: 1.4 },
    { left: '22%', top: '70%', size: 1.8 },
    { left: '88%', top: '46%', size: 2 },
  ];
  return (
    <div className={cn('pointer-events-none absolute inset-0', className)}>
      {points.map((point, index) => (
        <span
          key={index}
          className="cover-spark absolute rounded-full"
          style={{
            left: point.left,
            top: point.top,
            width: `${point.size}cqw`,
            height: `${point.size}cqw`,
            background: color,
            animationDelay: `${index * 0.45}s`,
          }}
        />
      ))}
    </div>
  );
}

function StadiumBeams({ color }: { color: string }) {
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden">
      <div
        className="absolute -top-[10%] left-[58%] h-[120%] w-[26%] -rotate-12 opacity-25 blur-2xl"
        style={{
          background: `linear-gradient(180deg, ${color}55, transparent 78%)`,
        }}
      />
      <div
        className="absolute -top-[16%] left-[78%] h-[110%] w-[20%] rotate-12 opacity-20 blur-2xl"
        style={{
          background: `linear-gradient(180deg, #ffffff45, transparent 74%)`,
        }}
      />
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Individual mode scenes                                              */
/* ------------------------------------------------------------------ */

function DraftScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="pointer-events-none absolute right-[8%] top-[16%] h-[52%] w-[34%] rounded-full blur-3xl transition-opacity duration-500 group-hover/cover:opacity-90"
        style={{
          background: `radial-gradient(circle, ${accent}66 0%, transparent 70%)`,
          opacity: 0.55,
        }}
      />
      <div className="absolute inset-0" style={parallax(4)}>
        <div
          className="absolute right-[34%] top-[7%] rounded-full border border-white/20 bg-black/35 px-[1.2%] py-[0.5%] text-center text-[1.6cqw] font-bold uppercase tracking-[0.18em] text-white/70 backdrop-blur transition-all duration-500 group-hover/cover:-translate-y-1 group-hover/cover:border-white/40 group-hover/cover:text-white"
        >
          Pick
        </div>
        <div className="cover-fan absolute right-[30%] top-[22%] h-[46%] -rotate-[20deg] opacity-90 transition-all duration-700 group-hover/cover:-translate-x-[8%] group-hover/cover:-rotate-[26deg]">
          <CoverCard tone="emerald" rating="88" position="CM" className="h-full" />
        </div>
        <div className="cover-fan absolute right-[13%] top-[21%] h-[45%] rotate-[17deg] opacity-90 transition-all duration-700 group-hover/cover:translate-x-[8%] group-hover/cover:rotate-[24deg]">
          <CoverCard tone="dark" rating="86" position="CB" className="h-full" />
        </div>
        <div className="absolute right-[20%] top-[16%] h-[56%] -rotate-[4deg] transition-transform duration-700 group-hover/cover:-translate-y-[3%] group-hover/cover:scale-[1.04]">
          <CoverCard
            tone="gold"
            rating="94"
            position="ST"
            className="h-full"
            revealed
            label="Rare"
          />
          <span
            className="pointer-events-none absolute -inset-[10%] -z-10 rounded-[18%] blur-xl"
            style={{ background: `${accent}55` }}
          />
        </div>
      </div>
      <Sparkles color={accent} className="opacity-60" />
    </>
  );
}

function GuessScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="cover-reticle absolute right-[16%] top-[14%] h-[44%] w-[44%] rounded-full border border-dashed border-white/25 transition-transform duration-[1400ms] group-hover/cover:rotate-45 group-hover/cover:border-white/45"
        style={{ ...parallax(6) }}
      >
        <span className="absolute inset-[18%] rounded-full border border-[#8fc4ff]/30" />
        <span className="absolute left-1/2 top-0 h-3 w-px -translate-x-1/2 bg-[#8fc4ff]/60" />
        <span className="absolute left-1/2 bottom-0 h-3 w-px -translate-x-1/2 bg-[#8fc4ff]/60" />
        <span className="absolute left-0 top-1/2 h-px w-3 -translate-y-1/2 bg-[#8fc4ff]/60" />
        <span className="absolute right-0 top-1/2 h-px w-3 -translate-y-1/2 bg-[#8fc4ff]/60" />
      </div>
      <span
        className="pointer-events-none absolute right-[30%] top-[14%] select-none font-display text-[9cqw] font-extrabold leading-none text-white/15 transition-all duration-700 group-hover/cover:scale-110 group-hover/cover:text-white/25"
        style={parallax(8)}
      >
        ?
      </span>
      <span className="pointer-events-none absolute right-[10%] top-[52%] select-none font-display text-[5cqw] font-extrabold leading-none text-white/10">
        ?
      </span>
      <div className="absolute inset-0" style={parallax(3)}>
        <div className="cover-hint absolute right-[4%] top-[20%] w-[22%] rounded-full border border-white/15 bg-black/40 px-[3%] py-[1.4%] backdrop-blur transition-all duration-500 group-hover/cover:-translate-y-1 group-hover/cover:border-[#8fc4ff]/50">
          <span className="block h-[2px] w-[62%] rounded-full bg-[#8fc4ff]/70" />
          <span className="mt-[4px] block h-[2px] w-[42%] rounded-full bg-white/25" />
        </div>
      </div>
      <div
        className="cover-scanline pointer-events-none absolute inset-x-0 h-px"
        style={{
          background:
            'linear-gradient(90deg, transparent, rgba(143,196,255,0.9), transparent)',
        }}
      />
      <Sparkles color={accent} className="opacity-40" />
    </>
  );
}

function PenaltyScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="pointer-events-none absolute right-[24%] top-[16%] h-[34%] w-[34%]"
        style={parallax(5)}
      >
        <div className="absolute left-0 top-0 h-4 w-4 border-l-2 border-t-2 border-[#ffb3b3]/80" />
        <div className="absolute right-0 top-0 h-4 w-4 border-r-2 border-t-2 border-[#ffb3b3]/80" />
        <div className="absolute bottom-0 left-0 h-4 w-4 border-b-2 border-l-2 border-[#ffb3b3]/80" />
        <div className="absolute bottom-0 right-0 h-4 w-4 border-b-2 border-r-2 border-[#ffb3b3]/80" />
        <div className="absolute inset-0 rounded-full bg-[#ef626b]/10 blur-md" />
        <span className="absolute left-1/2 top-1/2 h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-[#ffd6d6] shadow-[0_0_16px_rgba(255,214,214,0.9)]" />
      </div>
      <div className="absolute inset-0" style={parallax(7)}>
        <div className="group/ball absolute right-[38%] bottom-[22%] h-[15%] w-[15%] transition-transform duration-700 group-hover/cover:bottom-[27%] group-hover/cover:scale-110">
          <svg viewBox="0 0 100 100" className="h-full w-full drop-shadow-[0_12px_18px_rgba(0,0,0,0.7)]">
            <defs>
              <radialGradient id="cover-ball" cx="0.34" cy="0.28" r="0.85">
                <stop offset="0" stopColor="#ffffff" />
                <stop offset="0.6" stopColor="#e7ecf1" />
                <stop offset="1" stopColor="#8b98a6" />
              </radialGradient>
            </defs>
            <circle cx="50" cy="50" r="46" fill="url(#cover-ball)" />
            <polygon points="50,26 66,38 60,58 40,58 34,38" fill="#1a1116" />
            <polygon points="50,4 62,12 56,24 44,24 38,12" fill="#1a1116" opacity="0.7" />
            <polygon points="88,42 84,58 72,54 72,40 80,34" fill="#1a1116" opacity="0.6" />
            <polygon points="12,42 16,58 28,54 28,40 20,34" fill="#1a1116" opacity="0.6" />
            <polygon points="50,96 38,88 44,76 56,76 62,88" fill="#1a1116" opacity="0.6" />
            <circle cx="36" cy="30" r="9" fill="#ffffff" opacity="0.5" />
          </svg>
          <span
            className="pointer-events-none absolute -bottom-[24%] left-1/2 h-[14%] w-[78%] -translate-x-1/2 rounded-full blur-md"
            style={{ background: 'rgba(0,0,0,0.6)' }}
          />
        </div>
      </div>
      <div
        className="cover-flash pointer-events-none absolute inset-0 opacity-0"
        style={{ background: `radial-gradient(circle at 67% 46%, ${accent}55, transparent 55%)` }}
      />
      <Sparkles color="#ffd6d6" className="opacity-30" />
    </>
  );
}

function TikiScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="absolute right-[12%] top-[12%] h-[58%] w-[58%] transition-transform duration-700 group-hover/cover:-rotate-1 group-hover/cover:scale-[1.03]"
        style={{ ...parallax(5), transform: 'rotate(-7deg) skewX(-5deg)' }}
      >
        <div className="relative h-full w-full rounded-[8%/8%] border border-[#c4a6ff]/40 bg-[#062019]/85 p-[6%] shadow-[0_24px_50px_-20px_rgba(0,0,0,0.95)] backdrop-blur-[3px]">
          <div className="absolute inset-[6%] rounded-[4%] border border-white/15" />
          <div className="absolute inset-y-[6%] left-1/2 w-px bg-white/15" />
          <div className="absolute left-1/2 top-1/2 aspect-square w-[26%] -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/15" />
          <div className="grid h-full w-full grid-cols-3 grid-rows-3">
            {Array.from({ length: 9 }).map((_, index) => {
              const isX = [0, 4, 8].includes(index);
              const isO = [1, 5, 6].includes(index);
              return (
                <div
                  key={index}
                  className={cn(
                    'cover-cell relative flex items-center justify-center border-white/15',
                    index % 3 !== 2 && 'border-r',
                    index < 6 && 'border-b',
                    isX && 'text-[#7dffc8]',
                    isO && 'text-[#c4a6ff]',
                  )}
                >
                  {isX && (
                    <svg viewBox="0 0 24 24" className="h-[46%] w-[46%] opacity-80">
                      <path d="M5 5 L19 19 M19 5 L5 19" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />
                    </svg>
                  )}
                  {isO && (
                    <svg viewBox="0 0 24 24" className="h-[44%] w-[44%] opacity-80">
                      <circle cx="12" cy="12" r="7" fill="none" stroke="currentColor" strokeWidth="2.4" />
                    </svg>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
      <div className="absolute inset-0" style={parallax(3)}>
        <span className="absolute right-[6%] top-[18%] h-[8%] w-[8%] rounded-full border border-[#7dffc8]/60 bg-[#7dffc8]/20" />
        <span className="absolute right-[4%] top-[70%] h-[6%] w-[6%] rounded-full border border-[#c4a6ff]/60 bg-[#c4a6ff]/20" />
        <svg
          viewBox="0 0 200 100"
          className="absolute right-[2%] top-[32%] h-[34%] w-[26%] opacity-50"
        >
          <path
            d="M8 82 Q70 6 190 30"
            fill="none"
            stroke="#7dffc8"
            strokeWidth="2"
            strokeDasharray="6 6"
            strokeLinecap="round"
          />
          <circle cx="8" cy="82" r="4" fill="#7dffc8" />
          <circle cx="190" cy="30" r="4" fill="#7dffc8" />
        </svg>
      </div>
      <Sparkles color={accent} className="opacity-40" />
    </>
  );
}

function HigherLowerScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="pointer-events-none absolute left-1/2 top-0 h-full w-px -translate-x-1/2 bg-gradient-to-b from-transparent via-white/10 to-transparent"
      />
      <div className="absolute inset-0" style={parallax(5)}>
        <div className="cover-arrow-up absolute right-[58%] top-[14%] text-[#7dffc8]">
          <svg viewBox="0 0 24 24" className="h-[4.2cqw] w-[4.2cqw]" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round">
            <path d="M12 19V5M6 11l6-6 6 6" />
          </svg>
        </div>
        <div className="cover-arrow-down absolute right-[8%] top-[44%] text-[#ef626b]">
          <svg viewBox="0 0 24 24" className="h-[4.2cqw] w-[4.2cqw]" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round">
            <path d="M12 5v14M6 13l6 6 6-6" />
          </svg>
        </div>
        <div className="cover-reveal absolute right-[42%] top-[22%] rounded-full border border-[#7dffc8]/40 bg-black/45 px-[1.3%] py-[0.5%] text-[1.5cqw] font-bold uppercase tracking-[0.16em] text-[#7dffc8]/90 backdrop-blur">
          Higher
        </div>
        <div className="cover-reveal absolute right-[5%] top-[46%] rounded-full border border-[#ef626b]/40 bg-black/45 px-[1.3%] py-[0.5%] text-[1.5cqw] font-bold uppercase tracking-[0.16em] text-[#ef626b]/90 backdrop-blur">
          Lower
        </div>
      </div>
      <Sparkles color={accent} className="opacity-35" />
    </>
  );
}

function MysteryScene({ accent }: { accent: string }) {
  return (
    <>
      <StadiumBeams color={accent} />
      <div
        className="pointer-events-none absolute right-[12%] top-[10%] h-[64%] w-[36%] rounded-full blur-3xl"
        style={{ background: `${accent}40` }}
      />
      <div className="absolute inset-0" style={parallax(5)}>
        <div className="cover-mystery-card absolute right-[18%] top-[12%] h-[62%] rotate-[3deg]">
          <div className="relative h-full">
            <CoverCard
              tone="cyan"
              rating="??"
              position="?"
              className="h-full"
            />
            <div className="pointer-events-none absolute inset-0 overflow-hidden rounded-[9%/7%]">
              <div className="cover-pixels absolute inset-0 opacity-70" />
              <div className="absolute inset-0 bg-[#03171a]/60" />
              <span
                className="absolute inset-x-0 h-px bg-[#5be3c0]/80 shadow-[0_0_18px_rgba(91,227,192,0.9)]"
                style={{ top: '44%' }}
              />
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="select-none font-display text-[9cqw] font-extrabold leading-none text-[#5be3c0]/50">
                  ?
                </span>
              </div>
              <div className="absolute inset-0 flex items-center justify-center">
                <svg viewBox="0 0 100 100" className="h-[62%] w-[62%] opacity-25 transition-opacity duration-700 group-hover/cover:opacity-45">
                  <circle cx="50" cy="36" r="20" fill="#d9fff5" />
                  <path d="M20 100 Q22 60 50 56 Q78 60 80 100 Z" fill="#d9fff5" />
                </svg>
              </div>
            </div>
            <span className="absolute -left-[7%] -top-[3%] h-4 w-4 border-l-2 border-t-2 border-[#5be3c0]/70" />
            <span className="absolute -right-[4%] -top-[3%] h-4 w-4 border-r-2 border-t-2 border-[#5be3c0]/70" />
            <span className="absolute -bottom-[3%] -left-[7%] h-4 w-4 border-b-2 border-l-2 border-[#5be3c0]/70" />
            <span className="absolute -bottom-[3%] -right-[4%] h-4 w-4 border-b-2 border-r-2 border-[#5be3c0]/70" />
          </div>
        </div>
      </div>
      <div
        className="cover-scanline pointer-events-none absolute inset-x-0 h-px"
        style={{
          background:
            'linear-gradient(90deg, transparent, rgba(91,227,192,0.9), transparent)',
        }}
      />
      <Sparkles color={accent} className="opacity-50" />
    </>
  );
}

const SCENES: Record<string, (props: { accent: string }) => ReactNode> = {
  draft: DraftScene,
  guess_player: GuessScene,
  penalty: PenaltyScene,
  tiki_taka_toe: TikiScene,
  higher_lower: HigherLowerScene,
  mystery_player: MysteryScene,
};

export function GameCoverArt({ code }: { code: string }) {
  const meta = GAME_META[code];
  if (!meta) {
    return null;
  }
  const Scene = SCENES[code];
  if (!Scene) {
    return null;
  }
  return (
    <div className="cover-scene pointer-events-none absolute inset-0 overflow-hidden">
      <Scene accent={meta.accentColor} />
    </div>
  );
}
