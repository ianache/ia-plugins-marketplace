import { test, expect } from '@playwright/test';

test('login con credenciales de prueba muestra la bienvenida', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('usuario').fill('demo');
  await page.getByLabel('contrasena').fill('demo');
  await page.getByRole('button', { name: 'Entrar' }).click();
  await expect(page.getByText('Bienvenido', { exact: true })).toBeVisible();
});
