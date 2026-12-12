import { describe, expect, it } from "vitest";

import { answerText } from "../src/lib/answer-check";

describe("answerText", () => {
  it("words each kind of answer", () => {
    expect(answerText({ option_id: "B" })).toBe("option B");
    expect(answerText({ option_ids: ["A", "C"] })).toBe("options A, C");
    expect(answerText({ mode: "range", lower: "9.70", upper: "9.90" })).toBe("9.70 to 9.90");
    expect(answerText({ value: 0 })).toBe("0");
    expect(answerText(null)).toBe("no answer");
  });
});
