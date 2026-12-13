import { expect, test } from "@playwright/test";

import {
  activate,
  chooseReadingModel,
  expectNoSeriousA11yViolations,
  inviteByApi,
  samplePdf,
  signedInOwner,
  unique,
} from "./helpers";

// M9 journey (design note T82), against a stack with both workers running and the demo AI provider
// answering (AI_DEMO_PROVIDER=true). Faculty uploads a made-up paper and its answer key as separate
// files; they are read, grouped by the title on their pages, and the questions are matched to the
// key's lines. The faculty previews and fills in the key's answers, sees the key beside a question
// on the review screen, and corrects the grouping by moving the key out of the paper's group.
// Nothing here calls a real provider, and no real coaching content is used.

const TITLE = "Demo Mock Test";

test("a paper and its answer key are grouped, matched, used and corrected", async ({
  browser,
  baseURL,
}) => {
  test.setTimeout(300_000);
  const { context: ownerContext } = await signedInOwner(browser, baseURL!, `M9 ${unique()}`);
  const link = (await inviteByApi(ownerContext, baseURL!, "Anita Rao")).link;
  await chooseReadingModel(await ownerContext.newPage());
  const anita = await activate(browser, link, "Anita Rao");

  // --- Two files: the paper, and its key ----------------------------------------------------------
  await anita.goto("/uploads");
  const upload = anita.getByLabel("Choose files to upload");
  await upload.setInputFiles({
    name: "mock-paper.pdf",
    mimeType: "application/pdf",
    buffer: samplePdf([[`Title: ${TITLE}`, "1. What is 2 plus 3?", "2. A ball falls for 2 s."]]),
  });
  await upload.setInputFiles({
    name: "mock-key.pdf",
    mimeType: "application/pdf",
    buffer: samplePdf([["Answer key", `Title: ${TITLE}`, "1. B", "2. C"]]),
  });
  const documents = anita.getByRole("region", { name: "Your documents" });
  await expect(documents.getByText("Pages ready")).toHaveCount(2, { timeout: 120_000 });

  // --- Read both, one after the other ---------------------------------------------------------------
  for (const name of ["mock-paper.pdf", "mock-key.pdf"]) {
    await documents.getByRole("link", { name }).click();
    await anita.getByRole("button", { name: "Read the questions" }).click();
    await expect(anita.getByRole("region", { name: "Questions found" })).toContainText(
      name === "mock-paper.pdf" ? "2 found" : "None yet",
      { timeout: 120_000 },
    );
    await expect(anita.getByText("Last reading: 1 of 1 pages")).toBeVisible({ timeout: 120_000 });
    await anita.goto("/uploads");
  }

  // --- They are one paper, with roles and a summary ---------------------------------------------------
  const papers = anita.getByRole("region", { name: "Papers and their answer keys" });
  await expect(papers).toContainText(TITLE, { timeout: 60_000 });
  await expect(papers).toContainText("Questions: mock-paper.pdf");
  await expect(papers).toContainText("Answer key: mock-key.pdf");
  await expect(papers).toContainText("2 of 2 questions matched");
  await expectNoSeriousA11yViolations(anita);

  // --- Use the key: a preview first, then fill in -----------------------------------------------------
  await anita
    .getByRole("region", { name: "Your documents" })
    .getByRole("link", { name: "mock-paper.pdf" })
    .click();
  const group = anita.getByRole("region", { name: "Paper, answer key and solutions" });
  await expect(group).toContainText(TITLE);
  await expect(group).toContainText("Placed by the AI");
  await expectNoSeriousA11yViolations(anita);
  await group.getByRole("button", { name: /^Preview: use the key/ }).click();
  await expect(group.getByRole("status").first()).toContainText(
    "would be filled in for 2 questions",
  );
  await group.getByRole("button", { name: "Fill in 2 answers" }).click();
  await expect(group.getByRole("status")).toContainText("was filled in for 2 questions");

  // --- Review: the key is beside the question ---------------------------------------------------------
  await anita.getByRole("link", { name: "Review the questions" }).click();
  const key = anita.getByRole("region", { name: "Answer key" });
  await expect(key).toContainText("Printed as number 1");
  await expect(key).toContainText("Matches a line of the answer key");
  await expect(key).toContainText("The key says: B");
  await expect(key).toContainText("From mock-key.pdf, page 1");
  await expectNoSeriousA11yViolations(anita);

  // --- Correct the grouping: the key is not this paper's ----------------------------------------------
  await anita.goto("/uploads");
  await anita
    .getByRole("region", { name: "Your documents" })
    .getByRole("link", { name: "mock-key.pdf" })
    .click();
  await anita.getByRole("button", { name: "Move this file…" }).click();
  const form = anita.getByRole("form", { name: "Move this file" });
  await form.locator('select[name="group"]').selectOption({ label: "A new group for this file" });
  await form.getByLabel("Name of the new group (if new)").fill("Key to check later");
  await form.locator('select[name="role"]').selectOption({ label: "Answer key" });
  await form.getByRole("button", { name: "Move" }).click();
  const moved = anita.getByRole("region", { name: "Paper, answer key and solutions" });
  await expect(moved).toContainText("Key to check later");
  await expect(moved).toContainText("Placed by a person");

  await anita.goto("/uploads");
  const after = anita.getByRole("region", { name: "Papers and their answer keys" });
  await expect(after).toContainText("Key to check later");
  await expect(after).toContainText(TITLE);
  await expect(after).toContainText("0 of 2 questions matched");
});
