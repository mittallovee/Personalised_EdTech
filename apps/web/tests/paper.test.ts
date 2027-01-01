import { describe, expect, it } from "vitest";

import {
  PRESETS,
  borrowedText,
  missingTexts,
  paperProblem,
  patternBody,
  perSubject,
  printLink,
  recipeKey,
  shortageText,
  stillToPlace,
  withTexts,
  type PaperForm,
  type PaperText,
} from "../src/lib/paper";

describe("previewed question text", () => {
  const first: PaperText = { master_id: "a", code: "AAAAAA", content: {}, passage: null };

  it("reads only what it has not got, and tries a failed one again", () => {
    const texts = withTexts({}, ["a", "b"], [first]);
    expect(texts).toEqual({ a: first, b: "failed" });
    expect(missingTexts(texts, ["a", "b", "c"])).toEqual(["b", "c"]);
  });

  it("shows a question being read again as loading, not as failed", () => {
    expect(withTexts({ a: first, b: "failed" }, ["b"], undefined)).toEqual({ a: first });
  });
});

const main = PRESETS.find((p) => p.key === "MAIN-2025")!;

const form: PaperForm = {
  name: "Mock 1",
  rows: main.rows,
  subjects: [{ subjectIds: ["p11", "p12"], chapterIds: [], counts: {} }],
  mix: ["30", "50", "20"],
  sources: [],
  leaveOutUsed: true,
  otherChapters: false,
  nearDifficulty: false,
  seed: "",
};

describe("presets", () => {
  it("JEE Main 2025-27 is 20 single correct and 5 integer per subject, +4 and -1", () => {
    expect(perSubject(main.rows)).toBe(25);
    expect(main.rows.map((r) => [r.type, r.right, r.wrong])).toEqual([
      ["SCQ", "4", "-1"],
      ["INTEGER", "4", "-1"],
    ]);
  });

  it("JEE Advanced both papers joins the two papers' rows", () => {
    const both = PRESETS.find((p) => p.key === "ADV-2026-12")!;
    expect(perSubject(both.rows)).toBe(16 + 18);
    expect(PRESETS.some((p) => p.key.startsWith("ADV-2019"))).toBe(false); // not read, not guessed
  });

  it("JEE Advanced has Paper 1, Paper 2 and both for every year from 2020 to 2026", () => {
    for (let year = 2020; year <= 2026; year++) {
      for (const paper of ["1", "2", "12"]) {
        expect(PRESETS.some((p) => p.key === `ADV-${year}-${paper}`)).toBe(true);
      }
    }
    const marks = (key: string) =>
      PRESETS.find((p) => p.key === key)!.rows.reduce(
        (sum, r) => sum + Number(r.count) * Number(r.right),
        0,
      );
    // Each subject's maximum marks, as printed on the official papers.
    expect([marks("ADV-2022-1"), marks("ADV-2022-2")]).toEqual([60, 60]);
    expect([marks("ADV-2021-1"), marks("ADV-2021-2")]).toEqual([60, 60]);
    expect([marks("ADV-2020-1"), marks("ADV-2020-2")]).toEqual([66, 66]);
    expect(PRESETS.find((p) => p.key === "ADV-2021-12")!.note).toMatch(/^Paper 1: .* Paper 2: /);
    expect(PRESETS.find((p) => p.key === "ADV-2025-12")!.note).toBeUndefined();
  });

  it("a section with a choice of questions asks for it", () => {
    for (const [key, attempt] of [
      ["MAIN-2022", 5],
      ["MAIN-2021", 5],
      ["NEET-2021", 10],
    ] as const) {
      const rows = PRESETS.find((p) => p.key === key)!.rows;
      expect(rows.map((r) => r.attempt)).toEqual(["", String(attempt)]);
    }
  });

  it("JEE Main and NEET follow NTA's bulletins, year by year", () => {
    const rows = (key: string) =>
      PRESETS.find((p) => p.key === key)!.rows.map((r) => [r.type, r.count, r.wrong, r.attempt]);
    expect(rows("MAIN-2025")).toEqual([
      ["SCQ", "20", "-1", ""],
      ["INTEGER", "5", "-1", ""],
    ]);
    expect(rows("MAIN-2022")).toEqual([
      ["SCQ", "20", "-1", ""],
      ["INTEGER", "10", "-1", "5"],
    ]);
    expect(rows("MAIN-2021")).toEqual([
      ["SCQ", "20", "-1", ""],
      ["INTEGER", "10", "0", "5"],
    ]);
    expect(rows("NEET-2025")).toEqual([["SCQ", "45", "-1", ""]]);
    expect(rows("NEET-2021")).toEqual([
      ["SCQ", "35", "-1", ""],
      ["SCQ", "15", "-1", "10"],
    ]);
    for (const preset of PRESETS) expect(preset.note ?? "").not.toMatch(/please check/);
  });
});

