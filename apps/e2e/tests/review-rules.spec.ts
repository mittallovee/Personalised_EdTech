import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations, signedInOwner, unique } from "./helpers";

// E-03 (M8 PR 8d-2): the Owner sees the review rule and how many people can review. In a new
// coaching only the Owner can pass QC and approve, so turning the rule on is refused with the
// API's explanation, and the switch stays off.

test("a coaching with one reviewer cannot require a different reviewer", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Review Rules ${unique()}`);
  const page = await context.newPage();
  await page.goto("/admin/review-rules");
  await expect(page.getByRole("heading", { name: "Review rules", level: 1 })).toBeVisible();

  const rules = page.getByRole("region", { name: "Reviewer must differ" });
  await expect(rules).toContainText("People who can pass QC: 1. People who can approve: 1.");
  await expect(rules).toContainText("At least two people must be able to pass QC");
  const box = rules.getByRole("checkbox");
  await expect(box).not.toBeChecked();
  await expectNoSeriousA11yViolations(page);

  await box.click();
  await expect(rules.getByRole("alert")).toContainText("At least two people must be able to");
  await expect(rules.getByRole("alert")).toContainText("nothing could be published");
  await expect(box).not.toBeChecked();
});
