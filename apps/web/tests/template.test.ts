import { describe, expect, it } from "vitest";

import { rowsFor, variableNames } from "../src/lib/template";

describe("template numericals", () => {
  it("finds each placeholder once, leaving out answer and labels", () => {
    const content = {
      stem: [{ kind: "paragraph", text: "[[u]] and [[t]], then [[u]]" }],
      solution: [{ kind: "paragraph", text: "[[answer]]" }],
      metadata: { note: "[[x]]" },
    };
    expect(variableNames(content)).toEqual(["u", "t"]);
  });

  it("keeps the ranges already given", () => {
    const u = { name: "u", minimum: "2", maximum: "4", step: "0.5" };
    expect(rowsFor(["u", "t"], [u])).toEqual([
      u,
      { name: "t", minimum: "1", maximum: "10", step: "1" },
    ]);
  });
});
