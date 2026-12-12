import { describe, expect, it } from "vitest";

import { formats, grid, type Coverage } from "../src/lib/coverage";

const found: Coverage = {
  concepts: [
    { id: "a", name: "Acceleration" },
    { id: "v", name: "Velocity" },
  ],
  cells: [
    { concept_id: "a", difficulty: 3, question_type: "SCQ", questions: 2 },
    { concept_id: "a", difficulty: 3, question_type: "INTEGER", questions: 1 },
  ],
  language: "en",
  languages: ["en"],
};

describe("coverage grid", () => {
  it("lists a concept with nothing first, as zero", () => {
    expect(grid(found, "").map((r) => [r.name, r.total, r.byLevel[2]])).toEqual([
      ["Velocity", 0, 0],
      ["Acceleration", 3, 3],
    ]);
  });

  it("narrows to one format", () => {
    expect(formats(found)).toEqual(["INTEGER", "SCQ"]);
    expect(grid(found, "INTEGER").map((r) => r.total)).toEqual([0, 1]);
  });
});
