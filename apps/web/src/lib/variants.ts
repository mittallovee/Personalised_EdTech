import type { components } from "@qbank/api-client";

export type VariantRequest = components["schemas"]["VariantRequestOut"];
export type Variant = components["schemas"]["VariantOut"];
export type Applied = components["schemas"]["AppliedOut"];

/** One row of the form: how many, which format ("" = the source's), which difficulty ("" = the
 * source's). Kept as text while typed; the server decides what is allowed. */
export type GroupRow = { count: string; questionType: string; difficulty: string };

export const MOST_VARIANTS = 10;

/** Why a variant was not kept, in words (the API gives a code). */
const DROPPED: Record<string, string> = {
  NOT_JSON: "the answer was not a question",
  WRONG_FORMAT: "it came back in another format",
  LANGUAGE_CHANGED: "it changed the language",
  LABELS_FROM_MODEL: "it tried to set its own labels",
  FAILS_CHECKS: "it did not pass the question checks",
  SAME_AS_SOURCE: "it was the same as this question",
  SAME_AS_ANOTHER: "it was the same as another variant",
  CANCELLED: "the request was stopped",
  AI_BUDGET_EXCEEDED: "your AI budget is used up",
};

export function reasonText(reason: string | null | undefined): string {
  if (!reason) return "";
  if (reason.startsWith("AI_PROVIDER_")) return "the AI provider did not answer";
  return DROPPED[reason] ?? "it could not be used";
}

/** The groups as the API takes them, or a sentence saying what to fix first. */
export function groupsOf(
  rows: GroupRow[],
): { ok: true; groups: components["schemas"]["VariantGroup"][] } | { ok: false; message: string } {
  const groups: components["schemas"]["VariantGroup"][] = [];
  let total = 0;
  for (const row of rows) {
    const count = Number(row.count);
    if (!Number.isInteger(count) || count < 1) {
      return { ok: false, message: "Each row needs a number of variants, 1 or more." };
    }
    const difficulty = row.difficulty === "" ? null : Number(row.difficulty);
    if (
      difficulty !== null &&
      (!Number.isInteger(difficulty) || difficulty < 1 || difficulty > 10)
    ) {
      return { ok: false, message: "Difficulty is a whole number from 1 to 10." };
    }
    total += count;
    groups.push({
      count,
      question_type: row.questionType === "" ? null : row.questionType,
      difficulty,
    });
  }
  if (total === 0 || total > MOST_VARIANTS) {
    return { ok: false, message: `Ask for 1 to ${MOST_VARIANTS} variants in all.` };
  }
  return { ok: true, groups };
}

/** Whether the request is still being worked on (so the screen asks again). */
export function isGoing(request: VariantRequest | null): boolean {
  return request !== null && (request.state === "QUEUED" || request.state === "RUNNING");
}

/** The request's state in one sentence. */
export function requestText(request: VariantRequest): string {
  const asked = request.variants.length;
  const ready = request.variants.filter((v) => v.state === "PROPOSED").length;
  switch (request.state) {
    case "QUEUED":
    case "RUNNING": {
      const done = request.variants.filter((v) => !["PENDING", "RUNNING"].includes(v.state)).length;
      return `Making variants: ${done} of ${asked} done.`;
    }
    case "CANCELLED":
      return "Stopped. The variants already made are below.";
    case "FAILED":
      return "No variant could be made.";
    default:
      return ready === 1
        ? "1 variant is ready to look at."
        : `${ready} variants are ready to look at.`;
  }
}

/** What keeping a variant came to, in words. */
export function appliedText(result: Applied): string {
  switch (result.status) {
    case "APPLIED":
      return result.code ? `Made draft ${result.code}.` : "Made a draft.";
    case "OUT_OF_DATE":
      return "This question changed since the variants were made. Ask for new ones.";
    case "NEEDS_REVIEW":
      return "You can no longer make questions from this one.";
    default:
      return "This variant cannot be kept.";
  }
}
