/**
 * Inline/SVG colour palette mirroring the CSS tokens in `src/styles/index.css`.
 * Canvas, SVG and inline styles cannot consume CSS variables cheaply, so this
 * module is the single source of truth for those cases (tz_3.0, block 1.2).
 */
export const PALETTE = {
  emerald: '#35e3a0',
  emeraldDeep: '#16b982',
  blue: '#5ba7ff',
  purple: '#b18cff',
  gold: '#ffd166',
  red: '#ff6d79',
  cyan: '#57edcb',
  rose: '#ff8fbb',
} as const;
