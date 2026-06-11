/**
 * Accessibility audit using @axe-core/playwright.
 * Runs axe on every route and asserts 0 serious/critical violations.
 */

import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { setupMocks } from "./mock-api";

const routes = [
  { path: "/tr", name: "Landing (TR)" },
  { path: "/en", name: "Landing (EN)" },
  { path: "/tr/chat", name: "Chat" },
  { path: "/tr/dataset", name: "Dataset" },
  { path: "/tr/evaluation", name: "Evaluation" },
  { path: "/tr/admin", name: "Admin" },
];

for (const route of routes) {
  test(`a11y: ${route.name} (${route.path})`, async ({ page }) => {
    await setupMocks(page);
    await page.goto(route.path);

    // Wait for page to settle
    await page.waitForLoadState("networkidle");

    const results = await new AxeBuilder({ page })
      .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
      .exclude("#__next-dev-overlay") // exclude Next.js dev overlay if present
      .analyze();

    // Filter to serious and critical violations only
    const serious = results.violations.filter(
      (v) => v.impact === "serious" || v.impact === "critical",
    );

    if (serious.length > 0) {
      const details = serious
        .map(
          (v) =>
            `[${v.impact}] ${v.id}: ${v.description}\n  Nodes: ${v.nodes.map((n) => n.html).join(", ")}`,
        )
        .join("\n\n");
      expect.soft(serious.length, `Serious/critical a11y violations on ${route.path}:\n${details}`).toBe(0);
    }

    expect(serious.length).toBe(0);
  });
}
