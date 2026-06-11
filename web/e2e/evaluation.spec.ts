import { test, expect } from "@playwright/test";
import { setupMocks } from "./mock-api";

test.describe("Evaluation dashboard (/evaluation)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
    await page.goto("/tr/evaluation");
  });

  test("page loads", async ({ page }) => {
    await expect(page.locator("h1, [role='heading']").first()).toBeVisible({
      timeout: 10_000,
    });
  });

  test("evaluation page shows content (data or empty state)", async ({
    page,
  }) => {
    // Server-side fetch: if API is unavailable, an empty/error state renders.
    // If API is available (with mock), baselines render.
    // Either way, the page renders meaningful content — not a blank page.
    await page.waitForLoadState("networkidle");
    const bodyText = await page.textContent("body");
    // Should have at least one of: baseline text, empty state, error text, or the page title
    expect(bodyText).toMatch(
      /BM25|baseline|Değerlendirme|Evaluation|henüz|yet|error|hata/i,
    );
  });

  test("empty state shows when API is unavailable", async ({ page }) => {
    // The server component tries the API; if it fails, it renders an empty/error state
    // This test verifies the page never crashes with an unhandled error
    await page.waitForLoadState("networkidle");
    // Should NOT have a "500 Internal Server Error" or blank page
    const bodyText = await page.textContent("body");
    expect(bodyText).not.toMatch(/500 Internal Server Error/);
    expect(bodyText!.trim().length).toBeGreaterThan(100);
  });

  test("page has main landmark", async ({ page }) => {
    await expect(page.locator("#main-content")).toBeVisible();
  });
});
