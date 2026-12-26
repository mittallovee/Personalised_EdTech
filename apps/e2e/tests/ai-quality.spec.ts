import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations, openMenu, signedInOwner, unique } from "./helpers";

// M8 (H-16): the Owner opens the AI quality table. A new coaching has no finished AI runs yet, so
// the table says so; the numbers themselves are checked against exact data in the API tests.

test("the Owner opens the AI quality table and a new coaching has no runs yet", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Quality ${unique()}`);
  const page = await context.newPage();
  await page.goto("/");
  await openMenu(page);
  await page.getByRole("link", { name: "AI quality" }).click();

  await expect(page).toHaveURL(/\/admin\/ai-quality$/);
  await expect(page.getByRole("heading", { name: "AI quality" })).toBeVisible();
  await expect(page.getByText("No finished runs in this range yet.")).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // A backwards range is refused with the server's words, not silently accepted.
  await page.getByLabel("From", { exact: true }).fill("2026-12-02");
  await page.getByLabel("To", { exact: true }).fill("2026-12-01");
  await page.getByRole("button", { name: "Show" }).click();
  await expect(page.locator('main [role="alert"]')).toContainText(/before the start/i);
});
