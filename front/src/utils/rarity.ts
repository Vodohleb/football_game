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

const SILVER = '#a9b7c6';
const GOLD = PALETTE.gold;
const PURPLE = PALETTE.purple;
const MINT = PALETTE.cyan;
const ROSE = '#ff7aa8';

export const RARITY_STYLES: Record<Rarity, RarityStyle> = {
  common: {
    label: 'Common',
    tier: 'Bronze',
    text: 'text-orange-100',
    border: 'border-orange-300/30',
    gradient: 'from-stone-700 via-stone-900 to-black',
    glow: 'shadow-orange-950/50',
    chip: 'bg-orange-500/15 text-orange-200 border-orange-400/30',
    accent: '#cf9a63',
    accentSoft: 'rgba(207, 154, 99, 0.22)',
    surface:
      'radial-gradient(120% 80% at 18% 0%, rgba(207,154,99,0.34), transparent 58%), linear-gradient(155deg, #3b2a1e 0%, #241a14 42%, #10100f 100%)',
    edge: 'rgba(207, 154, 99, 0.35)',
    pattern: 'diagonal',
  },
  rare: {
    label: 'Rare',
    tier: 'Silver',
    text: 'text-slate-100',
    border: 'border-slate-300/30',
    gradient: 'from-slate-600 via-slate-900 to-black',
    glow: 'shadow-slate-900/60',
    chip: 'bg-slate-400/15 text-slate-100 border-slate-300/30',
    accent: SILVER,
    accentSoft: 'rgba(169, 183, 198, 0.22)',
    surface:
      'radial-gradient(120% 80% at 20% 0%, rgba(190,205,220,0.3), transparent 56%), linear-gradient(155deg, #33404e 0%, #1a232e 46%, #0a0f15 100%)',
    edge: 'rgba(190, 205, 220, 0.32)',
    pattern: 'grid',
  },
  special: {
    label: 'Special',
    tier: 'Elite',
    text: 'text-violet-100',
    border: 'border-violet-300/40',
    gradient: 'from-violet-600 via-purple-950 to-black',
    glow: 'shadow-violet-950/60',
    chip: 'bg-violet-500/15 text-violet-200 border-violet-300/30',
    accent: PURPLE,
    accentSoft: 'rgba(166, 122, 245, 0.24)',
    surface:
      'radial-gradient(110% 80% at 50% -6%, rgba(166,122,245,0.42), transparent 58%), linear-gradient(155deg, #2c1b52 0%, #1a1130 46%, #090813 100%)',
    edge: 'rgba(166, 122, 245, 0.42)',
    pattern: 'rays',
  },
  world_class: {
    label: 'World Class',
    tier: 'Gold',
    text: 'text-amber-100',
    border: 'border-amber-300/50',
    gradient: 'from-amber-500 via-yellow-800 to-stone-950',
    glow: 'shadow-amber-950/60',
    chip: 'bg-amber-500/15 text-amber-200 border-amber-300/35',
    accent: GOLD,
    accentSoft: 'rgba(242, 199, 106, 0.26)',
    surface:
      'radial-gradient(110% 80% at 50% -8%, rgba(255,224,152,0.46), transparent 56%), linear-gradient(155deg, #5a4218 0%, #30240f 46%, #131007 100%)',
    edge: 'rgba(242, 199, 106, 0.5)',
    pattern: 'rays',
  },
  icon: {
    label: 'Icon',
    tier: 'Icon',
    text: 'text-emerald-50',
    border: 'border-emerald-300/45',
    gradient: 'from-emerald-500 via-teal-900 to-black',
    glow: 'shadow-emerald-950/60',
    chip: 'bg-emerald-500/15 text-emerald-100 border-emerald-300/35',
    accent: MINT,
    accentSoft: 'rgba(91, 227, 192, 0.24)',
    surface:
      'radial-gradient(110% 80% at 20% -6%, rgba(91,227,192,0.4), transparent 56%), linear-gradient(155deg, #123c31 0%, #0c231e 46%, #050d0b 100%)',
    edge: 'rgba(91, 227, 192, 0.42)',
    pattern: 'hex',
  },
  legend: {
    label: 'Legend',
    tier: 'Legendary',
    text: 'text-rose-50',
    border: 'border-rose-300/45',
    gradient: 'from-rose-500 via-fuchsia-950 to-black',
    glow: 'shadow-rose-950/60',
    chip: 'bg-rose-500/15 text-rose-100 border-rose-300/35',
    accent: ROSE,
    accentSoft: 'rgba(255, 122, 168, 0.24)',
    surface:
      'radial-gradient(115% 85% at 50% -10%, rgba(255,122,168,0.4), transparent 56%), linear-gradient(155deg, #43142b 0%, #240d21 46%, #0b0712 100%)',
    edge: 'rgba(255, 122, 168, 0.42)',
    pattern: 'cosmic',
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
