import { expect, test } from "@playwright/test";

import {
  csrfOf,
  expectNoSeriousA11yViolations,
  readyContent,
  signedInOwner,
  unique,
} from "./helpers";

// M8 PR 8g (D-17, T74b): tick several questions, preview, send them for review.

test("select questions, preview, and send them all for review", async ({ browser, baseURL }) => {
  const { context } = await signedInOwner(browser, baseURL!, `Bulk ${unique()}`);
  const content = await readyContent(context, baseURL!);
  const headers = { Origin: baseURL!, "X-CSRF-Token": await csrfOf(context) };
  for (let i = 0; i < 3; i++) {
    const created = await context.request.post("/api/v1/questions", { headers, data: { content } });
    expect(created.status()).toBe(201);
  }

  const page = await context.newPage();
  await page.goto("/questions");
  const bank = page.getByRole("region", { name: "Question bank" });
  await bank.getByRole("button", { name: "Select all shown" }).click();
  const bulk = bank.getByRole("region", { name: "Bulk actions" });
  await expect(bulk.getByText("3 selected")).toBeVisible();

  await bulk.getByRole("button", { name: "Send for review" }).click();
  await expect(bulk.getByText("3 will change")).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await bulk.getByRole("button", { name: "Go ahead" }).click();

  await expect(bulk.getByText("3 changed")).toBeVisible();
  // The state filter has an "In review" choice too, so only the list is looked at.
  await expect(bank.getByRole("listitem").getByText("In review")).toHaveCount(3);
});
