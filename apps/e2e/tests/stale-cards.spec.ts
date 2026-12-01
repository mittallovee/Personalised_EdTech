import { expect, test, type BrowserContext, type Page } from "@playwright/test";

import { csrfOf, signedInOwner, unique } from "./helpers";

// A card on a list must not be rebuilt when its row changes. When someone else has changed a model
// or a prompt first, the card says so and reloads the list; the reload brings a new revision, and a
// card keyed by that revision was thrown away with the explanation still on it, so the person saw
// nothing and did not know why their change had not happened. Each check first waits for something
// only the reloaded list shows (the newer state), and only then looks for the message, so it cannot
// pass by catching the message in the split second before it vanished. (Waiting for "networkidle"
// does not do this: on a page that has already loaded it returns at once.)

const FAKE_KEY = "demo-key-" + "b".repeat(16) + "qRsT"; // plainly fake, as in ai.spec.ts

async function send(
  context: BrowserContext,
  baseURL: string,
  path: string,
  data: object,
  revision?: number,
): Promise<Record<string, unknown>> {
  const headers: Record<string, string> = {
    Origin: baseURL,
    "X-CSRF-Token": await csrfOf(context),
  };
  if (revision !== undefined) headers["If-Match"] = `"rev-${revision}"`;
  const response = await context.request.post(path, { headers, data });
  expect(response.ok(), `${path}: HTTP ${response.status()}`).toBe(true);
  return (await response.json()) as Record<string, unknown>;
}

test("a model changed in another tab: the stale tab says so and keeps saying it", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Stale Models ${unique()}`);
  const first = await context.newPage();
  await first.goto("/admin/ai");
  const openai = first.getByRole("form", { name: "OpenAI key" });
  await openai.getByLabel("Key").fill(FAKE_KEY);
  await openai.getByRole("button", { name: "Save key" }).click();
  await expect(first.getByText("Stored, ending qRsT")).toBeVisible();
  const models = first.getByRole("region", { name: "Models" });
  await models
    .locator("div")
    .filter({ has: first.getByRole("heading", { name: "OpenAI", level: 3 }) })
    .first()
    .getByRole("button", { name: "Refresh the list" })
    .click();
  await expect(models.getByLabel("Offer Demo small")).toBeVisible({ timeout: 30_000 });

  // A second tab turns the model on first.
  const second = await context.newPage();
  await second.goto("/admin/ai");
  const offer = second.getByRole("region", { name: "Models" }).getByLabel("Offer Demo small");
  await offer.click();
  await expect(offer).toBeChecked();

  // The first tab still shows it off and tries the same.
  await models.getByLabel("Offer Demo small").click();
  await expect(models.getByLabel("Offer Demo small")).toBeChecked(); // reloaded: the newer state
  const row = models.getByRole("listitem").filter({ hasText: "demo-small" });
  await expect(row.getByRole("alert")).toHaveText(
    "Someone else changed this model. The list has been reloaded.",
  );
});

test("a prompt changed in another tab: the stale tab says so, and a used version stays in view", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Stale Prompts ${unique()}`);
  // The coaching's own Tag prompt, with two versions and the first in use.
  const write = (note: string) =>
    send(context, baseURL!, "/api/v1/ai/prompts/versions", {
      scope: "COACHING",
      operation: "TAG",
      instructions: `Tag {{question}} using only {{syllabus}}. (${note})`,
      temperature: null,
      change_note: note,
    });
  type Saved = { template: { id: string; revision: number }; version: { id: string } };
  const one = (await write("First wording")) as Saved;
  const two = (await write("Second wording")) as Saved; // its template carries the latest revision
  await send(
    context,
    baseURL!,
    `/api/v1/ai/prompts/templates/${one.template.id}/activate`,
    { version_id: one.version.id },
    two.template.revision,
  );

  const ours = (page: Page) =>
    page
      .getByRole("region", { name: "Tag a question" })
      .getByRole("listitem")
      .filter({ hasText: "Your coaching's prompt" })
      .first();
  const first = await context.newPage();
  await first.goto("/prompts");
  await ours(first).getByRole("button", { name: "Show the text and versions" }).click();
  await expect(ours(first).getByRole("region", { name: "Versions" })).toBeVisible();

  // A second tab switches to version 2; its versions stay open, now showing version 2 in use.
  const second = await context.newPage();
  await second.goto("/prompts");
  await ours(second).getByRole("button", { name: "Show the text and versions" }).click();
  await ours(second).getByRole("button", { name: "Use this" }).click();
  await expect(ours(second).getByText("Version 2 in use")).toBeVisible(); // reloaded
  await expect(ours(second).getByRole("region", { name: "Versions" })).toContainText(
    "Version 2 (in use)",
  );

  // The first tab still thinks version 1 is in use and tries the same switch.
  await ours(first).getByRole("button", { name: "Use this" }).click();
  await expect(ours(first).getByText("Version 2 in use")).toBeVisible(); // reloaded
  await expect(ours(first).getByRole("alert")).toHaveText(
    "Someone else changed this prompt. It has been reloaded.",
  );
});
