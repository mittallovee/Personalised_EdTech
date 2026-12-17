import type { components } from "@qbank/api-client";

export type Similar = components["schemas"]["SimilarOut"];
export type SimilarQuestion = components["schemas"]["SimilarQuestion"];
export type Closeness = SimilarQuestion["closeness"];
export type Embedding = components["schemas"]["EmbeddingOut"];
export type Backfill = components["schemas"]["BackfillOut"];

/** The words shown for how close a question is (the API ranks by the exact distance). */
export const CLOSENESS_LABEL: Record<Closeness, string> = {
  VERY_CLOSE: "Very close",
  CLOSE: "Close",
  RELATED: "Related",
};

/** What the question page says when the API refuses Find similar, by its code. */
export function refusalText(code: string | undefined): string | null {
  switch (code) {
    case "FIND_SIMILAR_OFF":
      return "Find similar is switched off for your coaching. An admin can switch it on under Admin, AI.";
    case "EMBEDDING_NOT_READY":
      return "This question is still being prepared for Find similar. Check again in a minute.";
    default:
      return null;
  }
}

/** The settings' state in one sentence: what an admin needs to know first. */
export function embeddingStateText(state: Embedding): string {
  if (state.problem === "NO_KEY") {
    return "Find similar needs an OpenAI or Google key; add one under AI keys above.";
  }
  if (!state.enabled) return "Find similar is off. No question text is sent anywhere for it.";
  if (state.problem) return "The chosen model cannot be used now. Choose another embedding model.";
  if (state.preparing) {
    return `Preparing the bank: ${state.ready} of ${state.total} questions ready.`;
  }
  return `${state.ready} of ${state.total} questions are ready for Find similar.`;
}

const STOPS: Record<string, string> = {
  CANCELLED: "The last preparation was stopped by an admin.",
  EMBEDDING_CAP_REACHED: "The last preparation stopped at this month's cap for Find similar.",
  AI_BUDGET_EXCEEDED: "The last preparation stopped: the charged admin's AI budget is used up.",
  AI_KEY_MISSING: "The last preparation stopped: the provider's key is missing.",
  AI_KEY_UNREADABLE: "The last preparation stopped: the stored key could not be opened.",
};

/** Why the last preparation of the bank stopped early, in words; null when it did not. */
export function lastStopText(code: string | null | undefined): string | null {
  if (!code) return null;
  return STOPS[code] ?? "The last preparation stopped: the provider refused the request.";
}

/** The cost line shown before a preparation starts. */
export function estimateText(due: number, estimateUsd: string | null | undefined): string {
  if (due === 0) return "Every question is already prepared.";
  const questions = due === 1 ? "1 question" : `${due} questions`;
  if (estimateUsd == null) {
    return `${questions} to prepare. The model's price is not known, so the cost cannot be shown.`;
  }
  return `${questions} to prepare, costing at most US$ ${estimateUsd}.`;
}
