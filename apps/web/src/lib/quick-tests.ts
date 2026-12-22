import type { components, ErrorResponse } from "@qbank/api-client";

/** The quick test builder (M14 14i). The API draws and prints; this only builds the request. */

export type BuildBody = components["schemas"]["BuildIn"];
export type Drawn = components["schemas"]["DrawOut"];
export type SavedTest = components["schemas"]["TestOut"];
export type TestRow = components["schemas"]["TestRow"];

export const TYPES: { key: string; label: string }[] = [
  { key: "SCQ", label: "Single correct" },
  { key: "MULTI_CORRECT", label: "Multiple correct" },
  { key: "INTEGER", label: "Integer" },
  { key: "NUMERICAL", label: "Numerical" },
  { key: "MATCHING", label: "Matching" },
  { key: "ASSERTION_REASON", label: "Assertion and reason" },
];

export type Form = {
  name: string;
  counts: Record<string, string>;
  seed: string;
  minDifficulty: string;
  maxDifficulty: string;
};

export const EMPTY: Form = {
  name: "",
  counts: {},
  seed: "",
  minDifficulty: "",
  maxDifficulty: "",
};

function whole(text: string, low: number, high: number): number | null {
  const value = text.trim();
  if (!/^\d{1,10}$/.test(value)) return null;
  const n = Number(value);
  return n >= low && n <= high ? n : null;
}

/** The request for the form, or a sentence saying what to fix. */
export function buildBody(form: Form): BuildBody | string {
  const name = form.name.trim();
  if (!name) return "Give the test a name.";
  const per_type: Record<string, number> = {};
  for (const { key } of TYPES) {
    const text = form.counts[key]?.trim() ?? "";
    if (!text || text === "0") continue;
    const n = whole(text, 1, 200);
    if (n === null) return "A number of questions must be a whole number from 1 to 200.";
    per_type[key] = n;
  }
  if (Object.keys(per_type).length === 0) return "Choose how many questions of at least one type.";
  const body: BuildBody = { name, per_type };
  for (const [field, text] of [
    ["difficulty_min", form.minDifficulty],
    ["difficulty_max", form.maxDifficulty],
  ] as const) {
    if (!text.trim()) continue;
    const n = whole(text, 1, 10);
    if (n === null) return "Difficulty is a whole number from 1 to 10.";
    body[field] = n;
  }
  if (
    body.difficulty_min != null &&
    body.difficulty_max != null &&
    body.difficulty_min > body.difficulty_max
  ) {
    return "The lowest difficulty cannot be above the highest.";
  }
  if (form.seed.trim()) {
    const seed = whole(form.seed, 0, 2 ** 31);
    if (seed === null) return "The seed is a whole number (leave it empty for a new paper).";
    body.seed = seed;
  }
  return body;
}

function label(key: string): string {
  return TYPES.find((t) => t.key === key)?.label ?? key;
}

/** What went wrong in words. A short bank says which type is short and by how many. */
export function problemText(error: ErrorResponse | undefined, status: number): string | null {
  if (status === 404) return "The test builder is switched off.";
  if (error?.error.code !== "BANK_TOO_SMALL") return null;
  const short = error.error.details["short"];
  if (typeof short !== "object" || short === null)
    return "There are not enough published questions.";
  const parts = Object.entries(short as Record<string, unknown>).map(
    ([type, n]) => `${String(n)} more ${label(type).toLowerCase()}`,
  );
  return `There are not enough published questions: it needs ${parts.join(", ")}.`;
}

export function printPath(id: string, solutions: boolean): string {
  return `/api/v1/quick-tests/${encodeURIComponent(id)}/print${solutions ? "?solutions=true" : ""}`;
}
