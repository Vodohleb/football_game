import { PALETTE } from '@/constants/palette';
import type { Rarity } from '@/types/api';

export interface RarityStyle {
  label: string;
  tier: string;
  text: string;
  border: string;
  gradient: string;
  glow: string;
  chip: string;
  accent: string;
  accentSoft: string;
  surface: string;
  edge: string;
  pattern: 'diagonal' | 'grid' | 'rays' | 'hex' | 'cosmic' | 'none';
}

const SILVER = '#c7d2de';
const BLUE = '#4f8dff';
const GOLD = PALETTE.gold;
const PURPLE = PALETTE.purple;
const SPECIAL = '#c084fc';
const ICON_LIGHT = '#ffe6a3';

/**
 * Canonical Football Arena 2.0 rarity templates.
 *
 * Backend rarity codes stay stable (`world_class`, `legend`), the UI maps them
 * to the player-facing Epic/Legendary names. Adding a new template only means
 * appending an entry here — PlayerCard and every list render from this record.
 */
export const RARITY_STYLES: Record<Rarity, RarityStyle> = {
  common: {
    label: 'Common',
    tier: 'Common',
    text: 'text-slate-100',
    border: 'border-slate-300/35',
    gradient: 'from-slate-500 via-slate-800 to-slate-950',
    glow: 'shadow-slate-900/50',
    chip: 'bg-slate-300/15 text-slate-100 border-slate-200/30',
    accent: SILVER,
    accentSoft: 'rgba(199, 210, 222, 0.24)',
    surface:
      'radial-gradient(120% 80% at 18% 0%, rgba(220,229,238,0.36), transparent 58%), linear-gradient(155deg, #5a6978 0%, #2c3743 42%, #10161d 100%)',
    edge: 'rgba(220, 229, 238, 0.4)',
    pattern: 'grid',
  },
  rare: {
    label: 'Rare',
    tier: 'Rare',
    text: 'text-sky-100',
    border: 'border-blue-400/45',
    gradient: 'from-blue-500 via-blue-950 to-black',
    glow: 'shadow-blue-950/60',
    chip: 'bg-blue-500/15 text-blue-100 border-blue-300/35',
    accent: BLUE,
    accentSoft: 'rgba(79, 141, 255, 0.24)',
    surface:
      'radial-gradient(115% 82% at 20% 0%, rgba(79,141,255,0.42), transparent 58%), linear-gradient(155deg, #173a78 0%, #0e2249 46%, #06101f 100%)',
    edge: 'rgba(79, 141, 255, 0.46)',
    pattern: 'diagonal',
  },
  special: {
    label: 'Special',
    tier: 'Special',
    text: 'text-fuchsia-100',
    border: 'border-fuchsia-300/45',
    gradient: 'from-fuchsia-500 via-violet-950 to-black',
    glow: 'shadow-fuchsia-950/60',
    chip: 'bg-fuchsia-500/15 text-fuchsia-100 border-fuchsia-300/35',
    accent: SPECIAL,
    accentSoft: 'rgba(192, 132, 252, 0.24)',
    surface:
      'radial-gradient(110% 80% at 50% -6%, rgba(192,132,252,0.44), transparent 58%), linear-gradient(155deg, #3b1d5c 0%, #1e1238 46%, #0a0614 100%)',
    edge: 'rgba(192, 132, 252, 0.46)',
    pattern: 'hex',
  },
  world_class: {
    label: 'Epic',
    tier: 'Epic',
    text: 'text-violet-100',
    border: 'border-violet-300/50',
    gradient: 'from-violet-500 via-purple-950 to-black',
    glow: 'shadow-violet-950/60',
    chip: 'bg-violet-500/15 text-violet-100 border-violet-300/35',
    accent: PURPLE,
    accentSoft: 'rgba(177, 140, 255, 0.26)',
    surface:
      'radial-gradient(110% 80% at 50% -8%, rgba(177,140,255,0.48), transparent 56%), linear-gradient(155deg, #3a2168 0%, #241345 46%, #0b0718 100%)',
    edge: 'rgba(177, 140, 255, 0.5)',
    pattern: 'rays',
  },
  icon: {
    label: 'Icon',
    tier: 'Icon',
    text: 'text-amber-50',
    border: 'border-amber-200/60',
    gradient: 'from-amber-200 via-amber-700 to-black',
    glow: 'shadow-amber-500/30',
    chip: 'bg-amber-200/20 text-amber-50 border-amber-200/45',
    accent: ICON_LIGHT,
    accentSoft: 'rgba(255, 230, 163, 0.3)',
    surface:
      'radial-gradient(105% 78% at 24% 0%, rgba(255,247,214,0.72), transparent 55%), radial-gradient(90% 70% at 82% 10%, rgba(79,141,255,0.24), transparent 60%), linear-gradient(155deg, #6a5726 0%, #302713 46%, #100d07 100%)',
    edge: 'rgba(255, 230, 163, 0.6)',
    pattern: 'cosmic',
  },
  legend: {
    label: 'Legendary',
    tier: 'Legendary',
    text: 'text-amber-50',
    border: 'border-amber-300/55',
    gradient: 'from-amber-400 via-yellow-800 to-stone-950',
    glow: 'shadow-amber-950/60',
    chip: 'bg-amber-400/20 text-amber-50 border-amber-300/45',
    accent: GOLD,
    accentSoft: 'rgba(255, 209, 102, 0.28)',
    surface:
      'radial-gradient(110% 80% at 50% -8%, rgba(255,224,152,0.52), transparent 56%), linear-gradient(155deg, #6b4b12 0%, #38270d 46%, #140f06 100%)',
    edge: 'rgba(255, 209, 102, 0.55)',
    pattern: 'rays',
  },
};

export const RARITY_ORDER: Rarity[] = [
  'common',
  'rare',
  'special',
  'world_class',
  'icon',
  'legend',
];

export function rarityStyle(rarity: string): RarityStyle {
  return RARITY_STYLES[(rarity as Rarity) ?? 'common'] ?? RARITY_STYLES.common;
}
