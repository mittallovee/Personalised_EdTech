import { expect, test } from "@playwright/test";

import { openMenu, platformAdminContext, signedInOwner, unique } from "./helpers";

// M13 13g and M14 14h (A-08, M13-D6): a one-time dataset copy, with the switch dataset_copy on.
// The platform admin asks; the source's Owner sees what would go and approves; the receiving
// Owner, who never sees the source's name, accepts; the copy runs in the background. The copy's
// contents are checked in the API tests; here the two coachings have nothing published yet.

test("a copy is asked for, approved by the source's Owner and accepted by the receiving Owner", async ({
  browser,
  baseURL,
}) => {
  const from = `Copy From ${unique()}`;
  const into = `Copy Into ${unique()}`;
  const source = await signedInOwner(browser, baseURL!, from);
  const target = await signedInOwner(browser, baseURL!, into);

  const staff = await (await platformAdminContext(browser, baseURL!)).newPage();
  await staff.goto("/admin/dataset-copies");
  await expect(staff.getByRole("heading", { name: "Dataset copies", level: 1 })).toBeVisible();
  const form = staff.getByRole("form", { name: "Ask for a copy" });
  await form.getByLabel("Copy from", { exact: true }).selectOption({ label: from });
  await form.getByLabel("Into", { exact: true }).selectOption({ label: into });
  await form.getByLabel("Copy the solutions too").uncheck();
  await expect(form).toContainText("This copy takes: without solutions");
  await form.getByRole("button", { name: "Ask for a copy" }).click();
  await expect(staff.getByRole("status")).toHaveText("Asked. The source's Owner approves next.");
  await expect(staff.getByRole("article", { name: `${from} → ${into}` })).toBeVisible();

  const giver = await source.context.newPage();
  await giver.goto("/");
  await openMenu(giver);
  await giver.getByRole("link", { name: "Dataset copies", exact: true }).click();
  const offer = giver.getByRole("article", { name: `Copy your published dataset into ${into}` });
  await expect(offer).toContainText("0 published questions");
  await expect(offer).toContainText("People, their accounts and their names");
  await offer.getByRole("button", { name: "Approve the copy" }).click();
  await expect(giver.getByRole("status")).toHaveText(
    "Approved. The receiving coaching's Owner now decides.",
  );

  const taker = await target.context.newPage();
  await taker.goto("/admin/dataset-copies");
  const offered = taker.getByRole("article", { name: "A copied dataset offered to your coaching" });
  await expect(offered).toContainText("Takes: without solutions");
  await expect(offered).not.toContainText(from); // the source is never named to the receiver
  await offered.getByRole("button", { name: "Accept into my coaching" }).click();
  await expect(taker.getByRole("status")).toContainText("Accepted.");

  await expect(async () => {
    await taker.reload();
    await expect(offered).toContainText("0 questions copied as drafts.", { timeout: 2_000 });
  }).toPass({ timeout: 60_000 });
});
