import { describe, expect, it } from "vitest";

import {
  MAX_WORDS,
  NO_FILTERS,
  bankQuery,
  conceptFromSearch,
  countLine,
  familyText,
  flagText,
  isFiltered,
} from "../src/lib/bank";

describe("bankQuery", () => {
  it("asks for the newest 50 when nothing is chosen, and pages with the cursor", () => {
    expect(bankQuery(NO_FILTERS, "me", null)).toEqual({ limit: 50 });
    expect(bankQuery(NO_FILTERS, "me", "c1")).toEqual({ limit: 50, cursor: "c1" });
  });

  it("sends each chosen filter once, in the API's form", () => {
    const query = bankQuery(
      {
        ...NO_FILTERS,
        subject: "s",
        chapter: "c",
        topic: "t",
        difficulty: "7",
        bloom: "APPLY",
        format: "SCQ",
        language: "hi",
        state: "PUBLISHED",
        pyq: true,
        solution: true,
        video: true,
        mine: true,
        archived: true,
      },
      "me",
      null,
    );
    expect(query).toEqual({
      limit: 50,
      subject_id: ["s"],
      chapter_id: ["c"],
      topic_id: ["t"],
      difficulty: [7],
      bloom_level: ["APPLY"],
      question_type: ["SCQ"],
      language: ["hi"],
      state: ["PUBLISHED"],
      author_id: ["me"],
      is_pyq: true,
      has_solution: true,
      has_video: true,
      archived: true,
    });
  });

  it("searches without a cursor, trimmed and within the API's length", () => {
    const query = bankQuery({ ...NO_FILTERS, words: "  velocity  " }, "me", "c1");
    expect(query).toEqual({ limit: 100, q: "velocity" });
    expect(bankQuery({ ...NO_FILTERS, words: "x".repeat(500) }, "me", null).q).toHaveLength(
      MAX_WORDS,
    );
    expect(bankQuery({ ...NO_FILTERS, words: "   " }, "me", null)).toEqual({ limit: 50 });
  });
});

describe("families, pictures and flags (M14 14j)", () => {
  it("asks for each in the API's form, and each counts as a filter", () => {
    const query = bankQuery(
      {
        ...NO_FILTERS,
        picture: true,
        variants: true,
        translatedTo: "hi",
        origin: "VARIANT",
        flag: "no_answer",
      },
      "me",
      null,
    );
    expect(query).toMatchObject({
      has_picture: true,
      has_variants: true,
      has_translation: "hi",
      origin: ["VARIANT"],
      flag: ["no_answer"],
    });
    expect(isFiltered({ ...NO_FILTERS, flag: "no_answer" })).toBe(true);
    expect(bankQuery(NO_FILTERS, "me", null)).not.toHaveProperty("flag");
  });

  it("words a flag and a family for people", () => {
    expect(flagText("no_answer")).toBe("no answer");
    expect(familyText({ family_size: 1 })).toBe("");
    expect(familyText({ translation_count: 1, variant_count: 2 })).toBe(
      "1 translation, 2 variants",
    );
  });
});

describe("isFiltered", () => {
  it("is false only for the untouched filters", () => {
    expect(isFiltered(NO_FILTERS)).toBe(false);
    expect(isFiltered({ ...NO_FILTERS, words: "a" })).toBe(true);
    expect(isFiltered({ ...NO_FILTERS, archived: true })).toBe(true);
  });
});

describe("countLine", () => {
  it("says how many match, and when a search shows only the best", () => {
    expect(countLine(1, false, false)).toBe("1 question");
    expect(countLine(1234, false, false)).toBe("1234 questions");
    expect(countLine(3, true, false)).toBe("3 questions match");
    expect(countLine(1, true, false)).toBe("1 question matches");
    expect(countLine(100, true, true)).toMatch(/^The best 100 matches are shown/);
  });
});

describe("filtering the bank by a concept", () => {
  const id = "0191b0a0-1c2d-7e3f-8a4b-5c6d7e8f9a0b";

  it("asks for the concept, and counts as a filter", () => {
    const filters = { ...NO_FILTERS, concept: id };
    expect(bankQuery(filters, "me", null)).toEqual({ limit: 50, concept_id: [id] });
    expect(isFiltered(filters)).toBe(true);
  });

  it("reads the concept from the address, only when it is an id", () => {
    expect(conceptFromSearch(`?concept=${id}`)).toBe(id);
    expect(conceptFromSearch("")).toBe("");
    expect(conceptFromSearch("?concept=not-an-id")).toBe("");
    expect(conceptFromSearch(`?other=1&concept=${id}`)).toBe(id);
  });
});
