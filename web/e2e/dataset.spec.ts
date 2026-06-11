import { test, expect } from "@playwright/test";
import { setupMocks } from "./mock-api";

test.describe("Dataset explorer (/dataset)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
    await page.goto("/tr/dataset");
  });

  test("page loads with table or list", async ({ page }) => {
    // Wait for data to load (table rows or row items)
    await expect(
      page.locator("table, [role='table'], [role='row']").first(),
    ).toBeVisible({ timeout: 10_000 });
  });

  test("mock data row is visible", async ({ page }) => {
    // Mock data has "başım zonkluyor"
    await expect(page.locator("text=başım zonkluyor")).toBeVisible({
      timeout: 10_000,
    });
  });

  test("search input is present", async ({ page }) => {
    // Should have a search/filter input
    const searchInput = page.locator(
      "input[type='search'], input[placeholder*='Ara'], input[placeholder*='Search'], input[type='text']",
    );
    await expect(searchInput.first()).toBeVisible({ timeout: 5_000 });
  });

  test("page has main landmark", async ({ page }) => {
    await expect(page.locator("#main-content")).toBeVisible();
  });

  test("stat/total is shown", async ({ page }) => {
    // Should show total count (1 in mock)
    const bodyText = await page.textContent("body");
    // total = 1
    expect(bodyText).toContain("1");
  });
});
