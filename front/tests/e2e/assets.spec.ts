import { expect, test } from '@playwright/test';

const API_BASE = 'http://localhost:8000/api/v1';

test('player cards render local country, club and league images', async ({
  page,
  request,
}) => {
  const suffix = `${Date.now()}`.slice(-8);
  const username = `assets_${suffix}`;
  const res = await request.post(`${API_BASE}/auth/register`, {
    data: {
      email: `${username}@example.com`,
      username,
      password: 'Test12345',
    },
  });
  if (!res.ok()) {
    test.skip(true, 'backend unavailable');
    return;
  }
  const body = (await res.json()) as {
    data: { tokens: { access_token: string }; user: Record<string, unknown> };
  };

  await page.addInitScript(
    ({ accessToken, currentUser }) => {
      localStorage.setItem(
        'football-arena-auth',
        JSON.stringify({
          state: { accessToken, user: currentUser },
          version: 0,
        }),
      );
    },
    {
      accessToken: body.data.tokens.access_token,
      currentUser: body.data.user,
    },
  );

  await page.goto('/app/dashboard');
  const images = page.locator('img[src^="/media/"]');
  await expect(images.first()).toBeVisible({ timeout: 15_000 });
  await expect(
    page.locator('img[src^="/media/flags/"]').first(),
  ).toBeVisible({ timeout: 15_000 });
  await expect(
    page.locator('img[src^="/media/clubs/"]').first(),
  ).toBeVisible({ timeout: 15_000 });
  await expect(
    page.locator('img[src^="/media/leagues/"]').first(),
  ).toBeVisible({ timeout: 15_000 });

  const broken = await images.evaluateAll((nodes) =>
    nodes.filter((node) => {
      if (!(node instanceof HTMLImageElement)) {
        return false;
      }
      const rect = node.getBoundingClientRect();
      const visible =
        rect.bottom > 0 &&
        rect.top < window.innerHeight &&
        rect.right > 0 &&
        rect.left < window.innerWidth;
      return visible && (!node.complete || node.naturalWidth === 0);
    }).length,
  );
  expect(broken).toBe(0);
});
