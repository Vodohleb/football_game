import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import { CardComparisonPanel } from '@/components/cards/CardComparisonPanel';
import type { Card, CardComparison } from '@/types/api';

function makeCard(overrides: Partial<Card> = {}): Card {
  return {
    id: 'card-a',
    player_id: 'player-a',
    player_name: 'A. Striker',
    player_full_name: 'Arena Striker',
    nationality: 'Brazil',
    position: 'ST',
    club: 'Arena FC',
    league: 'Arena League',
    card_name: 'Arena Striker FC 27',
    rarity: 'world_class',
    overall_rating: 90,
    pace: 90,
    shooting: 90,
    passing: 80,
    dribbling: 85,
    defending: 40,
    physical: 75,
    card_design: 'ea_fc27',
    season: '2026/27',
    is_active: true,
    created_at: '2026-09-25T00:00:00Z',
    card_version: 1,
    ...overrides,
  };
}

const COMPARISON: CardComparison = {
  card_a: makeCard(),
  card_b: makeCard({
    id: 'card-b',
    player_id: 'player-b',
    player_name: 'B. Keeper',
    player_full_name: 'Arena Keeper',
    position: 'GK',
    overall_rating: 85,
  }),
  overall_delta: 5,
  stat_deltas: [
    { stat: 'pace', label: 'PAC', card_a: 90, card_b: 60, delta: 30 },
    { stat: 'shooting', label: 'SHO', card_a: 90, card_b: 30, delta: 60 },
    { stat: 'passing', label: 'PAS', card_a: 80, card_b: 70, delta: 10 },
    { stat: 'dribbling', label: 'DRI', card_a: 85, card_b: 55, delta: 30 },
    { stat: 'defending', label: 'DEF', card_a: 40, card_b: 88, delta: -48 },
    { stat: 'physical', label: 'PHY', card_a: 75, card_b: 80, delta: -5 },
    { stat: 'overall_rating', label: 'OVR', card_a: 90, card_b: 85, delta: 5 },
  ],
};

describe('CardComparisonPanel', () => {
  it('renders both players, OVR delta and every stat row', () => {
    render(<CardComparisonPanel comparison={COMPARISON} />);

    expect(screen.getByText('Arena Striker')).toBeInTheDocument();
    expect(screen.getByText('Arena Keeper')).toBeInTheDocument();
    expect(screen.getByText('+5')).toBeInTheDocument();
    ['PAC', 'SHO', 'PAS', 'DRI', 'DEF', 'PHY', 'OVR'].forEach((label) => {
      expect(screen.getByText(label)).toBeInTheDocument();
    });
  });
});
