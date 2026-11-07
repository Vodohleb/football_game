import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import { PenaltySetup } from '@/components/games/penalty/PenaltySetup';
import {
  readStoredPenaltyDifficulty,
  storePenaltyDifficulty,
} from '@/constants/penaltyDifficulty';

describe('PenaltySetup', () => {
  beforeEach(() => {
    window.localStorage.clear();
  });

  it('defaults the stored difficulty to medium', () => {
    expect(readStoredPenaltyDifficulty()).toBe('medium');
  });

  it('restores a stored difficulty and ignores unknown values', () => {
    storePenaltyDifficulty('expert');
    expect(readStoredPenaltyDifficulty()).toBe('expert');
    window.localStorage.setItem(
      'football-arena-penalty-difficulty',
      'impossible',
    );
    expect(readStoredPenaltyDifficulty()).toBe('medium');
  });

  it('marks the selected radio, changes it and starts the match', async () => {
    const user = userEvent.setup();
    const onDifficultyChange = vi.fn();
    const onStart = vi.fn();

    render(
      <MemoryRouter>
        <PenaltySetup
          difficulty="medium"
          onDifficultyChange={onDifficultyChange}
          onStart={onStart}
        />
      </MemoryRouter>,
    );

    expect(
      screen.getByRole('radio', { name: /Средняя/ }),
    ).toHaveAttribute('aria-checked', 'true');
    expect(
      screen.getByRole('radio', { name: /Эксперт/ }),
    ).toHaveAttribute('aria-checked', 'false');

    await user.click(screen.getByRole('radio', { name: /Эксперт/ }));
    expect(onDifficultyChange).toHaveBeenCalledWith('expert');

    await user.click(screen.getByRole('button', { name: 'Начать матч' }));
    expect(onStart).toHaveBeenCalledTimes(1);
  });

  it('renders an inline start error instead of a silent failure', () => {
    render(
      <MemoryRouter>
        <PenaltySetup
          difficulty="medium"
          onDifficultyChange={vi.fn()}
          onStart={vi.fn()}
          error="Сервер недоступен. Попробуйте ещё раз."
        />
      </MemoryRouter>,
    );

    expect(screen.getByRole('alert')).toHaveTextContent(
      'Сервер недоступен',
    );
  });
});
