import { readFile } from "node:fs/promises";
import { expect, test } from "@playwright/test";
import { csrfOf, finishedQuestion, signedInOwner, unique } from "./helpers";

test("a faculty paper uses published bank content and prints without its solution", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Paper ${unique()}`);
  const id = await finishedQuestion(context, baseURL!);
  const url = `/api/v1/questions/${id}`;
  const origin = { Origin: baseURL!, "X-CSRF-Token": await csrfOf(context) };
  let question = await (await context.request.get(url)).json();
  const content = {
    ...question.content,
    solution: [{ kind: "paragraph", text: "Worked solution: answer marker." }],
  };
  const modified = await context.request.put(`${url}/working-revision`, {
    headers: { ...origin, "If-Match": `"rev-${question.revision}"` },
    data: { content },
  });
  expect(modified.status(), await modified.text()).toBe(200);
  question = await modified.json();
  for (const step of ["submit", "pass-qc", "approve", "publish"]) {
    const response = await context.request.post(`${url}/${step}`, {
      headers: {
        ...origin,
        "If-Match": step === "submit" ? `"rev-${question.revision}"` : question.flow_etag,
      },
    });
    expect(response.status(), await response.text()).toBe(200);
    question = await response.json();
  }

  const page = await context.newPage();
  await page.goto("/test-papers");
  await page.getByLabel("New paper title").fill("Physics mock");
  await page.getByRole("button", { name: "Create paper" }).click();
  await page.getByLabel("Expected question count").fill("1");
  await expect(page.getByText("1 matching questions")).toBeVisible();
  await page
    .getByRole("combobox", { name: "Subject", exact: true })
    .selectOption({ label: "Physics" });
  await page
    .getByRole("combobox", { name: "Chapter", exact: true })
    .selectOption({ label: "Kinematics" });
  await page
    .getByRole("combobox", { name: "Topic", exact: true })
    .selectOption({ label: "Motion in a line" });
  await page
    .getByRole("combobox", { name: "Concept", exact: true })
    .selectOption({ label: "Velocity" });
  await expect(page.getByText("1 matching questions")).toBeVisible();
  await page.getByLabel("Previous-year questions only").check();
  await expect(page.getByText("0 matching questions")).toBeVisible();
  await page.getByLabel("Previous-year questions only").uncheck();
  await expect(page.getByText("1 matching questions")).toBeVisible();
  await page.getByLabel("Selection seed").fill("physics-smoke");
  await page.getByLabel("Previous-year questions only").check();
  await page.getByRole("button", { name: "Auto-fill from the bank" }).click();
  await expect(page.getByText(/short by 1 question.*No picks changed/)).toBeVisible();
  await page.getByLabel("Previous-year questions only").uncheck();
  await page.getByRole("button", { name: "Auto-fill from the bank" }).click();
  await expect(page.getByText(/Auto-fill found 1 question/)).toBeVisible();
  await page.getByText("Difficulty quotas (optional)").click();
  await page.getByLabel("Level 3 count").fill("1");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved.")).toBeVisible();
  await page.getByRole("button", { name: "Publish saved draft" }).click();
  await expect(page.getByText(/does not match its difficulty quotas/)).toBeVisible();
  await page.getByLabel("Level 3 count").fill("");
  await page.getByLabel("Level 4 count").fill("1");
  await page.getByRole("button", { name: "Save draft" }).click();
  await expect(page.getByText("Draft saved.")).toBeVisible();
  await page.getByRole("button", { name: "Publish saved draft" }).click();
  await page.getByRole("link", { name: "Open version 1 for printing" }).click();
  await expect(page.getByRole("heading", { name: "Physics mock" })).toBeVisible();
  await expect(page.getByText("Worked solution: answer marker.")).toHaveCount(0);
  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download Word (.docx)" }).click();
  const word = await download;
  expect(word.suggestedFilename()).toBe("paper-v1-student.docx");
  expect((await readFile(await word.path())).subarray(0, 4)).toEqual(
    Buffer.from([0x50, 0x4b, 0x03, 0x04]),
  );
  await page.getByLabel("Print layout").selectOption("worked");
  await expect(page.getByText("Worked solution: answer marker.")).toBeVisible();
});
