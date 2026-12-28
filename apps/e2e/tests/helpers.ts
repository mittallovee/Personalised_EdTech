import { readFileSync } from "node:fs";
import path from "node:path";

import AxeBuilder from "@axe-core/playwright";
import {
  expect,
  type APIRequestContext,
  type Browser,
  type BrowserContext,
  type Page,
} from "@playwright/test";

import { passSecondFactor } from "./second-factor";

/** The platform admin the tests sign in as (created with `qbank create-platform-admin`). */
export const admin = {
  email: process.env.E2E_ADMIN_EMAIL ?? "owner@example.com",
  password: process.env.E2E_ADMIN_PASSWORD ?? "e2e-password-123",
};

/** A value that is different on every run, so tests never collide with older data. */
export function unique(): string {
  return `${Date.now()}-${Math.floor(Math.random() * 1000)}`;
}

/**
 * Create a coaching through the API as the platform admin (the console screens come later in M2)
 * and return its Owner's activation token. Same-origin requests, as the web app sends them.
 */
export async function createCoaching(
  request: APIRequestContext,
  baseURL: string,
  displayName: string,
): Promise<{ token: string; ownerName: string }> {
  const origin = { Origin: baseURL };
  const login = await request.post("/api/v1/auth/login", {
    headers: origin,
    data: admin,
  });
  if (!login.ok()) throw new Error(`admin sign-in failed: HTTP ${login.status()}`);
  const { csrf_token: csrf } = (await login.json()) as { csrf_token: string };
  await passSecondFactor(request, baseURL, csrf);

  const ownerName = "Priya Sharma";
  const created = await request.post("/api/v1/platform/organizations", {
    headers: { ...origin, "X-CSRF-Token": csrf },
    data: {
      display_name: displayName,
      timezone: "Asia/Kolkata",
      owner: {
        email: `priya-${unique()}@example.com`,
        display_name: ownerName,
      },
    },
  });
  if (created.status() !== 201) {
    throw new Error(`creating the coaching failed: HTTP ${created.status()}`);
  }
  const body = (await created.json()) as { activation: { token: string } };
  return { token: body.activation.token, ownerName };
}

/** Fill in the activation page and save. */
export async function setPassword(page: Page, password: string, repeat = password): Promise<void> {
  await page.fill('input[name="password"]', password);
  await page.fill('input[name="repeat"]', repeat);
  await page.click('button[type="submit"]');
}

/**
 * A new coaching whose Owner has already activated (through the API, to keep the test short;
 * activation.spec.ts covers the screen). Returns a browser context signed in as the Owner.
 */
export async function signedInOwner(
  browser: Browser,
  baseURL: string,
  displayName: string,
): Promise<{ context: BrowserContext; ownerName: string }> {
  const adminContext = await browser.newContext();
  const { token, ownerName } = await createCoaching(adminContext.request, baseURL, displayName);
  await adminContext.close();
  const context = await browser.newContext();
  const redeemed = await context.request.post("/api/v1/auth/links/redeem", {
    headers: { Origin: baseURL },
    data: { token, password: "an owner passphrase" },
  });
  if (!redeemed.ok()) throw new Error(`activating the Owner failed: HTTP ${redeemed.status()}`);
  return { context, ownerName };
}

/** Invite someone on the Users & grants screen; returns the activation link shown once. */
export async function invite(
  page: Page,
  name: string,
  email: string,
  role: "FACULTY" | "ADMIN" = "FACULTY",
): Promise<string> {
  await page.fill('input[name="display_name"]', name);
  await page.fill('input[name="email"]', email);
  await page.selectOption('select[name="role"]', role);
  await page.getByRole("button", { name: "Invite and make link" }).click();
  const notice = page.getByRole("status", { name: `Activation link for ${name}` });
  await expect(notice).toBeVisible();
  const link = await notice.getByLabel("Link").inputValue();
  expect(link).toContain("/activate#");
  return link;
}

/** One person's card in the Members list, found by their email or name. */
export function person(page: Page, text: string) {
  return page
    .getByRole("list", { name: "Members" })
    .getByRole("listitem")
    .filter({ hasText: text });
}

/** Open an activation link in a browser of its own and set a password; returns that browser's page. */
export async function activate(browser: Browser, link: string, name: string): Promise<Page> {
  const page = await (await browser.newContext()).newPage();
  await page.goto(link);
  await setPassword(page, "a long enough passphrase");
  await expect(page.getByRole("heading", { name: `Welcome, ${name}` })).toBeVisible();
  return page;
}

