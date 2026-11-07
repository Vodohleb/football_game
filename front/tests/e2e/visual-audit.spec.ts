import { expect, test, type Page, type Route } from '@playwright/test';

/**
 * Visual smoke test with a fully mocked API.
 *
 * It produces screenshots for the design review and guards against horizontal
 * overflow without needing Postgres/Redis/FastAPI running. Screenshots land in
 * `test-results/visual-audit/` and are intentionally not committed.
 */

const API_MARKER = '/api/v1/';

const USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'visual@example.com',
  username: 'visual_pro',
  display_name: 'Visual Pro',
  avatar_url: null,
  role: 'user',
  is_active: true,
  email_verified: true,
  created_at: '2026-01-01T00:00:00Z',
};

const ME = {
  user: USER,
  profile: {
    display_name: 'Visual Pro',
    avatar_url: null,
    level: 24,
    xp: 18420,
    total_games: 128,
    wins: 72,
    losses: 48,
  },
  wallet: { balance: 24500 },
};

const MY_RATING = {
  global_rating: 1680,
  global_rank: 42,
  matches_played: 128,
  wins: 72,
  losses: 48,
  draws: 8,
  season: null,
  season_rank: null,
  weekly_delta: 24,
  weekly_rank: 11,
  games: [
    {
      game_code: 'penalty',
      game_name: 'Penalty Shootout',
      rating: 1725,
      rank: 18,
      matches_played: 31,
      wins: 21,
      losses: 10,
      draws: 0,
    },
    {
      game_code: 'draft',
      game_name: 'Draft',
      rating: 1640,
      rank: 54,
      matches_played: 24,
      wins: 14,
      losses: 10,
      draws: 0,
    },
  ],
};

const GAMES = [
  ['draft', 'Draft', 'Соберите состав мечты'],
  ['guess_player', 'Guess the Player', 'Угадайте футболиста по подсказкам'],
  ['penalty', 'Penalty Shootout', 'Пять ударов против вратаря'],
  ['tiki_taka_toe', 'Tiki-Taka', 'Тактическая сетка'],
  ['higher_lower', 'Higher or Lower', 'Сравните рейтинги'],
  ['mystery_player', 'Mystery Player', 'Раскройте тайну'],
].map(([code, name, description], index) => ({
  id: `game-${index}`,
  code,
  name,
  description,
  is_active: true,
}));

const PLAYING_SESSION = {
  sessionId: 'mock-session',
  gameCode: 'penalty',
  mode: 'hard',
  startedAt: new Date().toISOString(),
  expiresAt: new Date(Date.now() + 240_000).toISOString(),
  timeLimitSeconds: 300,
  newRecord: false,
  result: null,
  state: {
    mode: 'hard',
    difficulty: 'hard',
    difficulty_label: 'Сложная',
    keeper_speed: 0.36,
    shots: 2,
    max_shots: 5,
    goals: 1,
    saves: 1,
    accuracy: 50,
    score: 100,
    finished: false,
    log: [
      {
        shot: 1,
        sector: 6,
        keeper_sector: 2,
        goal: true,
        keeper_read: false,
      },
      {
        shot: 2,
        sector: 7,
        keeper_sector: 7,
        goal: false,
        keeper_read: true,
      },
    ],
  },
};

const RESULT_SESSION = {
  ...PLAYING_SESSION,
  mode: 'expert',
  newRecord: true,
  state: {
    ...PLAYING_SESSION.state,
    mode: 'expert',
    difficulty: 'expert',
    difficulty_label: 'Эксперт',
    keeper_speed: 0.26,
    shots: 5,
    goals: 3,
    saves: 2,
    accuracy: 60,
    score: 300,
    finished: true,
  },
  result: {
    session_id: 'mock-session',
    game_code: 'penalty',
    game_name: 'Penalty Shootout',
    status: 'completed',
    score: 300,
    coins_earned: 60,
    xp_earned: 120,
    duration_seconds: 212,
    completed_at: new Date().toISOString(),
    replayed: false,
    result_data: {
      score: 300,
      goals: 3,
      shots: 5,
      saves: 2,
      accuracy: 60,
      difficulty: 'expert',
      difficulty_label: 'Эксперт',
      keeper_speed: 0.26,
      log: [],
    },
  },
};

function json(route: Route, data: unknown) {
  return route.fulfill({
    status: 200,
    contentType: 'application/json',
    body: JSON.stringify({ data, meta: null }),
  });
}

async function mockApi(page: Page) {
  await page.route(`**${API_MARKER}**`, async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/users/me')) {
      return json(route, ME);
    }
    if (path.endsWith('/leaderboard/me')) {
      return json(route, MY_RATING);
    }
    if (path.endsWith('/economy/progress')) {
      return json(route, {
        level: 24,
        xp: 18420,
        xp_required: 25000,
        progress: 73,
      });
    }
    if (path.endsWith('/games')) {
      return json(route, GAMES);
    }
    return json(route, null);
  });
}

async function seedAuth(page: Page) {
  await page.addInitScript((currentUser) => {
    localStorage.setItem(
      'football-arena-auth',
      JSON.stringify({
        state: { accessToken: 'mock-access-token', user: currentUser },
        version: 0,
      }),
    );
  }, USER);
}

async function seedSession(page: Page, session: unknown) {
  await page.addInitScript((payload) => {
    if (sessionStorage.getItem('football-arena-games')) {
      return;
    }
    sessionStorage.setItem(
      'football-arena-games',
      JSON.stringify({
        state: { sessions: { penalty: payload } },
        version: 0,
      }),
    );
  }, session);
}

async function horizontalOverflow(page: Page) {
  return page.evaluate(() => {
    const viewportWidth = document.documentElement.clientWidth;
    const scrollWidth = Math.max(
      document.documentElement.scrollWidth,
      document.body.scrollWidth,
    );
    return scrollWidth - viewportWidth;
  });
}

async function prepare(page: Page) {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await mockApi(page);
  await seedAuth(page);
  await page.addInitScript(() => {
    localStorage.setItem(
      'football-arena-sound-enabled',
      'false',
    );
  });
}

const SCENARIOS: {
  name: string;
  path: string;
  session?: unknown;
}[] = [
  { name: 'catalogue', path: '/app/games' },
  { name: 'penalty-setup', path: '/app/games/penalty' },
  { name: 'penalty-match', path: '/app/games/penalty', session: PLAYING_SESSION },
  { name: 'penalty-result', path: '/app/games/penalty', session: RESULT_SESSION },
];

const VIEWPORTS = [
  { width: 1920, height: 1080, label: 'desktop' },
  { width: 390, height: 844, label: 'mobile' },
];

test.describe('mocked visual audit', () => {
  for (const scenario of SCENARIOS) {
    for (const viewport of VIEWPORTS) {
      test(`${scenario.name} ${viewport.label}`, async ({ page }) => {
        await page.setViewportSize(viewport);
        await prepare(page);
        if (scenario.session) {
          await seedSession(page, scenario.session);
        }
        await page.goto(scenario.path);
        await page.waitForTimeout(2600);
        await page.evaluate(() => document.fonts.ready);

        expect(await horizontalOverflow(page)).toBeLessThanOrEqual(1);
        await page.screenshot({
          path: `test-results/visual-audit/${scenario.name}-${viewport.width}.png`,
          fullPage: false,
        });
      });
    }
  }
});
