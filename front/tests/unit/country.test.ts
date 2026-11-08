import { describe, expect, it } from 'vitest';

import { flagEmoji, nationalityToCode } from '@/utils/country';

describe('country flags', () => {
  it('maps known nationalities to ISO codes', () => {
    expect(nationalityToCode('France')).toBe('FR');
    expect(nationalityToCode('England')).toBe('GB-ENG');
    expect(nationalityToCode('Holland')).toBe('NL');
  });

  it('returns a regional-indicator flag for two-letter codes', () => {
    const flag = flagEmoji('FR');
    expect(flag).toBeTruthy();
    expect(flag?.length).toBeGreaterThan(0);
  });

  it('falls back to null for unknown values', () => {
    expect(nationalityToCode('Atlantis')).toBeNull();
    expect(flagEmoji(null)).toBeNull();
    expect(flagEmoji('X')).toBeNull();
  });
});
