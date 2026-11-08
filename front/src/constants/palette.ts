/**
 * Inline/SVG colour palette mirroring the CSS tokens in `src/styles/index.css`.
 * Canvas, SVG and inline styles cannot consume CSS variables cheaply, so this
 * module is the single source of truth for those cases (tz.md 2.0, block 1.2).
 */
export const PALETTE = {
  lime: '#c8ff3d',
  limeDeep: '#9be000',
  emerald: '#c8ff3d',
  emeraldDeep: '#9be000',
  blue: '#38d6ff',
  electricBlue: '#38d6ff',
  purple: '#b18cff',
  gold: '#ffd166',
  red: '#ff6d79',
  cyan: '#57edcb',
  rose: '#ff8fbb',
} as const;
