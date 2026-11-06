import { describe, expect, it } from 'vitest';

import {
  formatNumber,
  formatPercent,
  formatSeconds,
  gamesLabel,
  matchesLabel,
  seasonName,
  titleCase,
} from '@/utils/format';

describe('format utils', () => {
  it('formats numbers for the ru locale', () => {
    expect(formatNumber(12500)).toMatch(/12\s?500/);
    expect(formatNumber(null)).toBe('0');
  });

  it('formats seconds as mm:ss', () => {
    expect(formatSeconds(65)).toBe('01:05');
    expect(formatSeconds(-5)).toBe('00:00');
    expect(formatSeconds(0)).toBe('00:00');
  });

  it('formats percentages', () => {
    expect(formatPercent(34.56)).toBe('34.56%');
    expect(formatPercent(undefined)).toBe('0%');
  });

  it('turns snake_case into title case', () => {
    expect(titleCase('game_reward')).toBe('Game Reward');
  });

  it('pluralizes matches and games for ru locale', () => {
    expect(matchesLabel(1)).toBe('1 матч');
    expect(matchesLabel(2)).toBe('2 матча');
    expect(matchesLabel(5)).toBe('5 матчей');
    expect(matchesLabel(11)).toBe('11 матчей');
    expect(matchesLabel(21)).toBe('21 матч');
    expect(gamesLabel(1)).toBe('1 игра');
    expect(gamesLabel(3)).toBe('3 игры');
    expect(gamesLabel(12)).toBe('12 игр');
  });

  it('localizes season names', () => {
    expect(seasonName('Season 2026')).toBe('Сезон 2026');
    expect(seasonName('Season 2026').startsWith('Сезон')).toBe(true);
    expect(seasonName(null)).toBe('—');
  });
});
