import { expect, test } from "@playwright/test";

import {
  activate,
  expectNoSeriousA11yViolations,
  inviteByApi,
  openMenu,
  samplePdf,
  signedInOwner,
  unique,
} from "./helpers";

// M13 (13b, G-10): the Owner opens the read-only Storage screen. A new coaching shows nothing
// stored; after faculty upload a small PDF, the file is listed with its size. Faculty do not see
// the link, and the page itself refuses them. The exact numbers are checked in the API tests.

test("the Owner sees what is stored, and faculty do not see the Storage screen", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Storage ${unique()}`);
  const anitaLink = (await inviteByApi(context, baseURL!, "Anita Rao")).link;
  const owner = await context.newPage();
  await owner.goto("/");
  await openMenu(owner);
  await owner.getByRole("link", { name: "Storage", exact: true }).click();

  await expect(owner).toHaveURL(/\/admin\/storage$/);
  await expect(owner.getByRole("heading", { name: "Storage", level: 1 })).toBeVisible();
  const totals = owner.getByRole("region", { name: "Totals" });
  await expect(totals).toContainText("0 bytes");
  await expect(owner.getByText("No documents have been uploaded yet.")).toBeVisible();
  await expect(owner.getByText(/30 days/)).toBeVisible();
  await expectNoSeriousA11yViolations(owner);

  // Faculty upload a small paper.
  const anita = await activate(browser, anitaLink, "Anita Rao");
  await anita.goto("/uploads");
  await anita.getByLabel("Choose files to upload").setInputFiles({
    name: "storage-check.pdf",
    mimeType: "application/pdf",
    buffer: samplePdf(["What is 2 plus 3?"]),
  });
  await expect(anita.getByRole("region", { name: "Your documents" })).toContainText(
    "storage-check.pdf",
  );

  // The Owner reloads: the file is listed with who sent it and no questions made yet.
  await owner.reload();
  const files = owner.getByRole("region", { name: "Uploaded originals" });
  const row = files.getByRole("row", { name: /storage-check\.pdf/ });
  await expect(row).toContainText("Anita Rao");
  await expect(row).toContainText("None yet");
  await expect(totals).toContainText("1 file");
  await expectNoSeriousA11yViolations(owner);

  // Faculty have no Storage link, and the page says so in words if they open it by address.
  await openMenu(anita);
  await expect(anita.getByRole("link", { name: "Storage", exact: true })).toHaveCount(0);
  await anita.goto("/admin/storage");
  await expect(anita.locator('main [role="alert"]')).toContainText("Only the Owner and admins");
});
