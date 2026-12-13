import { describe, expect, it } from "vitest";

import { misconceptionOf, setMisconception, type Content } from "../src/lib/question-content";

const content = { options: [{ id: "A", content: [] }] } as unknown as Content;

describe("misconception tags", () => {
  it("writes, reads and removes one without touching the rest", () => {
    const tagged = setMisconception(content, "A", "Sign error");
    expect(misconceptionOf(tagged, "A")).toBe("Sign error");
    expect(setMisconception(tagged, "A", "")).toEqual(content);
    expect(setMisconception(content, "Z", "x")).toBe(content);
  });
});
