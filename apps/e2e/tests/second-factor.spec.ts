import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers";
import { totpCode } from "./second-factor";

// M8 (B-12, ADR-0027, T74c): a platform admin sets up an authenticator app on the screen, signs in
// with its code, is held at the second step until then, and can use a recovery code once.
// It needs its own platform admin that has never set the factor up (E2E_2FA_ADMIN_EMAIL and
// E2E_2FA_ADMIN_PASSWORD, README), because the shared test admin is already set up by the other tests.

const second = {
  email: process.env.E2E_2FA_ADMIN_EMAIL ?? "second-admin@example.com",
  password: process.env.E2E_2FA_ADMIN_PASSWORD ?? "e2e-password-123",
};

test("a platform admin sets up the authenticator app, signs in with a code, and uses a recovery code once", async ({
  page,
}) => {
  async function signInWithPassword() {
    await page.goto("/login");
    await page.fill('input[name="email"]', second.email);
    await page.fill('input[name="password"]', second.password);
    await page.click('button[type="submit"]');
    await expect(page).toHaveURL(/\/second-factor$/);
  }

  // 1. The password alone gets nowhere: every other page sends the admin back to the second step.
  await signInWithPassword();
  await page.goto("/questions");
  await expect(page).toHaveURL(/\/second-factor$/);

  // 2. Set up the authenticator app on the screen.
  await page.getByRole("button", { name: "Set up the authenticator app" }).click();
  await expect(page.getByAltText("QR code for the authenticator app")).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  const secret = ((await page.getByLabel("Secret").textContent()) ?? "").replace(/\s+/g, "");
  expect(secret).toMatch(/^[A-Z2-7]{32}$/);

  // A wrong first code is refused and nothing is switched on.
  await page.getByLabel("6-digit code").fill("000000");
  await page.getByRole("button", { name: "Confirm and continue" }).click();
  await expect(page.locator('form [role="alert"]')).toContainText(/not right/i);

  const first = totpCode(secret);
  await page.getByLabel("6-digit code").fill(first);
  await page.getByRole("button", { name: "Confirm and continue" }).click();

  // 3. The ten recovery codes are shown once; going on needs "I saved them".
  const list = page.getByRole("list", { name: "Recovery codes" });
  await expect(list.getByRole("listitem")).toHaveCount(10);
  const codes = await list.getByRole("listitem").allTextContents();
  const carryOn = page.getByRole("button", { name: "Continue" });
  await expect(carryOn).toBeDisabled();
  await page.getByLabel("I have saved these codes somewhere safe.").check();
  await carryOn.click();
  await expect(page.getByRole("heading", { name: /^Welcome, / })).toBeVisible();

  // 4. Signing in again asks for a code. The one used a moment ago is refused; the next one works.
  await page.getByRole("button", { name: "Sign out" }).click();
  await signInWithPassword();
  await expect(page.getByLabel("6-digit code from your authenticator app")).toBeVisible();
  await expectNoSeriousA11yViolations(page);
  await page.getByLabel("6-digit code from your authenticator app").fill(first);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.locator('form [role="alert"]')).toContainText(/not right/i);
  await page
    .getByLabel("6-digit code from your authenticator app")
    .fill(totpCode(secret, Date.now() / 1000 + 30));
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: /^Welcome, / })).toBeVisible();

  // 5. A recovery code works once.
  await page.getByRole("button", { name: "Sign out" }).click();
  await signInWithPassword();
  await page.getByRole("button", { name: "Use a recovery code instead" }).click();
  await page.getByLabel("Recovery code").fill(codes[0]!);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.getByRole("heading", { name: /^Welcome, / })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await signInWithPassword();
  await page.getByRole("button", { name: "Use a recovery code instead" }).click();
  await page.getByLabel("Recovery code").fill(codes[0]!);
  await page.getByRole("button", { name: "Continue" }).click();
  await expect(page.locator('form [role="alert"]')).toContainText(/not right/i);
});
