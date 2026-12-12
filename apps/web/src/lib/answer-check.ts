import type { components } from "@qbank/api-client";

/** The two-model answer check (Q-01). The API compares; this only words what came back. */

export type AnswerCheck = components["schemas"]["AnswerCheckOut"];
type Answer = Record<string, unknown> | null;

/** One answer as a person reads it. */
export function answerText(answer: Answer): string {
  if (!answer) return "no answer";
  if (typeof answer.option_id === "string") return `option ${answer.option_id}`;
  if (Array.isArray(answer.option_ids)) return `options ${answer.option_ids.join(", ")}`;
  if (answer.mode === "range") return `${answer.lower} to ${answer.upper}`;
  if (answer.value !== undefined && answer.value !== null) return String(answer.value);
  return "no answer";
}

export const OUTCOME_TEXT: Record<string, string> = {
  AGREES: "Both models agree with the key.",
  DISAGREES: "A model disagrees with the key. It is listed for review.",
  UNFINISHED: "A model did not finish, so this could not be checked.",
};
