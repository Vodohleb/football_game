import { PALETTE } from '@/constants/palette';

export type PenaltyDifficulty = 'easy' | 'medium' | 'hard' | 'expert';

export interface PenaltyDifficultyMeta {
  key: PenaltyDifficulty;
  label: string;
  tagline: string;
  description: string;
  keeper: string;
  stars: 1 | 2 | 3 | 4;
  color: string;
  soft: string;
  /** Mirrors the server profile so the keeper animation matches difficulty. */
  keeperSpeed: number;
}

export const PENALTY_DIFFICULTIES: PenaltyDifficultyMeta[] = [
  {
    key: 'easy',
    label: 'Лёгкая',
    tagline: 'Для знакомства с игрой',
    description:
      'Идеальный уровень, чтобы освоить сектора и почувствовать ритм серии.',
    keeper: 'Вратарь реагирует медленно, часто ошибается и предсказуемо остаётся в центре.',
    stars: 1,
    color: PALETTE.emerald,
    soft: 'rgba(53, 227, 160, 0.14)',
    keeperSpeed: 0.62,
  },
  {
    key: 'medium',
    label: 'Средняя',
    tagline: 'Сбалансированное испытание',
    description:
      'Классическая серия пенальти: вратарь читает удар, но оставляет шансы.',
    keeper: 'Средняя скорость реакции и ровное распределение направлений.',
    stars: 2,
    color: PALETTE.blue,
    soft: 'rgba(91, 167, 255, 0.14)',
    keeperSpeed: 0.48,
  },
  {
    key: 'hard',
    label: 'Сложная',
    tagline: 'Для опытных игроков',
    description:
      'Вратарь быстрее и точнее. Придётся менять направления и рисковать.',
    keeper: 'Быстрее читает удар, точнее выбирает направление и реже ошибается.',
    stars: 3,
    color: PALETTE.gold,
    soft: 'rgba(255, 209, 102, 0.14)',
    keeperSpeed: 0.36,
  },
  {
    key: 'expert',
    label: 'Эксперт',
    tagline: 'Максимальное испытание',
    description:
      'Вратарь почти мгновенно реагирует и запоминает ваши любимые сектора.',
    keeper: 'Мгновенная реакция, минимум ошибок и адаптация к повторяющимся ударам.',
    stars: 4,
    color: PALETTE.red,
    soft: 'rgba(255, 109, 121, 0.14)',
    keeperSpeed: 0.26,
  },
];

const STORAGE_KEY = 'football-arena-penalty-difficulty';
export const DEFAULT_PENALTY_DIFFICULTY: PenaltyDifficulty = 'medium';

export function isPenaltyDifficulty(
  value: unknown,
): value is PenaltyDifficulty {
  return PENALTY_DIFFICULTIES.some((item) => item.key === value);
}

export function penaltyDifficultyMeta(
  key: string | null | undefined,
): PenaltyDifficultyMeta {
  return (
    PENALTY_DIFFICULTIES.find((item) => item.key === key) ??
    PENALTY_DIFFICULTIES[1]
  );
}

export function readStoredPenaltyDifficulty(): PenaltyDifficulty {
  if (typeof window === 'undefined') {
    return DEFAULT_PENALTY_DIFFICULTY;
  }
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return isPenaltyDifficulty(raw) ? raw : DEFAULT_PENALTY_DIFFICULTY;
  } catch {
    return DEFAULT_PENALTY_DIFFICULTY;
  }
}

export function storePenaltyDifficulty(
  difficulty: PenaltyDifficulty,
): void {
  if (typeof window === 'undefined') {
    return;
  }
  try {
    window.localStorage.setItem(STORAGE_KEY, difficulty);
  } catch {
    // Storage can be unavailable in private mode; the match still works.
  }
}
