import { describe, expect, it } from "vitest";

import { cellText, cells } from "../src/lib/trends";

describe("cells", () => {
  const years = [
    { year: 2023, questions: 4 },
    { year: 2024, questions: 3 },
  ];
  const row = { id: "c", name: "Kinematics", counts: [{ year: 2024, questions: 1 }] };

  it("has one cell per year, with its share of that year", () => {
    expect(cells(row, years)).toEqual([
      { year: 2023, questions: 0, share: 0 },
      { year: 2024, questions: 1, share: 33 },
    ]);
  });

  it("writes a dash for a year without any", () => {
    expect(cells(row, years).map(cellText)).toEqual(["–", "1 (33%)"]);
  });
});