describe("the request", () => {
  it("is built from the rows, the subjects and the mix", () => {
    expect(patternBody(form)).toEqual({
      rows: [
        { question_type: "SCQ", count: 20, marks_correct: 4, marks_wrong: -1 },
        { question_type: "INTEGER", count: 5, marks_correct: 4, marks_wrong: -1 },
      ],
      groups: [{ subject_ids: ["p11", "p12"], chapter_ids: [], chapter_counts: {} }],
      sources: [],
      leave_out_used: true,
      other_chapters: false,
      near_difficulty: false,
      mix: { easy: 30, middle: 50, hard: 20 },
    });
  });

  it("keeps typed chapter numbers and counts what is still to place", () => {
    const chosen = { subjectIds: ["p11"], chapterIds: ["a", "b"], counts: { a: "10", b: "" } };
    expect(stillToPlace(main.rows, chosen)).toBe(15);
    const body = patternBody({ ...form, subjects: [chosen] });
    expect(typeof body !== "string" && body.groups[0]!.chapter_counts).toEqual({ a: 10 });
    expect(patternBody({ ...form, subjects: [{ ...chosen, counts: { a: "30" } }] })).toMatch(
      /more than the subject's total/,
    );
  });

  it("says what to fix first", () => {
    expect(patternBody({ ...form, subjects: [] })).toMatch(/at least one subject/);
    expect(patternBody({ ...form, mix: ["50", "50", "10"] })).toMatch(/add up to 100/);
    expect(patternBody({ ...form, rows: [{ ...main.rows[0]!, wrong: "2" }] })).toMatch(/negative/);
    const five = Array.from({ length: 5 }, () => form.subjects[0]!);
    expect(patternBody({ ...form, subjects: five })).toMatch(/four subjects/);
    const big = [{ type: "SCQ", count: "90", right: "4", wrong: "-1", attempt: "" }];
    expect(patternBody({ ...form, rows: big, subjects: [...five.slice(0, 3)] })).toMatch(/200/);
    expect(patternBody({ ...form, mix: null, seed: "x" })).toMatch(/seed/);
  });

  it("sends how many to answer only when a section gives a choice", () => {
    const [first] = main.rows;
    const open = patternBody(form);
    expect(typeof open !== "string" && open.rows[0]!.attempt).toBeUndefined();
    const some = patternBody({ ...form, rows: [{ ...first!, attempt: "15" }] });
    expect(typeof some !== "string" && some.rows[0]!.attempt).toBe(15);
    expect(patternBody({ ...form, rows: [{ ...first!, attempt: "21" }] })).toMatch(/to answer/);
  });

  it("leaves the difficulty open when no mix is chosen", () => {
    const body = patternBody({ ...form, mix: null, seed: "42" });
    expect(typeof body !== "string" && [body.mix, body.seed]).toEqual([undefined, 42]);
  });
});