/** The CSRF token the API gave this browser at sign-in (changes must send it back). */
export async function csrfOf(context: BrowserContext): Promise<string> {
  const cookie = (await context.cookies()).find((c) => c.name === "qb_csrf");
  if (!cookie) throw new Error("not signed in: no CSRF cookie");
  return decodeURIComponent(cookie.value);
}

/** A browser signed in as the platform admin, through the API (sign-in has its own tests). */
export async function platformAdminContext(
  browser: Browser,
  baseURL: string,
): Promise<BrowserContext> {
  const context = await browser.newContext();
  const login = await context.request.post("/api/v1/auth/login", {
    headers: { Origin: baseURL },
    data: admin,
  });
  if (!login.ok()) throw new Error(`admin sign-in failed: HTTP ${login.status()}`);
  const { csrf_token: csrf } = (await login.json()) as { csrf_token: string };
  await passSecondFactor(context.request, baseURL, csrf);
  return context;
}

/** The platform admin acting inside a coaching (A-06), through the API. */
export async function actingPlatformAdmin(
  browser: Browser,
  baseURL: string,
  organizationId: string,
): Promise<BrowserContext> {
  const context = await platformAdminContext(browser, baseURL);
  const acted = await context.request.post("/api/v1/platform/acting-organization", {
    headers: { Origin: baseURL, "X-CSRF-Token": await csrfOf(context) },
    data: { organization_id: organizationId },
  });
  if (acted.status() !== 204) throw new Error(`acting in the coaching failed: ${acted.status()}`);
  return context;
}

/** One coaching's card on the Coachings screen, found by its name. */
export function coaching(page: Page, name: string) {
  return page
    .getByRole("list", { name: "Coachings" })
    .getByRole("listitem")
    .filter({ hasText: name });
}

/**
 * Fails the test when the page on screen has a serious or critical accessibility problem (K-09),
 * such as a form field without a label or text too faint to read. axe is a free checker that
 * looks for the problems a machine can find; it does not replace trying the screen with a keyboard.
 */
export async function expectNoSeriousA11yViolations(page: Page): Promise<void> {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  const serious = violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(
    serious.map(
      (v) => `${v.id}: ${v.help} at ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`,
    ),
    "serious accessibility violations",
  ).toEqual([]);
}

// ---- M4: a question ready for review ------------------------------------------------------

type Content = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any

const READY = (
  JSON.parse(
    readFileSync(
      path.resolve(__dirname, "../../../services/api/tests/fixtures/spec_v1_questions.json"),
      "utf-8",
    ),
  ) as Record<string, { ready: Content }>
).SCQ!.ready;

/**
 * The content of a finished single-correct question with real labels: a fresh syllabus branch is
 * made through the API, so call it once per coaching. The Owner makes the labels; anyone in the
 * coaching can start a question with this content (labels are readable by every member).
 */
export async function readyContent(context: BrowserContext, origin: string): Promise<Content> {
  const headers = { Origin: origin, "X-CSRF-Token": await csrfOf(context) };
  const id = async (url: string, data: object) => {
    const res = await context.request.post(url, { headers, data });
    expect(res.status(), url).toBe(201);
    return ((await res.json()) as { id: string }).id;
  };
  const node = (kind: string, parent_id: string | null, name: string) =>
    id("/api/v1/taxonomy/nodes", { kind, parent_id, name, sort_order: 1 });
  const klass = await node("CLASS", null, "Class 11");
  const subject = await node("SUBJECT", klass, "Physics");
  const chapter = await node("CHAPTER", subject, "Kinematics");
  const topic = await node("TOPIC", chapter, "Motion in a line");
  const concept = await id("/api/v1/taxonomy/concepts", {
    subject_id: subject,
    name: "Velocity",
    aliases: [],
  });
  const content = structuredClone(READY);
  Object.assign(content.metadata, {
    class_id: klass,
    subject_id: subject,
    chapter_id: chapter,
    topic_id: topic,
    primary_concept_id: concept,
  });
  return content;
}

/** A finished single-correct question with real labels, started through the API; returns its
 * id. The labels are a fresh syllabus branch, so call it once per coaching. */
export async function finishedQuestion(context: BrowserContext, origin: string): Promise<string> {
  const content = await readyContent(context, origin);
  const res = await context.request.post("/api/v1/questions", {
    headers: { Origin: origin, "X-CSRF-Token": await csrfOf(context) },
    data: { content },
  });
  expect(res.status()).toBe(201);
  return ((await res.json()) as { id: string }).id;
}

/**
 * Publish questions with ``content``'s labels, one per stem, through the API as the Owner (who,
 * in a new coaching, may take every step); returns their codes in order.
 */
