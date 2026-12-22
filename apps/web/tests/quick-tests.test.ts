import { describe, expect, it } from "vitest";

import { EMPTY, buildBody, printPath, problemText } from "../src/lib/quick-tests";

const filled = { ...EMPTY, name: "Friday", counts: { SCQ: "8", INTEGER: "3", NUMERICAL: "" } };

describe("quick test request", () => {
  it("keeps only the types that were asked for", () => {
    expect(buildBody(filled)).toEqual({ name: "Friday", per_type: { SCQ: 8, INTEGER: 3 } });
  });

  it("adds difficulty and a seed when given", () => {
    expect(
      buildBody({ ...filled, minDifficulty: "2", maxDifficulty: "6", seed: "11" }),
    ).toMatchObject({ difficulty_min: 2, difficulty_max: 6, seed: 11 });
  });

  it("says what to fix", () => {
    expect(buildBody({ ...filled, name: " " })).toMatch(/name/);
    expect(buildBody({ ...EMPTY, name: "x" })).toMatch(/at least one type/);
    expect(buildBody({ ...filled, counts: { SCQ: "0.5" } })).toMatch(/whole number/);
    expect(buildBody({ ...filled, counts: { SCQ: "201" } })).toMatch(/1 to 200/);
    expect(buildBody({ ...filled, minDifficulty: "7", maxDifficulty: "3" })).toMatch(/lowest/);
    expect(buildBody({ ...filled, seed: "abc" })).toMatch(/seed/);
  });
});

describe("what went wrong", () => {
  it("names the short type and how many are missing", () => {
    const error = {
      error: { code: "BANK_TOO_SMALL", message: "m", details: { short: { SCQ: 5, INTEGER: 1 } } },
    } as never;
    expect(problemText(error, 422)).toBe(
      "There are not enough published questions: it needs 5 more single correct, 1 more integer.",
    );
  });

  it("says the builder is off on a 404, and leaves other errors to the caller", () => {
    expect(problemText(undefined, 404)).toMatch(/switched off/);
    expect(
      problemText({ error: { code: "X", message: "m", details: {} } } as never, 500),
    ).toBeNull();
  });

  it("links to the print page, with solutions on request", () => {
    expect(printPath("a b", false)).toBe("/api/v1/quick-tests/a%20b/print");
    expect(printPath("x", true)).toBe("/api/v1/quick-tests/x/print?solutions=true");
  });
});
