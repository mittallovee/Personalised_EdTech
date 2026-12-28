import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations, readyContent, signedInOwner, unique } from "./helpers";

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
