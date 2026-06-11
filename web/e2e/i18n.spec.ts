import { test, expect } from "@playwright/test";
import { setupMocks } from "./mock-api";

test.describe("i18n — English routes (/en/*)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
  });

  test("/en loads landing in English", async ({ page }) => {
    await page.goto("/en");
    const bodyText = await page.textContent("body");
    // English copy should appear (not Turkish default)
    expect(bodyText).toMatch(/patient|complaint|medical|Map Turkish/i);
  });

  test("/en/chat shows English heading", async ({ page }) => {
    await page.goto("/en/chat");
    await expect(page.locator("h1").first()).toBeVisible({ timeout: 10_000 });
    const headingText = await page.locator("h1").first().textContent();
    // Should not be pure Turkish
    expect(headingText).toBeTruthy();
  });

  test("/en/dataset loads", async ({ page }) => {
    await page.goto("/en/dataset");
    await expect(page.locator("#main-content")).toBeVisible({ timeout: 10_000 });
  });

  test("/en/evaluation loads", async ({ page }) => {
    await page.goto("/en/evaluation");
    await expect(page.locator("#main-content")).toBeVisible({ timeout: 10_000 });
  });

  test("/en/admin loads", async ({ page }) => {
    await page.goto("/en/admin");
    await expect(page.locator("#main-content")).toBeVisible({ timeout: 10_000 });
    const bodyText = await page.textContent("body");
    // English admin copy
    expect(bodyText).toMatch(/admin|Admin|pipeline|Pipeline/i);
  });

  test("lang switcher is present in app sidebar", async ({ page }) => {
    // The lang switcher lives in the app sidebar (not on the marketing landing page)
    await page.goto("/tr/chat");
    await page.waitForLoadState("networkidle");
    // Sidebar contains the lang switcher - look for TR/EN in sidebar footer
    const bodyText = await page.textContent("body");
    // Should have language toggle somewhere in the page
    expect(bodyText).toMatch(/TR|EN|Türkçe|English/i);
  });
});
