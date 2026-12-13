import { createHmac } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";

import type { APIRequestContext, Page } from "@playwright/test";

// A platform admin passes a second factor on every sign-in (B-12, ADR-0027). The browser tests sign
// the one test admin in many times, and a 6-digit code works once per 30 seconds, so the first
// sign-in sets the authenticator up and keeps the recovery codes in a file; every later sign-in
// uses one up, and a new set is made when few are left. The file is written by a test run and is
// not committed (see .gitignore). Tests run one at a time (playwright.config.ts: workers 1), so
// the file needs no lock.

const STATE_FILE = path.resolve(__dirname, "../.second-factor.json");
const LOW = 3; // make a new set when this few are left

type State = { recoveryCodes: string[] };

function readState(): State | null {
  if (!existsSync(STATE_FILE)) return null;
  return JSON.parse(readFileSync(STATE_FILE, "utf-8")) as State;
}

function writeState(state: State): void {
  writeFileSync(STATE_FILE, JSON.stringify(state), { mode: 0o600 });
}

function base32Decode(text: string): Buffer {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const char of text.replace(/=+$/, "").toUpperCase()) {
    bits += alphabet.indexOf(char).toString(2).padStart(5, "0");
  }
  const bytes: number[] = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2));
  return Buffer.from(bytes);
}

/** The 6-digit code for a moment (RFC 6238: HMAC-SHA1, 30-second steps), as an app would show it. */
export function totpCode(secret: string, unixSeconds = Date.now() / 1000): string {
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(unixSeconds / 30)));
  const digest = createHmac("sha1", base32Decode(secret)).update(counter).digest();
  const offset = digest[digest.length - 1]! & 0x0f;
  const number = digest.readUInt32BE(offset) & 0x7fffffff;
  return String(number % 1_000_000).padStart(6, "0");
}

async function json<T>(response: Awaited<ReturnType<APIRequestContext["get"]>>): Promise<T> {
  if (!response.ok()) {
    throw new Error(
      `${response.url()} answered HTTP ${response.status()}: ${await response.text()}`,
    );
  }
  return (await response.json()) as T;
}

/**
 * Finish a platform admin's sign-in through the API: set the authenticator up the first time, use
 * a recovery code afterwards. Call it right after the password sign-in, with that response's CSRF
 * token. (The sign-in screen has its own tests.)
 */
export async function passSecondFactor(
  request: APIRequestContext,
  origin: string,
  csrf: string,
): Promise<void> {
  const headers = { Origin: origin, "X-CSRF-Token": csrf };
  const status = await json<{ enrolled: boolean }>(await request.get("/api/v1/auth/2fa"));
  if (!status.enrolled) {
    const started = await json<{ secret: string }>(
      await request.post("/api/v1/auth/2fa/enrol", { headers }),
    );
    const confirmed = await json<{ recovery_codes: string[] }>(
      await request.post("/api/v1/auth/2fa/confirm", {
        headers,
        data: { code: totpCode(started.secret) },
      }),
    );
    writeState({ recoveryCodes: confirmed.recovery_codes });
    return;
  }
  const state = readState();
  const code = state?.recoveryCodes.shift();
  if (!state || !code) {
    throw new Error(
      "The test admin has a second factor but no recovery codes are saved for it. Run" +
        " `qbank reset-platform-2fa --email <the test admin>` and try again (README).",
    );
  }
  const verified = await json<{ recovery_remaining: number }>(
    await request.post("/api/v1/auth/2fa/verify", { headers, data: { recovery_code: code } }),
  );
  if (verified.recovery_remaining <= LOW) {
    const fresh = await json<{ recovery_codes: string[] }>(
      await request.post("/api/v1/auth/2fa/recovery-codes", { headers }),
    );
    writeState({ recoveryCodes: fresh.recovery_codes });
  } else {
    writeState(state);
  }
}

/**
 * Finish the shared test admin's sign-in on the screen that asks for the second factor, with one
 * of the saved recovery codes (the authenticator was set up through the API by `passSecondFactor`;
 * the screens for setting it up have their own test, second-factor.spec.ts).
 */
export async function passSecondFactorOnScreen(page: Page): Promise<void> {
  await page.waitForURL(/\/second-factor$/);
  const state = readState();
  const code = state?.recoveryCodes.shift();
  if (!state || !code) {
    throw new Error(
      "No saved recovery code for the test admin: run a test that signs in by API first",
    );
  }
  await page.getByRole("button", { name: "Use a recovery code instead" }).click();
  await page.getByLabel("Recovery code").fill(code);
  await page.getByRole("button", { name: "Continue" }).click();
  writeState(state);
}
