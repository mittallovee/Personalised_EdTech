import { describe, expect, it } from "vitest";

import {
  askProblem,
  canDecline,
  countLines,
  type DatasetCopy,
  otherSideText,
  ownerStep,
  resultText,
  scopeText,
  stateText,
  toggled,
} from "../src/lib/datasetcopy";

function copy(over: Partial<DatasetCopy>): DatasetCopy {
  return {
    id: "c1",
    state: "REQUESTED",
    your_side: "source",
    source_name: "Kota Physics",
    target_name: "Delhi Maths",
    counts: null,
    scope: { with_solutions: true },
    not_copied: [],
    result: null,
    failure: null,
    revision: 1,
    created_at: "2026-12-26T10:00:00Z",
    approved_at: null,
    accepted_at: null,
    finished_at: null,
    ...over,
  };
}

describe("dataset copy words", () => {
  it("offers each Owner only their own step, and never the other's", () => {
    expect(ownerStep(copy({}))).toBe("approve");
    expect(ownerStep(copy({ your_side: "target" }))).toBeNull();
    expect(ownerStep(copy({ your_side: "target", state: "APPROVED" }))).toBe("accept");
    expect(ownerStep(copy({ state: "APPROVED" }))).toBeNull();
    expect(ownerStep(copy({ your_side: null }))).toBeNull();
    expect(canDecline(copy({ state: "DONE" }))).toBe(false);
  });

  it("never names the source to the receiving coaching", () => {
    const theirs = copy({ your_side: "target", source_name: null });
    expect(otherSideText(theirs)).not.toContain("Kota");
    expect(otherSideText(copy({}))).toContain("Delhi Maths");
    expect(otherSideText(copy({ your_side: null }))).toBe("Kota Physics → Delhi Maths");
  });

  it("counts in a fixed order, singular and plural", () => {
    expect(countLines(null)).toEqual([]);
    expect(countLines({ concepts: 1, questions: 12, exams: 0 })).toEqual([
      "12 published questions",
      "1 concept",
      "0 exam names",
    ]);
  });

  it("says what a finished or stopped copy made", () => {
    expect(resultText(copy({}))).toBe("");
    const done = { questions: { questions_copied: 3, questions_skipped: 1 } };
    expect(resultText(copy({ state: "DONE", result: done }))).toBe(
      "3 questions copied as drafts, 1 skipped.",
    );
    expect(resultText(copy({ state: "FAILED", result: { archived: 1 } }))).toBe(
      "1 draft was archived. Ask again to retry.",
    );
    expect(stateText(copy({ state: "RUNNING" }))).toBe("Copying now");
  });

  it("says what a copy takes", () => {
    expect(scopeText({ with_solutions: true })).toBe("Everything published");
    const places = {
      subjects: [
        { id: "s1", name: "Physics (Class 11)", chapters: [{ id: "c1", name: "Optics" }] },
      ],
    };
    expect(
      scopeText(
        { chapter_ids: ["c1"], question_types: ["SCQ", "NUMERICAL"], with_solutions: false },
        places,
      ),
    ).toBe("Optics; Single correct, Numerical; without solutions");
    expect(scopeText({ subject_ids: ["x", "y"], with_solutions: true })).toBe(
      "2 subjects and chapters",
    );
    expect(toggled(["a", "b"], "a")).toEqual(["b"]);
    expect(toggled(["b"], "a")).toEqual(["b", "a"]);
  });

  it("asks for two different coachings", () => {
    expect(askProblem("", "b")).toBe("Choose both coachings.");
    expect(askProblem("a", "a")).toBe("Choose two different coachings.");
    expect(askProblem("a", "b")).toBeNull();
  });
});