export async function publishedQuestions(
  context: BrowserContext,
  origin: string,
  content: Content,
  stems: string[],
): Promise<string[]> {
  const headers = { Origin: origin, "X-CSRF-Token": await csrfOf(context) };
  const codes: string[] = [];
  for (const text of stems) {
    const data = { content: { ...content, stem: [{ kind: "paragraph", text }] } };
    const made = await context.request.post("/api/v1/questions", { headers, data });
    expect(made.status()).toBe(201);
    const { id, code, revision } = (await made.json()) as {
      id: string;
      code: string;
      revision: number;
    };
    let ifMatch = `"rev-${revision}"`;
    for (const step of ["submit", "pass-qc", "approve", "publish"]) {
      const res = await context.request.post(`/api/v1/questions/${id}/${step}`, {
        headers: { ...headers, "If-Match": ifMatch },
      });
      expect(res.status(), `${step} ${code}`).toBe(200);
      ifMatch = ((await res.json()) as { flow_etag: string }).flow_etag;
    }
    codes.push(code);
  }
  return codes;
}

/** Invite someone through the API; returns what the tests need to change or activate them. */
export async function inviteByApi(
  context: BrowserContext,
  baseURL: string,
  name: string,
  role: "FACULTY" | "ADMIN" = "FACULTY",
) {
  const response = await context.request.post("/api/v1/members/invitations", {
    headers: { Origin: baseURL, "X-CSRF-Token": await csrfOf(context) },
    data: { email: `${role.toLowerCase()}-${unique()}@example.com`, display_name: name, role },
  });
  expect(response.status()).toBe(201);
  const body = await response.json();
  return {
    membershipId: body.member.membership_id as string,
    revision: body.member.revision as number,
    link: `${baseURL}/activate#${body.activation.token as string}`,
  };
}

// ---- M6 and M9: uploads read by the demo AI provider ------------------------------------------

export const FAKE_KEY = "demo-key-" + "b".repeat(16) + "wXyZ"; // plainly fake

/** A PDF made by hand (pdfium reads it): one page for each entry, each with one line of text or several. */
export function samplePdf(pages: (string | string[])[]): Buffer {
  const objects: string[] = [];
  const add = (body: string) => objects.push(body) && objects.length;
  add("<< /Type /Catalog /Pages 2 0 R >>");
  add(
    `<< /Type /Pages /Kids [${pages.map((_, i) => `${4 + 2 * i} 0 R`).join(" ")}] /Count ${pages.length} >>`,
  );
  add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>");
  for (const page of pages) {
    const lines = Array.isArray(page) ? page : [page];
    const stream = `BT /F1 12 Tf 20 170 Td 16 TL ${lines.map((line) => `(${line}) Tj T*`).join(" ")} ET`;
    add(
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Resources << /Font << /F1 3 0 R >> >> /Contents ${objects.length + 2} 0 R >>`,
    );
    add(`<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`);
  }
  let out = "%PDF-1.4\n";
  const offsets: number[] = [];
  objects.forEach((body, i) => {
    offsets.push(out.length);
    out += `${i + 1} 0 obj\n${body}\nendobj\n`;
  });
  const start = out.length;
  out += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (const offset of offsets) out += `${String(offset).padStart(10, "0")} 00000 n \n`;
  out += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF\n`;
  return Buffer.from(out, "latin1");
}

export async function chooseReadingModel(page: Page) {
  await page.goto("/admin/ai");
  const openai = page.getByRole("form", { name: "OpenAI key" });
  await openai.getByLabel("Key").fill(FAKE_KEY);
  await openai.getByRole("button", { name: "Save key" }).click();
  await expect(page.getByText("Stored, ending wXyZ")).toBeVisible();
  const models = page.getByRole("region", { name: "Models" });
  await models
    .locator("div")
    .filter({ has: page.getByRole("heading", { name: "OpenAI", level: 3 }) })
    .first()
    .getByRole("button", { name: "Refresh the list" })
    .click();
  await expect(models.getByText("Demo large").first()).toBeVisible({ timeout: 30_000 });
  await models.getByLabel("Offer Demo large").click(); // it flips once the server has saved it
  await expect(models.getByLabel("Offer Demo large")).toBeChecked();
  const reading = page.getByRole("form", { name: "Reading documents" });
  await reading.getByLabel("Model").selectOption({ label: "Demo large (OPENAI)" });
  await reading.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Documents are read with this model from now on.")).toBeVisible();
}

/** Opens every group of the side bar, so a link that is only folded away is not taken for absent. */
export async function openMenu(page: Page): Promise<void> {
  const menu = page.getByRole("navigation", { name: "Modules" });
  await expect(menu).toBeVisible();
  const closed = menu.locator("details:not([open]) > summary");
  while ((await closed.count()) > 0) await closed.first().click();
}
