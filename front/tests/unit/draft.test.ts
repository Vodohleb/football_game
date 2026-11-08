import { describe, expect, it } from 'vitest';

import {
  buildSlotLayout,
  chemistryTone,
  linkColor,
  positionGroup,
} from '@/utils/draft';

describe('draft helpers', () => {
  it('places every formation slot on the pitch', () => {
    const positions = [
      'GK',
      'LWB',
      'CB',
      'CB',
      'CB',
      'RWB',
      'CM',
      'CM',
      'CM',
      'ST',
      'ST',
    ];
    const layout = buildSlotLayout(positions);

    expect(layout).toHaveLength(11);
    expect(layout[0]).toEqual({ top: '88%', left: '50%' });
    expect(layout[5].left).not.toBe(layout[4].left);
  });

  it('groups positions into lines', () => {
    expect(positionGroup('GK')).toBe('gk');
    expect(positionGroup('CB')).toBe('def');
    expect(positionGroup('CM')).toBe('mid');
    expect(positionGroup('ST')).toBe('atk');
  });

  it('maps chemistry to tone and link colours', () => {
    expect(chemistryTone(90).label).toBe('Отличная');
    expect(chemistryTone(55).label).toBe('Средняя');
    expect(chemistryTone(10).label).toBe('Низкая');
    expect(linkColor('green')).toBe('#c8ff3d');
    expect(linkColor('yellow')).toBe('#ffd166');
    expect(linkColor('red')).toBe('#ff6d79');
  });
});
