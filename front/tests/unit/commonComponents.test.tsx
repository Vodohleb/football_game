import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';

import { CurrencyDisplay } from '@/components/ui/CurrencyDisplay';
import { Notification } from '@/components/ui/Notification';
import { RarityBadge } from '@/components/ui/RarityBadge';

describe('shared UI components', () => {
  it('renders formatted currency with a label', () => {
    render(<CurrencyDisplay amount={12500} currency="coins" showLabel />);

    expect(screen.getByText('Монеты')).toBeInTheDocument();
    expect(screen.getByText(/12\s*500/)).toBeInTheDocument();
  });

  it('renders a placeholder for unknown currency', () => {
    render(<CurrencyDisplay amount={null} currency="xp" />);

    expect(screen.getByText('—')).toBeInTheDocument();
  });

  it('renders the canonical rarity label', () => {
    render(<RarityBadge rarity="world_class" />);

    expect(screen.getByText('Epic')).toBeInTheDocument();
  });

  it('renders a notification message', () => {
    render(
      <Notification kind="success" title="Награда получена">
        Начислено 250 монет
      </Notification>,
    );

    expect(screen.getByRole('status')).toBeInTheDocument();
    expect(screen.getByText('Награда получена')).toBeInTheDocument();
    expect(screen.getByText('Начислено 250 монет')).toBeInTheDocument();
  });
});
