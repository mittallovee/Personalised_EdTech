import { expect, test } from "@playwright/test";

import {
  expectNoSeriousA11yViolations,
  publishedQuestions,
  readyContent,
  signedInOwner,
  unique,
} from "./helpers";

// M15 15b (J-01): the test paper creator in a real browser. A new coaching has a syllabus but no
// published question yet, so the preview says, place by place, what the bank cannot fill.

test("the paper creator takes a pattern, a subject and its chapters, and says what is short", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Paper ${unique()}`);
  await readyContent(context, baseURL!); // Class 11 › Physics › Kinematics
  const page = await context.newPage();

  await page.goto("/tests/paper");
  await expect(page.getByRole("heading", { name: "Make a test paper" })).toBeVisible();
  await expect(page.getByLabel("Exam pattern")).toHaveValue("MAIN-2025");
  await expect(page.getByText("25 questions in each subject.")).toBeVisible();
  await expect(page.getByText(/please check it/)).toHaveCount(0);
  // JEE Main 2021 took no marks off a wrong integer answer (NTA's bulletin), and says so.
  await page.getByLabel("Exam pattern").selectOption("MAIN-2021");
  await expect(page.getByText(/In 2021 a wrong integer answer lost no marks/)).toBeVisible();
  await page.getByLabel("Exam pattern").selectOption("MAIN-2025");
  await expect(page.getByText("25 questions in each subject.")).toBeVisible();

  // Changing a row makes the pattern custom.
  await page.getByLabel("Section 2 how many").fill("3");
  await expect(page.getByLabel("Exam pattern")).toHaveValue("CUSTOM");
  await expect(page.getByText("23 questions in each subject.")).toBeVisible();

  await page.getByRole("checkbox", { name: "Physics" }).check();
  const physics = page.getByRole("group", { name: "Physics" });
  await physics.getByRole("checkbox", { name: /Full syllabus/ }).uncheck();
  await physics.getByRole("checkbox", { name: "Kinematics" }).check();
  await physics.getByLabel("Questions from Kinematics").fill("30");
  await expect(physics.getByText("The numbers are 7 more than the subject's 23.")).toBeVisible();
  await physics.getByLabel("Questions from Kinematics").fill("");
  await expect(physics.getByText(/23 questions still to be placed/)).toBeVisible();

  await page.getByRole("button", { name: "Preview" }).click();
  const short = page.getByRole("status").filter({ hasText: "could not fill every place" });
  await expect(short).toBeVisible();
  await expect(
    short.getByText(/Physics, Kinematics: \d+ \w+ single correct questions? short/).first(),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Save paper \(0 questions\)/ })).toBeDisabled();
  await expectNoSeriousA11yViolations(page);

  // M15: a preview belongs to the choices it was made from.
  await page.getByLabel("Section 2 how many").fill("4");
  await expect(page.getByText("You changed the choices after this preview")).toBeVisible();

  // Full syllabus unticked and no chapter ticked is not the whole syllabus.
  await physics.getByRole("checkbox", { name: "Kinematics" }).uncheck();
  await page.getByRole("button", { name: "Preview" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "at least one chapter" })).toBeVisible();
  await context.close();
});

// J-01 end to end: with published questions in the bank, a paper is drawn, one question is
// swapped, the paper is saved, and its print page and Word file come back with the answer key.

test("a paper is drawn from published questions, a question is swapped, and it downloads", async ({
  browser,
  baseURL,
}) => {
  test.setTimeout(90_000); // four questions are published through the API first
  const { context } = await signedInOwner(browser, baseURL!, `Paper Made ${unique()}`);
  const content = await readyContent(context, baseURL!);
  const stems = [
    "A car speeds up from rest at 2 m/s² for 5 s. How far does it go?",
    "A stone is dropped from a 20 m tower. How long does it fall?",
    "A cyclist moves at 6 m/s for 10 s. How far does the cyclist go?",
    "A ball is thrown up at 10 m/s. How high does it rise?",
  ];
  const codes = await publishedQuestions(context, baseURL!, content, stems);
  const page = await context.newPage();
  await page.goto("/tests/paper");
  await expect(page.getByRole("heading", { name: "Make a test paper" })).toBeVisible();

  // Three single correct questions and no integer section.
  const pattern = page.getByRole("region", { name: "Pattern" });
  await page.getByLabel("Section 1 how many").fill("3");
  await pattern.getByRole("button", { name: "Remove" }).last().click();
  await expect(page.getByText("3 questions in each subject.")).toBeVisible();
  await page.getByRole("checkbox", { name: "Physics" }).check();
  // The label holds the select, so its text includes the options: look inside the section.
  await page
    .getByRole("region", { name: "Difficulty and sources" })
    .getByLabel(/^Difficulty/)
    .selectOption("ANY");

  await page.getByRole("button", { name: "Preview" }).click();
  const preview = page.getByRole("region", { name: "Preview" });
  await expect(preview.getByRole("listitem")).toHaveCount(3);
  await expect(preview.getByText("could not fill every place")).toHaveCount(0);
  const drawn = async () =>
    (await preview.getByRole("link").allTextContents()).filter((c) => codes.includes(c));
  const before = await drawn();
  expect(before).toHaveLength(3);
  const spare = codes.find((c) => !before.includes(c))!;
  await expectNoSeriousA11yViolations(page);

  // Each question can be read on this screen before it is kept or swapped.
  const textOf = (code: string) => preview.getByText(stems[codes.indexOf(code)]!);
  await preview.getByRole("button", { name: "Show all questions" }).click();
  for (const code of before) await expect(textOf(code)).toBeVisible();
  await expectNoSeriousA11yViolations(page);

  // Swap gives the one question the paper does not have yet, open as the old one was.
  await preview.getByRole("button", { name: "Swap" }).first().click();
  await expect(preview.getByRole("link", { name: spare })).toBeVisible();
  await expect(preview.getByRole("link", { name: before[0]! })).toHaveCount(0);
  await expect(textOf(spare)).toBeVisible();
  await expect(textOf(before[0]!)).toHaveCount(0);
  await preview.getByRole("button", { name: "Hide all questions" }).click();
  await expect(textOf(spare)).toHaveCount(0);

  await preview.getByLabel("Paper name").fill("Kinematics practice");
  await preview.getByRole("button", { name: "Save paper (3 questions)" }).click();
  const saved = preview.getByRole("status").filter({ hasText: "Saved." });
  await expect(saved).toBeVisible();

  // The paper with its key, the solutions booklet and the Word file.
  const links = saved.getByRole("link");
  const print = await links.filter({ hasText: "Print or PDF" }).first().getAttribute("href");
  const paper = await context.request.get(print!);
  expect(paper.status()).toBe(200);
  const html = await paper.text();
  expect(html).toContain("Answer key");
  // The swapped-in question is printed; the swapped-out one is not.
  expect(html).toContain(stems[codes.indexOf(spare)]!.slice(0, 25));
  expect(html).not.toContain(stems[codes.indexOf(before[0]!)]!.slice(0, 25));
  const word = await links.filter({ hasText: "Word" }).first().getAttribute("href");
  const file = await context.request.get(word!);
  expect(file.status()).toBe(200);
  expect(file.headers()["content-type"]).toContain("wordprocessingml");
  expect((await file.body()).subarray(0, 2).toString()).toBe("PK"); // a .docx is a zip
  await context.close();
});
