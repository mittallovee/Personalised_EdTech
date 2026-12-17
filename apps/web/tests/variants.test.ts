import { describe, expect, it } from "vitest";

import {
  appliedText,
  groupsOf,
  isGoing,
  reasonText,
  requestText,
  type VariantRequest,
} from "../src/lib/variants";

const base: VariantRequest = {
  id: "r1",
  question_id: "q1",
  source_version_number: 1,
  state: "DONE",
  instruction: "",
  proposed: 2,
  dropped: {},
  cost_usd: "0.01",
  error_code: null,
  created_at: "2026-12-17T10:00:00Z",
  finished_at: null,
  variants: [
    {
      item_no: 1,
      question_type: "SCQ",
      difficulty: null,
      state: "PROPOSED",
      reason: null,
      content: {},
      cost_usd: "0.005",
      created_question_id: null,
    },
    {
      item_no: 2,
      question_type: "SCQ",
      difficulty: null,
      state: "PROPOSED",
      reason: null,
      content: {},
      cost_usd: "0.005",
      created_question_id: null,
    },
    {
      item_no: 3,
      question_type: "SCQ",
      difficulty: null,
      state: "DROPPED",
      reason: "SAME_AS_SOURCE",
      content: null,
      cost_usd: "0",
      created_question_id: null,
    },
  ],
};

describe("variant groups", () => {
  it("turns typed rows into groups, with blanks meaning the source's", () => {
    expect(groupsOf([{ count: "3", questionType: "", difficulty: "" }])).toEqual({
      ok: true,
      groups: [{ count: 3, question_type: null, difficulty: null }],
    });
    const mixed = groupsOf([
      { count: "2", questionType: "INTEGER", difficulty: "7" },
      { count: "1", questionType: "", difficulty: "" },
    ]);
    expect(mixed.ok && mixed.groups[0]).toEqual({
      count: 2,
      question_type: "INTEGER",
      difficulty: 7,
    });
  });

  it("says what to fix: counts, difficulty, at most ten", () => {
    expect(groupsOf([{ count: "0", questionType: "", difficulty: "" }])).toMatchObject({
      ok: false,
    });
    expect(groupsOf([{ count: "1", questionType: "", difficulty: "11" }])).toMatchObject({
      ok: false,
      message: "Difficulty is a whole number from 1 to 10.",
    });
    expect(
      groupsOf([
        { count: "6", questionType: "", difficulty: "" },
        { count: "5", questionType: "", difficulty: "" },
      ]),
    ).toMatchObject({ ok: false, message: "Ask for 1 to 10 variants in all." });
  });
});

describe("variant request words", () => {
  it("follows the request while it runs, then counts what is ready", () => {
    expect(isGoing({ ...base, state: "RUNNING" })).toBe(true);
    expect(isGoing(base)).toBe(false);
    expect(isGoing(null)).toBe(false);
    expect(requestText({ ...base, state: "RUNNING" })).toBe("Making variants: 3 of 3 done.");
    expect(requestText(base)).toBe("2 variants are ready to look at.");
    expect(requestText({ ...base, state: "FAILED" })).toBe("No variant could be made.");
  });

  it("explains drops and keeps in words", () => {
    expect(reasonText("SAME_AS_SOURCE")).toBe("it was the same as this question");
    expect(reasonText("AI_PROVIDER_TIMEOUT")).toBe("the AI provider did not answer");
    expect(reasonText("SOMETHING_ELSE")).toBe("it could not be used");
    expect(appliedText({ item_no: 1, status: "APPLIED", question_id: "x", code: "AB12CD34" })).toBe(
      "Made draft AB12CD34.",
    );
    expect(
      appliedText({ item_no: 1, status: "OUT_OF_DATE", question_id: null, code: null }),
    ).toMatch(/changed since/);
  });
});
