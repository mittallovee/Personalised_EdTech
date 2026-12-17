import { describe, expect, it } from "vitest";

import {
  CLOSENESS_LABEL,
  embeddingStateText,
  estimateText,
  lastStopText,
  refusalText,
  type Embedding,
} from "../src/lib/similar";

const on: Embedding = {
  enabled: true,
  model: null,
  monthly_cap_usd: "5",
  charged_to: "Asha",
  problem: null,
  total: 12,
  ready: 9,
  preparing: false,
  last_stop: null,
  revision: 3,
};

describe("Find similar words", () => {
  it("names every closeness", () => {
    expect(Object.values(CLOSENESS_LABEL)).toEqual(["Very close", "Close", "Related"]);
  });

  it("explains the two refusals and nothing else", () => {
    expect(refusalText("FIND_SIMILAR_OFF")).toMatch(/switched off/);
    expect(refusalText("EMBEDDING_NOT_READY")).toMatch(/still being prepared/);
    expect(refusalText("NOT_FOUND")).toBeNull();
    expect(refusalText(undefined)).toBeNull();
  });
});

describe("Find similar settings", () => {
  it("puts the missing key first, then off, then progress", () => {
    expect(embeddingStateText({ ...on, problem: "NO_KEY" })).toMatch(/needs an OpenAI or Google/);
    expect(embeddingStateText({ ...on, enabled: false })).toMatch(/is off/);
    expect(embeddingStateText({ ...on, problem: "MODEL_DISABLED" })).toMatch(/cannot be used/);
    expect(embeddingStateText({ ...on, preparing: true })).toBe(
      "Preparing the bank: 9 of 12 questions ready.",
    );
    expect(embeddingStateText(on)).toBe("9 of 12 questions are ready for Find similar.");
  });

  it("says why a preparation stopped", () => {
    expect(lastStopText(null)).toBeNull();
    expect(lastStopText("EMBEDDING_CAP_REACHED")).toMatch(/cap/);
    expect(lastStopText("AI_PROVIDER_AUTH")).toMatch(/refused/);
  });

  it("shows the cost before starting, or that it is unknown", () => {
    expect(estimateText(0, "0")).toBe("Every question is already prepared.");
    expect(estimateText(1, "0.000123")).toBe(
      "1 question to prepare, costing at most US$ 0.000123.",
    );
    expect(estimateText(40, null)).toMatch(/^40 questions to prepare\. The model's price/);
  });
});