describe("words", () => {
  const names = (id: string) => ({ a: "Kinematics", b: "Laws of motion" })[id] ?? id;

  it("a shortage says where, how hard and how many", () => {
    const text = shortageText(
      { group: 0, row: 1, chapter_id: "b", band: "HARD", short: 2 },
      main.rows,
      () => "Physics",
      names,
    );
    expect(text).toBe("Physics, Laws of motion: 2 hard integer questions short.");
  });

  it("a borrowed pick says why", () => {
    const pick = {
      position: 1,
      group: 0,
      row: 0,
      master_id: "m",
      code: "ABC123",
      question_type: "SCQ",
      chapter_id: "a",
      difficulty: 5,
      band: "EASY",
      marks_correct: 4,
      marks_wrong: -1,
      borrowed: null,
      wanted_chapter_id: null,
    };
    expect(borrowedText(pick, names)).toBeNull();
    expect(
      borrowedText({ ...pick, borrowed: "OTHER_CHAPTER", wanted_chapter_id: "b" }, names),
    ).toBe("Taken from this chapter because Laws of motion ran short.");
    expect(borrowedText({ ...pick, borrowed: "NEAR_DIFFICULTY" }, names)).toMatch(
      /easy ones ran short/,
    );
  });

  it("problems in words, and the print links", () => {
    expect(paperProblem(undefined, 404)).toMatch(/switched off/);
    const swap = { error: { code: "TEST_NO_OTHER_QUESTION", message: "", details: {} } };
    expect(paperProblem(swap as never, 409)).toMatch(/no other question/);
    expect(printLink("t 1", "booklet")).toBe("/api/v1/quick-tests/t%201/print?solutions_only=true");
    expect(printLink("t", "solutions")).toBe("/api/v1/quick-tests/t/print?solutions=true");
    expect(printLink("t", "booklet", "word")).toBe(
      "/api/v1/quick-tests/t/word?solutions_only=true",
    );
  });
});

describe("subjects by name", () => {
  it("joins Physics in Class 11 and Class 12 into one choice, in class order", async () => {
    const { bySubjectName } = await import("../src/lib/paper");
    const node = (id: string, name: string, parent: string | null) =>
      ({ id, name, parent_id: parent, kind: "SUBJECT", state: "ACTIVE" }) as never;
    const classes = [node("c11", "Class 11", null), node("c12", "Class 12", null)];
    const found = bySubjectName(classes, [
      node("p12", "Physics", "c12"),
      node("p11", "Physics ", "c11"),
      node("ch11", "Chemistry", "c11"),
    ]);
    expect(found.map((s) => s.name)).toEqual(["Chemistry", "Physics"]);
    expect(found[1]!.classes.map((c) => [c.className, c.subjectId])).toEqual([
      ["Class 11", "p11"],
      ["Class 12", "p12"],
    ]);
  });
});

describe("what a preview was made from", () => {
  it("is the same while the choices are the same, whatever the paper is called", () => {
    expect(recipeKey({ ...form, name: "Another name" })).toBe(recipeKey(form));
  });

  it("changes with the pattern, the subjects, the mix or the seed", () => {
    const [first] = main.rows;
    for (const changed of [
      { rows: [{ ...first!, count: "5" }] },
      { subjects: [{ subjectIds: ["c11"], chapterIds: [], counts: {} }] },
      { mix: null },
      { leaveOutUsed: false },
      { seed: "9" },
    ]) {
      expect(recipeKey({ ...form, ...changed })).not.toBe(recipeKey(form));
    }
  });

  it("an unticked full syllabus with no chapter is not the whole syllabus", () => {
    const none = { subjectIds: ["p11"], chapterIds: [], counts: {}, full: false };
    expect(patternBody({ ...form, subjects: [none] })).toMatch(/at least one chapter/);
    expect(typeof patternBody({ ...form, subjects: [{ ...none, chapterIds: ["a"] }] })).toBe(
      "object",
    );
  });
});
