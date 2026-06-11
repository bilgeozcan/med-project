import { test, expect } from "@playwright/test";
import { setupMocks, MOCK_STATS } from "./mock-api";

test.describe("Landing page (/)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
    await page.goto("/tr");
  });

  test("page loads with heading", async ({ page }) => {
    // Either the Turkish or any h1 is present
    await expect(page.locator("h1").first()).toBeVisible();
  });

  test("stat strip shows numbers from mock API", async ({ page }) => {
    // Values from MOCK_STATS
    const pageText = await page.textContent("body");
    // Should show dataset count or the dash fallback
    expect(pageText).toContain(String(MOCK_STATS.datasets_count));
    expect(pageText).toContain(String(MOCK_STATS.branches_count));
  });

  test("primary CTA navigates to /chat", async ({ page }) => {
    // Find a link that goes to chat
    const chatLinks = page.locator('a[href*="/chat"]');
    await expect(chatLinks.first()).toBeVisible();
    await chatLinks.first().click();
    await expect(page).toHaveURL(/\/chat/);
  });

  test("skip-link is present", async ({ page }) => {
    // Tab once from body to reveal skip link
    await page.keyboard.press("Tab");
    const skipLink = page
      .locator("a")
      .filter({ hasText: /içeriğe geç|skip to|içerik/i });
    // Skip link is in DOM even if not visible (sr-only)
    await expect(skipLink.first()).toBeAttached();
  });

  test("page has main landmark", async ({ page }) => {
    await expect(page.locator("#main-content, main").first()).toBeVisible();
  });
});
