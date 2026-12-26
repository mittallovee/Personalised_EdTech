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

// M13 13d (G-10, M13-D4): with deletion switched on, the Owner deletes an original for good. The
// warning lists what goes and what stays and says that backups keep the file; the button waits
// for the file's name typed out. CI switches the flag on; the deletion itself is tested in the API.
test("the Owner deletes an original for good after typing its name", async ({
  browser,
  baseURL,
}) => {
  const { context } = await signedInOwner(browser, baseURL!, `Purge ${unique()}`);
  const page = await context.newPage();
  await page.goto("/uploads");
  await page.getByLabel("Choose files to upload").setInputFiles({
    name: "delete-me.pdf",
    mimeType: "application/pdf",
    buffer: samplePdf(["What is 4 plus 4?"]),
  });
  const documents = page.getByRole("region", { name: "Your documents" });
  await expect(documents).toContainText("Pages ready", { timeout: 90_000 });

  await page.goto("/admin/storage");
  const row = page.getByRole("row", { name: /delete-me\.pdf/ });
  await row.getByRole("button", { name: "Delete…" }).click();
  const dialog = page.getByRole("dialog", { name: /delete-me\.pdf/ });
  await expect(dialog).toContainText("The original file and every stored copy of it");
  await expect(dialog).toContainText("Backups keep this file until they expire, up to 6 months.");
  const button = dialog.getByRole("button", { name: "Delete for good" });
  await dialog.getByLabel("Type the file's name to confirm").fill("delete-me");
  await expect(button).toBeDisabled();
  await dialog.getByLabel("Type the file's name to confirm").fill("delete-me.pdf");
  await expect(button).toBeEnabled();
  await expectNoSeriousA11yViolations(page);
  await button.click();
  await expect(
    page.getByRole("status").filter({ hasText: /Deleting "delete-me\.pdf" has started/ }),
  ).toBeVisible();

  // The background job removes it; the list no longer shows it.
  await expect
    .poll(
      async () => {
        await page.reload();
        return page.getByRole("row", { name: /delete-me\.pdf/ }).count();
      },
      { timeout: 60_000, intervals: [2_000] },
    )
    .toBe(0);
  await context.close();
});
