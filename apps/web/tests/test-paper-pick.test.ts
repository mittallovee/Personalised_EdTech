import { expect, test } from "vitest";
import { pickForPaper } from "../src/lib/test-paper-pick";

test("seeded selections are stable even when the displayed order changes", () => {
  const items = Array.from({ length: 20 }, (_, i) => ({ question_id: String(i) }));
  const picked = pickForPaper(items, "mechanics", 5);
  expect(picked).toHaveLength(5);
  expect(new Set(picked).size).toBe(5);
  expect(pickForPaper([...items].reverse(), "mechanics", 5)).toEqual(picked);
  expect(pickForPaper(items, "electrostatics", 5)).not.toEqual(picked);
});
