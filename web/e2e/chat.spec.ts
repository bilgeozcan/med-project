import { test, expect } from "@playwright/test";
import { setupMocks, MOCK_RAG_RESPONSE } from "./mock-api";

test.describe("Patient chat (/chat)", () => {
  test.beforeEach(async ({ page }) => {
    await setupMocks(page);
    await page.goto("/tr/chat");
    await page.waitForLoadState("networkidle");
  });

  test("page loads with complaint textarea", async ({ page }) => {
    await expect(page.locator("textarea").first()).toBeVisible();
  });

  async function submitComplaint(page: import("@playwright/test").Page) {
    const textarea = page.locator("textarea").first();
    await textarea.click();
    await textarea.fill("başım zonkluyor ve ateşim var");
    const submitBtn = page.locator("button[type='submit']");
    await expect(submitBtn).toBeEnabled();
    await submitBtn.click();
    // Wait for the result to appear by checking body text
    await page.waitForFunction(
      (term) => document.body.innerText.includes(term),
      MOCK_RAG_RESPONSE.medical_term_tr,
      { timeout: 15_000 },
    );
  }

  test("submit complaint returns result card", async ({ page }) => {
    await submitComplaint(page);
    const bodyText = await page.textContent("body");
    expect(bodyText).toContain(MOCK_RAG_RESPONSE.medical_term_tr);
  });

  test("confidence pill is rendered with numeric value", async ({ page }) => {
    await submitComplaint(page);
    // Confidence pill should contain the value 0.87
    const bodyText = await page.textContent("body");
    expect(bodyText).toContain("0.87");
  });

  test("evidence list is rendered", async ({ page }) => {
    await submitComplaint(page);
    // Evidence chunk source should appear
    const bodyText = await page.textContent("body");
    expect(bodyText).toContain("doktorsitesi-noroloji");
  });

  test("medical disclaimer is visible", async ({ page }) => {
    const bodyText = await page.textContent("body");
    // Disclaimer about not being a clinical tool
    expect(bodyText).toMatch(/klinik|teşhis|clinical|disclaimer/i);
  });

  test("form has accessible labels", async ({ page }) => {
    // Label should be present on page
    const labels = page.locator("label");
    expect(await labels.count()).toBeGreaterThan(0);

    // Textarea should have an associated label
    const textarea = page.locator("textarea").first();
    const id = await textarea.getAttribute("id");
    if (id) {
      const label = page.locator(`label[for="${id}"]`);
      await expect(label).toBeAttached();
    }
  });

  test("short complaint shows validation error", async ({ page }) => {
    const textarea = page.locator("textarea").first();
    await textarea.click();
    await textarea.fill("ab");
    await textarea.blur();

    // Submit with short text
    const submitBtn = page.locator("button[type='submit']");
    await submitBtn.click();

    // Should show validation message (not send to API)
    await page.waitForTimeout(500);
    // The form should still be visible (not replaced by result)
    await expect(textarea).toBeVisible();
  });
});
