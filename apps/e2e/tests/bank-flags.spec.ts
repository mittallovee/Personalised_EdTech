import { expect, test } from "@playwright/test";

import {
  csrfOf,
  expectNoSeriousA11yViolations,
  readyContent,
  signedInOwner,
  unique,
} from "./helpers";

// M14 14j (L-02): the Owner sees the flags in use as chips above the bank, clicks one to see only
// the questions that carry it, and each row says which flags it has. The counts and who may see
// them are checked in the API tests.

test("the Owner filters the bank by a flag from its chip", async ({ browser, baseURL }) => {
  const { context } = await signedInOwner(browser, baseURL!, `Flags ${unique()}`);
  const content = await readyContent(context, baseURL!);
  const headers = { Origin: baseURL!, "X-CSRF-Token": await csrfOf(context) };
  const made: { id: string; code: string }[] = [];
  for (const stem of ["A block slides down a ramp.", "A ball rolls along a floor."]) {
    const data = { content: { ...content, stem: [{ kind: "paragraph", text: stem }] } };
    const res = await context.request.post("/api/v1/questions", { headers, data });
    expect(res.status()).toBe(201);
    made.push((await res.json()) as { id: string; code: string });
  }
  const [flagged, plain] = made;
  const flag = await context.request.put(`/api/v1/questions/${flagged!.id}/extras/flag.no_answer`, {
    headers,
    data: { value: { blocking: true, note: "check the key" } },
  });
  expect(flag.ok()).toBe(true);

  const page = await context.newPage();
  await page.goto("/questions");
  const bank = page.getByRole("region", { name: "Question bank" });
  const count = bank.getByRole("status");
  await expect(count).toHaveText("2 questions");
  const chip = bank.getByRole("group", { name: "Flags" }).getByRole("button", {
    name: "no answer (1)",
  });
  await expect(chip).toHaveAttribute("aria-pressed", "false");
  await expect(bank.getByText("no answer (blocks publishing)")).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  await chip.click();
  await expect(chip).toHaveAttribute("aria-pressed", "true");
  await expect(count).toHaveText("1 question");
  await expect(bank.getByRole("link", { name: flagged!.code })).toBeVisible();
  await expect(bank.getByRole("link", { name: plain!.code })).toHaveCount(0);

  await chip.click();
  await expect(count).toHaveText("2 questions");
});
