import { expect, test } from "@playwright/test";

import {
  chooseReadingModel,
  csrfOf,
  expectNoSeriousA11yViolations,
  signedInOwner,
  unique,
} from "./helpers";

// M10 journey (design note T89), against a stack whose AI calls are answered by the built-in demo
// provider (AI_DEMO_PROVIDER=true) with the sandbox worker and the job worker running. The Owner
// links two concepts by hand and sees the picture, is refused a loop with a plain sentence, asks
// the AI for suggestions after seeing the cost, approves one proposal and rejects another, and
// merges one concept into another after reading a preview. Synthetic names only.

const NAMES = ["Numbers", "Vectors", "Motion", "Force", "Energy", "Momentum"];

test("concepts are linked, a loop is refused, suggestions are reviewed and a concept is merged", async ({
  browser,
  baseURL,
}) => {
  test.setTimeout(300_000);
  const { context } = await signedInOwner(browser, baseURL!, `M10 ${unique()}`);
  const owner = await context.newPage();
  await chooseReadingModel(owner); // turns the demo model on; the same model suggests links

  // --- Set up one subject with six concepts through the API --------------------------------
  const headers = { Origin: baseURL!, "X-CSRF-Token": await csrfOf(context) };
  const make = async (url: string, data: object) => {
    const response = await context.request.post(url, { headers, data });
    expect(response.status(), url).toBe(201);
    return ((await response.json()) as { id: string }).id;
  };
  const klass = await make("/api/v1/taxonomy/nodes", {
    kind: "CLASS",
    parent_id: null,
    name: "Class 11",
    sort_order: 1,
  });
  const subject = await make("/api/v1/taxonomy/nodes", {
    kind: "SUBJECT",
    parent_id: klass,
    name: "Physics",
    sort_order: 1,
  });
  for (const name of NAMES) {
    await make("/api/v1/taxonomy/concepts", { subject_id: subject, name, aliases: [] });
  }

  // --- Link two concepts by hand and see the picture ---------------------------------------
  await owner.goto("/admin/concepts");
  await owner.getByLabel("Subject").selectOption({ label: "Class 11 › Physics" });
  const concepts = owner.getByRole("list", { name: "Concepts" });
  const row = (name: string) => concepts.getByRole("listitem").filter({ hasText: name }).first();
  await row("Vectors").getByRole("button", { name: "Links" }).click();
  const links = owner.getByRole("region", { name: "Links of Vectors" });
  await links.getByRole("button", { name: "Add a prerequisite" }).click();
  await links.getByLabel("Find the concept to learn first").fill("Numbers");
  await links.getByRole("button", { name: "Find" }).click();
  await links.getByRole("button", { name: "Choose Numbers" }).click();
  await expect(links.getByText("Numbers is now a prerequisite of Vectors.")).toBeVisible();
  await expect(links.getByRole("list", { name: "Learn first" })).toContainText("Numbers");
  await expect(links.getByRole("figure", { name: "Neighbourhood of this concept" })).toContainText(
    "Numbers comes before Vectors",
  );
  await expectNoSeriousA11yViolations(owner);

  // --- The other way round would make a loop: refused in plain words -----------------------
  await row("Numbers").getByRole("button", { name: "Links" }).click();
  const numbers = owner.getByRole("region", { name: "Links of Numbers" });
  await numbers.getByRole("button", { name: "Add a prerequisite" }).click();
  await numbers.getByLabel("Find the concept to learn first").fill("Vectors");
  await numbers.getByRole("button", { name: "Find" }).click();
  await numbers.getByRole("button", { name: "Choose Vectors" }).click();
  await expect(numbers.getByRole("alert")).toContainText(/loop/i);

  // --- Ask the AI for suggestions: cost first, then a run, then review ---------------------
  await owner.goto("/admin/concept-links");
  await expect(
    owner.getByRole("heading", { name: "Concept links to review", level: 1 }),
  ).toBeVisible();
  await owner.getByLabel("Subject").selectOption({ label: "Class 11 › Physics" });
  const suggest = owner.getByRole("region", { name: "Suggest links" });
  await suggest.getByLabel("Model").selectOption({ label: "Demo large (OPENAI)" });
  await suggest.getByRole("button", { name: "Check the cost" }).click();
  await expect(suggest.getByRole("status")).toContainText("1 request to the AI");
  await suggest.getByRole("button", { name: "Start" }).click();
  const runs = suggest.getByRole("list", { name: "Recent runs" });
  await expect(runs).toContainText("Finished", { timeout: 120_000 }); // the job worker
  await expectNoSeriousA11yViolations(owner);

  const waiting = owner.getByRole("list", { name: "Links waiting for review" });
  await expect(waiting.getByRole("listitem").first()).toBeVisible({ timeout: 30_000 });
  const proposals = await waiting.getByRole("listitem").count();
  expect(proposals).toBeGreaterThanOrEqual(2);
  await waiting
    .getByRole("button", { name: /^Approve:/ })
    .first()
    .click();
  await expect(owner.getByText(/now comes before/)).toBeVisible();
  await expect(waiting.getByRole("listitem")).toHaveCount(proposals - 1);
  await waiting
    .getByRole("button", { name: /^Reject:/ })
    .first()
    .click();
  await expect(waiting.getByRole("listitem")).toHaveCount(Math.max(proposals - 2, 0));

  // --- Merge one concept into another, after a preview -------------------------------------
  await owner.goto("/admin/concepts");
  await owner.getByLabel("Subject").selectOption({ label: "Class 11 › Physics" });
  await row("Energy").getByRole("button", { name: "Links" }).click();
  const energy = owner.getByRole("region", { name: "Links of Energy" });
  await energy.getByRole("button", { name: "Merge into another concept…" }).click();
  await energy.getByLabel("Find the concept to keep").fill("Force");
  await energy.getByRole("button", { name: "Find" }).click();
  await energy.getByRole("button", { name: "Choose Force" }).click();
  await energy.getByRole("button", { name: "See what would change" }).click();
  const confirm = energy.getByRole("region", { name: "Merge Energy into Force?" });
  await expect(confirm).toContainText("There is no undo button.");
  await expect(confirm).toContainText("will point to");
  await confirm.getByRole("button", { name: "Merge" }).click();
  await expect(row("Energy")).toContainText("Merged into another concept");
  await expectNoSeriousA11yViolations(owner);
});
