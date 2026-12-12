// Words for papers, answer keys and solutions (M9, G-07). Which file belongs where, and how a question
// matched a key line, is decided by the server; this only turns it into text.

import type { components } from "@qbank/api-client";

export type Group = components["schemas"]["GroupOut"];
export type GroupFile = components["schemas"]["GroupFileOut"];
export type KeyLine = components["schemas"]["KeyLineOut"];
export type KeyUse = components["schemas"]["KeyUseOut"];
export type Pairing = components["schemas"]["CandidateOut"]["pairing"];
export type Role = GroupFile["role"];

export const ROLES: Role[] = ["PAPER", "KEY", "SOLUTIONS", "MIXED", "OTHER"];

const ROLE_TEXT: Record<Role, string> = {
  PAPER: "Questions",
  KEY: "Answer key",
  SOLUTIONS: "Solutions",
  MIXED: "Questions with answers",
  OTHER: "Something else",
};

export function roleText(role: Role): string {
  return ROLE_TEXT[role] ?? role;
}

/** Who decided a file's place, as a short phrase. */
export function whoPlaced(source: GroupFile["source"]): string {
  return source === "PERSON" ? "Placed by a person" : "Placed by the AI";
}

const PAIRING_TEXT: Record<Pairing, string> = {
  MATCHED: "Matches a line of the answer key",
  CONFLICT: "The key disagrees with the page",
  AMBIGUOUS: "Not clear which line or question is meant",
  NONE: "No line of the answer key found",
};

export function pairingText(pairing: Pairing): string {
  return PAIRING_TEXT[pairing] ?? pairing;
}

/** How loudly the state is shown: a match is calm, the rest ask for a person's eye. */
export function pairingTone(pairing: Pairing): "ok" | "look" | "quiet" {
  if (pairing === "MATCHED") return "ok";
  if (pairing === "NONE") return "quiet";
  return "look";
}

/** "5 of 8 questions matched, 1 conflict, 1 unclear, 1 without a key line". */
export function summaryText(summary: Group["pairing"]): string {
  if (summary.questions === 0) return "No questions in this group yet.";
  const parts = [`${summary.matched} of ${summary.questions} questions matched`];
  if (summary.conflict) parts.push(plural(summary.conflict, "conflict"));
  if (summary.ambiguous) parts.push(`${summary.ambiguous} unclear`);
  if (summary.none) parts.push(`${summary.none} without a key line`);
  return parts.join(", ") + ".";
}

function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? "" : "s"}`;
}

const SKIPPED: Record<string, string> = {
  CONFLICT: "The key disagrees with the page: look at it yourself.",
  AMBIGUOUS: "Not clear which line is meant: look at it yourself.",
  NONE: "No line of the answer key was found.",
  NO_KEY_LINE: "No line of the answer key was found.",
  PAGE_HAS_ITS_OWN_ANSWER: "The page already printed an answer.",
  KEY_NOT_VISIBLE: "The key line is in a file you may not see.",
  KEY_ANSWER_UNREADABLE: "The key's answer could not be read as an answer to this question.",
};

export function skippedText(reason: string | null | undefined): string {
  if (!reason) return "";
  return SKIPPED[reason] ?? "Left for a person to look at.";
}

/** What the preview or the run of "use the key" says, in a sentence. */
export function keyUseText(
  result: Pick<KeyUse, "dry_run" | "applied" | "would_apply" | "skipped">,
): string {
  if (result.dry_run) {
    return result.would_apply === 0
      ? "Nothing to fill in: no open question has a clear key answer where the page left it blank."
      : `The key's answer would be filled in for ${plural(result.would_apply, "question")}; ${result.skipped} left for you.`;
  }
  return `The key's answer was filled in for ${plural(result.applied, "question")}; ${result.skipped} left for you.`;
}

/** The key's answer as a short label, for a button: `Use the key's answer (C)`. */
export function keyButtonLabel(line: Pick<KeyLine, "answer_text"> | null): string {
  const answer = line?.answer_text?.trim();
  return answer ? `Use the key's answer (${answer})` : "Use the key's answer";
}
