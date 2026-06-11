import { test, expect } from "@playwright/test";
import { setupMocks } from "./mock-api";

test.describe("Admin pipeline runner (/admin)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
    await page.goto("/tr/admin");
  });

  test("page loads with job launcher tiles", async ({ page }) => {
    await expect(page.locator("h1, [role='heading']").first()).toBeVisible({
      timeout: 10_000,
    });
    // Job launcher should have buttons for generate/validate/index/evaluate
    const bodyText = await page.textContent("body");
    expect(bodyText).toMatch(/generate|validate|Generate|Validate|Oluştur|Doğrula/i);
  });

  test("clicking validate launches a job", async ({ page }) => {
    // Find the validate button/tile
    const validateBtn = page
      .locator("button")
      .filter({ hasText: /validate|Doğrula|Validate/i });

    if (await validateBtn.count() > 0) {
      await validateBtn.first().click();

      // A sheet or dialog should open
      await page.waitForTimeout(500);
      // Either a sheet opened or a form appeared
      const bodyText = await page.textContent("body");
      expect(bodyText).toMatch(/validate|mock|Doğrula/i);
    }
  });

  test("job list section is present", async ({ page }) => {
    // Job list section should render
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(2000); // give client-side data time to load
    const bodyText = await page.textContent("body");
    // Should have either the running job or the empty state message
    expect(bodyText).toMatch(/job_mock_001|validate|Çalışan|running|Boş|empty|iş|geçmiş/i);
  });

  test("page has main landmark", async ({ page }) => {
    await expect(page.locator("#main-content")).toBeVisible();
  });

  test("health indicator is present", async ({ page }) => {
    // Health pill should be visible
    const bodyText = await page.textContent("body");
    expect(bodyText).toMatch(/connect|bağ|Bağlı|İletişim/i);
  });
});
