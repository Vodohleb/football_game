import { expect, test, type Page } from '@playwright/test';

const API_BASE = 'http://localhost:8000/api/v1';

async function dismissLevelUp(page: Page) {
  const dialog = page.getByRole('dialog', { name: 'Новый уровень!' });
  try {
    await dialog.waitFor({ state: 'visible', timeout: 2_500 });
  } catch {
    return;
  }
  await page.getByRole('button', { name: 'Продолжить' }).click();
  await expect(dialog).toBeHidden();
}

async function playSeries(page: Page) {
  for (let shot = 1; shot <= 5; shot += 1) {
    await expect(page.getByText(`Удар ${shot} из 5`)).toBeVisible({
      timeout: 10_000,
    });
    await page.getByRole('button', { name: `Сектор ${shot}` }).click();
  }
  await expect(
    page.getByRole('button', { name: 'Повторить матч' }),
  ).toBeVisible({ timeout: 15_000 });
  await dismissLevelUp(page);
}

test('penalty difficulty selection, replay and change flow', async ({
  page,
  request,
}) => {
  test.setTimeout(120_000);
  const suffix = `${Date.now()}`.slice(-8);
  const username = `pn_${suffix}`;
  let token = '';
  let user: Record<string, unknown> | null = null;

  try {
    const response = await request.post(`${API_BASE}/auth/register`, {
      data: {
        email: `${username}@example.com`,
        username,
        password: 'Test12345',
      },
    });
    if (!response.ok()) {
      test.skip(true, 'Backend is not available; penalty test skipped');
      return;
    }
    const payload = (await response.json()) as {
      data: { tokens: { access_token: string }; user: Record<string, unknown> };
    };
    token = payload.data.tokens.access_token;
    user = payload.data.user;
  } catch {
    test.skip(true, 'Backend is not available; penalty test skipped');
    return;
  }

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
    { accessToken: token, currentUser: user },
  );

  await page.goto('/app/games/penalty');
  await expect(
    page.getByRole('heading', { name: 'Выберите сложность' }),
  ).toBeVisible();
  await expect(
    page.getByRole('radio', { name: /Средняя/ }),
  ).toHaveAttribute('aria-checked', 'true');

  await page.getByRole('radio', { name: /Эксперт/ }).click();
  await expect(
    page.getByRole('radio', { name: /Эксперт/ }),
  ).toHaveAttribute('aria-checked', 'true');
  await page.getByRole('button', { name: 'Начать матч' }).click();

  await expect(page.getByText('Эксперт').first()).toBeVisible({
    timeout: 10_000,
  });
  await playSeries(page);
  await expect(page.getByText('Эксперт').first()).toBeVisible();

  await page.getByRole('button', { name: 'Повторить матч' }).click();
  await expect(page.getByText('Удар 1 из 5')).toBeVisible({
    timeout: 10_000,
  });
  await playSeries(page);

  await page.getByRole('button', { name: 'Изменить сложность' }).click();
  await expect(
    page.getByRole('heading', { name: 'Выберите сложность' }),
  ).toBeVisible();
  await page.getByRole('radio', { name: /Лёгкая/ }).click();
  await page.getByRole('button', { name: 'Начать матч' }).click();
  await expect(page.getByText('Лёгкая').first()).toBeVisible({
    timeout: 10_000,
  });
  await playSeries(page);

  await page.getByRole('button', { name: 'В каталог' }).click();
  await expect(
    page.getByRole('heading', { name: 'Арена мини-игр' }),
  ).toBeVisible();
});
