export const DEFENDERS = new Set(['LB', 'CB', 'RB', 'LWB', 'RWB']);
export const MIDFIELDERS = new Set(['CDM', 'CM', 'CAM', 'LM', 'RM']);
export const ATTACKERS = new Set(['LW', 'RW', 'ST', 'CF']);

export const GROUP_TOP: Record<string, number> = {
  atk: 12,
  mid: 42,
  def: 70,
  gk: 88,
};

export function positionGroup(position: string): string {
  if (position === 'GK') return 'gk';
  if (DEFENDERS.has(position)) return 'def';
  if (MIDFIELDERS.has(position)) return 'mid';
  if (ATTACKERS.has(position)) return 'atk';
  return 'mid';
}

export interface SlotPoint {
  top: string;
  left: string;
}

export function buildSlotLayout(positions: string[]): SlotPoint[] {
  const counts = new Map<string, number>();
  const seen = new Map<string, number>();
  positions.forEach((position) => {
    const group = positionGroup(position);
    counts.set(group, (counts.get(group) ?? 0) + 1);
  });
  return positions.map((position) => {
    const group = positionGroup(position);
    const total = counts.get(group) ?? 1;
    const index = seen.get(group) ?? 0;
    seen.set(group, index + 1);
    const step = total > 1 ? 70 / (total + 1) : 0;
    const left = total > 1 ? 15 + step * (index + 1) : 50;
    return {
      top: `${GROUP_TOP[group] ?? 50}%`,
      left: `${left}%`,
    };
  });
}

export function chemistryTone(value: number): {
  color: string;
  label: string;
  bar: string;
} {
  if (value >= 75) {
    return {
      color: 'text-accent-primary',
      label: 'Отличная',
      bar: 'from-accent-secondary to-accent-primary',
    };
  }
  if (value >= 50) {
    return {
      color: 'text-gold',
      label: 'Средняя',
      bar: 'from-amber-600 to-gold',
    };
  }
  return {
    color: 'text-red',
    label: 'Низкая',
    bar: 'from-red-700 to-red',
  };
}

export function linkColor(color: 'red' | 'yellow' | 'green'): string {
  if (color === 'green') return '#c8ff3d';
  if (color === 'yellow') return '#ffd166';
  return '#ff6d79';
}

export const MODE_LABELS: Record<string, string> = {
  classic: 'Classic',
  daily: 'Daily',
  challenge: 'Challenge',
  club: 'Club',
  pvp: 'PvP',
};
