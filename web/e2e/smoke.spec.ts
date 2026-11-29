import { expect, test } from "@playwright/test";

test("login page renders", async ({ page }) => {
  await page.goto("/login");
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await expect(page.getByLabel("Email")).toBeVisible();
  await expect(page.getByLabel("Password")).toBeVisible();
});

test("signed-out visit to /matches redirects to /login", async ({ page }) => {
  await page.goto("/matches");
  await expect(page).toHaveURL(/\/login\?next=%2Fmatches$/);
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
});

test("signed-out API call gets 401, not data", async ({ request }) => {
  const response = await request.post("/api/outreach", { data: {} });
  expect(response.status()).toBe(401);
});
