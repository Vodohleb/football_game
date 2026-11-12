import { PALETTE } from '@/constants/palette';

export type GameCategory = 'all' | 'knowledge' | 'reaction' | 'squad';

export interface GameMeta {
  code: string;
  title: string;
  short: string;
  description: string;
  category: Exclude<GameCategory, 'all'>;
  accent: string;
  accentColor: string;
  accentSecondary: string;
  cover: string;
  route: string;
  difficulty: 'Лёгкая' | 'Средняя' | 'Сложная';
  modes: { value: string; label: string }[];
  defaultMode: string;
}

export const GAME_META: Record<string, GameMeta> = {
  draft: {
    code: 'draft',
    title: 'Draft Challenge',
    short: 'Draft',
    description:
      'Соберите состав из 11 игроков: схема, капитан, сыгранность и условия испытания.',
    category: 'squad',
    accent: 'from-lime-500/30 to-emerald-900/10',
    accentColor: PALETTE.lime,
    accentSecondary: PALETTE.limeDeep,
    cover: '/images/games/cover-draft.jpg',
    difficulty: 'Средняя',
    route: '/app/games/draft',
    modes: [
      { value: 'classic', label: 'Classic' },
      { value: 'daily', label: 'Daily' },
      { value: 'challenge', label: 'Challenge' },
      { value: 'club', label: 'Club' },
      { value: 'pvp', label: 'PvP' },
    ],
    defaultMode: 'classic',
  },
  guess_player: {
    code: 'guess_player',
    title: 'Guess the Player',
    short: 'Guess',
    description:
      'Узнайте футболиста по полной карьере: клубы, годы, сборная и позиция. Чем быстрее ответ — тем больше очков.',
    category: 'knowledge',
    accent: 'from-blue-500/30 to-indigo-900/10',
    accentColor: PALETTE.blue,
    accentSecondary: '#2658a8',
    cover: '/images/games/cover-guess_player.jpg',
    difficulty: 'Средняя',
    route: '/app/games/guess-player',
    modes: [
      { value: 'classic', label: 'Classic' },
      { value: 'endless', label: 'Endless' },
      { value: 'daily', label: 'Daily' },
    ],
    defaultMode: 'classic',
  },
  penalty: {
    code: 'penalty',
    title: 'Penalty Shootout',
    short: 'Penalty',
    description:
      'Пять ударов, девять секторов и вратарь, который читает ваши мысли.',
    category: 'reaction',
    accent: 'from-rose-500/30 to-red-900/10',
    accentColor: PALETTE.red,
    accentSecondary: '#9c2f3c',
    cover: '/images/games/cover-penalty.jpg',
    difficulty: 'Сложная',
    route: '/app/games/penalty',
    modes: [{ value: 'medium', label: '4 сложности' }],
    defaultMode: 'medium',
  },
  tiki_taka_toe: {
    code: 'tiki_taka_toe',
    title: 'Tiki-Taka-Toe',
    short: 'Tiki-Taka',
    description:
      'Заполните сетку 3×3 футболистами, подходящими под пересечение условий.',
    category: 'knowledge',
    accent: 'from-purple-500/30 to-fuchsia-900/10',
    accentColor: PALETTE.purple,
    accentSecondary: '#6034a8',
    cover: '/images/games/cover-tiki_taka_toe.jpg',
    difficulty: 'Сложная',
    route: '/app/games/tiki-taka',
    modes: [
      { value: 'classic', label: 'Classic' },
      { value: 'daily', label: 'Daily' },
    ],
    defaultMode: 'classic',
  },
  higher_lower: {
    code: 'higher_lower',
    title: 'Higher or Lower',
    short: 'Higher/Lower',
    description:
      'Сравните двух футболистов по выбранной характеристике. Ошибка может стоить серии.',
    category: 'knowledge',
    accent: 'from-amber-500/30 to-orange-900/10',
    accentColor: PALETTE.gold,
    accentSecondary: '#a87922',
    cover: '/images/games/cover-higher_lower.jpg',
    difficulty: 'Средняя',
    route: '/app/games/higher-lower',
    modes: [
      { value: 'classic', label: 'Classic' },
      { value: 'endless', label: 'Endless' },
      { value: 'daily', label: 'Daily' },
    ],
    defaultMode: 'classic',
  },
  mystery_player: {
    code: 'mystery_player',
    title: 'Mystery Player',
    short: 'Mystery',
    description:
      'Четыре подсказки по порядку: страна, лига, позиция и клуб. Чем раньше ответ — тем больше очков.',
    category: 'knowledge',
    accent: 'from-cyan-500/30 to-sky-900/10',
    accentColor: PALETTE.cyan,
    accentSecondary: '#1b8f78',
    cover: '/images/games/cover-mystery_player.jpg',
    difficulty: 'Сложная',
    route: '/app/games/mystery-player',
    modes: [
      { value: 'classic', label: 'Classic' },
      { value: 'endless', label: 'Endless' },
      { value: 'daily', label: 'Daily' },
    ],
    defaultMode: 'classic',
  },
};

export const GAME_ORDER = [
  'draft',
  'guess_player',
  'penalty',
  'tiki_taka_toe',
  'higher_lower',
  'mystery_player',
];

export const GAME_CATEGORIES: { value: GameCategory; label: string }[] = [
  { value: 'all', label: 'Все игры' },
  { value: 'knowledge', label: 'На знания' },
  { value: 'reaction', label: 'На реакцию' },
  { value: 'squad', label: 'Составление команд' },
];

export const STAT_LABELS: Record<string, string> = {
  overall_rating: 'общий рейтинг',
  pace: 'скорость',
  shooting: 'удар',
  passing: 'пас',
  dribbling: 'дриблинг',
  defending: 'защита',
  physical: 'физика',
};

export const PVP_GAMES = [
  { value: 'pvp_penalty', label: 'Penalty PvP' },
  { value: 'pvp_quiz', label: 'Football Quiz PvP' },
];
