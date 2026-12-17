import { expect, test, type BrowserContext } from "@playwright/test";

import {
  csrfOf,
  expectNoSeriousA11yViolations,
  readyContent,
  signedInOwner,
  unique,
} from "./helpers";

// M11 journey (design note T99), against a stack whose AI calls are answered by the built-in demo
// provider (AI_DEMO_PROVIDER=true, as in ai.spec.ts). The Owner switches Find similar on, sees the
// cost of preparing the bank before anything is sent, prepares it, and opens a question to see
// another one close in meaning. Then she asks for 3 variants, keeps 2 as drafts and opens one to
// see where it came from. Nothing here calls a real provider.

const FAKE_KEY = "demo-key-" + "b".repeat(16) + "vWxY"; // plainly fake, and too plain for a scanner

async function startQuestion(
  context: BrowserContext,
  baseURL: string,
  content: object,
): Promise<{ id: string; code: string }> {
  const started = await context.request.post("/api/v1/questions", {
    headers: { Origin: baseURL, "X-CSRF-Token": await csrfOf(context) },
    data: { content },
  });
  expect(started.status()).toBe(201);
  return (await started.json()) as { id: string; code: string };
}

test("the Owner prepares Find similar, sees a similar question, and keeps 2 of 3 variants as drafts", async ({
  browser,
  baseURL,
}) => {
  test.setTimeout(300_000); // the worker embeds and writes variants in the background

  const { context } = await signedInOwner(browser, baseURL!, `M11 similar ${unique()}`);
  const content = await readyContent(context, baseURL!);
  // Two questions on the same idea, saved before Find similar is on, so the bank needs preparing.
  const source = await startQuestion(context, baseURL!, content);
  const other = structuredClone(content) as { stem: { text: string }[] };
  other.stem[0]!.text = "A car moves at a steady speed. How far does it go in 3 seconds?";
  const neighbour = await startQuestion(context, baseURL!, other);

  // --- The Owner: a key, a chat model and an embedding model, a budget --------------------------
  const page = await context.newPage();
  await page.goto("/admin/ai");
  const openai = page.getByRole("form", { name: "OpenAI key" });
  await openai.getByLabel("Key").fill(FAKE_KEY);
  await openai.getByRole("button", { name: "Save key" }).click();
  await expect(page.getByText("Stored, ending vWxY")).toBeVisible();

  const models = page.getByRole("region", { name: "Models" });
  await models
    .locator("div")
    .filter({ has: page.getByRole("heading", { name: "OpenAI", level: 3 }) })
    .first()
    .getByRole("button", { name: "Refresh the list" })
    .click();
  for (const name of ["Demo small", "Demo embedding"]) {
    await expect(models.getByLabel(`Offer ${name}`)).toBeVisible({ timeout: 30_000 });
    await models.getByLabel(`Offer ${name}`).click(); // it flips once the server has saved it
    await expect(models.getByLabel(`Offer ${name}`)).toBeChecked();
  }
  const rate = page.getByRole("form", { name: "Rate and budget" });
  await rate.getByLabel("Rupees for one US dollar").fill("100");
  await rate.getByLabel("Default monthly budget per person (rupees)").fill("1000");
  await rate.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Saved. New runs use these numbers.")).toBeVisible();

  // --- Find similar: switch on, cost first, then prepare the bank --------------------------------
  const similar = page.getByRole("region", { name: "Find similar" });
  await expect(similar.getByRole("status")).toContainText("Find similar is off");
  const settings = similar.getByRole("form", { name: "Find similar settings" });
  await settings.getByLabel("On", { exact: true }).check();
  const choose = settings.getByLabel("Embedding model");
  const embedding = await choose
    .locator("option", { hasText: "Demo embedding" })
    .getAttribute("value");
  await choose.selectOption(embedding!);
  await settings.getByRole("button", { name: "Save" }).click();
  await expect(
    similar.getByText("Saved. New and changed questions are prepared from now on."),
  ).toBeVisible();

  await similar.getByRole("button", { name: "Check the cost of preparing the bank" }).click();
  await expect(similar.getByText(/^2 questions to prepare, costing at most US\$ /)).toBeVisible();
  await similar.getByRole("button", { name: "Prepare the bank" }).click();
  // The section reads the progress again by itself until the worker is done.
  await expect(similar.getByText("2 of 2 questions are ready for Find similar.")).toBeVisible({
    timeout: 120_000,
  });
  await expectNoSeriousA11yViolations(page);

  // --- A question shows the other one as similar in meaning ---------------------------------------
  await page.goto(`/questions/${source.id}`);
  const panel = page.getByRole("region", { name: "Similar questions" });
  await expect(panel.getByRole("link", { name: neighbour.code, exact: true })).toBeVisible({
    timeout: 30_000,
  });
  await expect(panel.getByRole("link", { name: source.code, exact: true })).toHaveCount(0);

  // --- Make 3 variants, keep 2 as drafts ----------------------------------------------------------
  await page.getByRole("tab", { name: "AI" }).click();
  const variants = page.getByRole("region", { name: "Make variants" });
  const form = variants.getByRole("form", { name: "Variants to ask for" });
  await form.getByLabel("How many").fill("3");
  await form.getByLabel("Note for the AI (optional)").fill("Change the numbers.");
  await form.getByRole("button", { name: "Check the cost" }).click();
  await expect(
    variants.getByText(/^3 variants, costing at most US\$ .+, charged to you\.$/),
  ).toBeVisible();
  await form.getByRole("button", { name: "Start" }).click();
  await expect(variants.getByText("3 variants are ready to look at.")).toBeVisible({
    timeout: 120_000,
  });
  await expect(variants.getByRole("article", { name: /^Variant \d+$/ })).toHaveCount(3);
  await expectNoSeriousA11yViolations(page);

  await variants.getByLabel(/^Keep variant 1 /).check();
  await variants.getByLabel(/^Keep variant 2 /).check();
  await variants.getByRole("button", { name: "Create drafts" }).click();
  const made = variants.getByRole("link", { name: /^Made draft / });
  await expect(made).toHaveCount(2);

  // --- A kept variant is a draft that says where it came from --------------------------------------
  await made.first().click();
  const origin = page.locator("p", { hasText: /^Variant of/ });
  await expect(origin).toBeVisible();
  await expect(origin.getByRole("link", { name: source.code, exact: true })).toHaveAttribute(
    "href",
    `/questions/${source.id}`,
  );
});
