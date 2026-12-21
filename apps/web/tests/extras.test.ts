import { describe, expect, it } from "vitest";

import {
  draftOf,
  groupExtras,
  parseNote,
  validFlagName,
  validNoteKey,
  valueOfDraft,
  type Extra,
  type Registry,
} from "../src/lib/extras";

const registry: Registry = {
  labels: [
    { key: "level", meaning: "Level", kind: "INT", copied: true, low: 0, high: 5 },
    { key: "skills", meaning: "Skills", kind: "TAGS", copied: false, high: 2 },
  ],
  flag_prefix: "check.",
  free_namespaces: ["memo.", "qc."],
  max_value_bytes: 2048,
};

function extra(key: string, value: unknown): Extra {
  return { key, value, source: "PERSON", set_at: "2026-12-01T00:00:00Z" };
}

describe("question extras", () => {
  it("includes unset labels and uses the registry prefixes to group saved values", () => {
    const level = extra("level", 0);
    const flag = extra("check.art", { blocking: false, note: "Check figure" });
    const note = extra("memo.ref", 42);
    const groups = groupExtras(registry, [flag, note, level]);
    expect(groups.labels.map((row) => row.extra)).toEqual([level, undefined]);
    expect(groups.flags).toEqual([flag]);
    expect(groups.notes).toEqual([note]);
  });

  it("checks the flag name without its prefix", () => {
    expect(validFlagName("figure_2")).toBe(true);
    for (const name of ["", "UP", "a b", "flag.name", "a-b"])
      expect(validFlagName(name)).toBe(false);
  });

  it("requires a name under a listed namespace", () => {
    expect(validNoteKey("memo.title", registry)).toBe(true);
    expect(validNoteKey("qc.2", registry)).toBe(true);
    for (const name of ["memo.", "tmp.foo", "xqc.foo", "qc.  "])
      expect(validNoteKey(name, registry)).toBe(false);
  });

  it("converts integer input without coercing empty input to zero", () => {
    expect(valueOfDraft("INT", draftOf("INT", "0"))).toBe(0);
    for (const text of ["", "1.1", "x"])
      expect(() => valueOfDraft("INT", draftOf("INT", text))).toThrow();
  });

  it("keeps text and enum strings and includes a tag still being typed", () => {
    for (const kind of ["TEXT", "ENUM"]) expect(valueOfDraft(kind, draftOf(kind, "42"))).toBe("42");
    const tags = draftOf("TAGS", ["area"]);
    expect(valueOfDraft("TAGS", { ...tags, text: " volume " })).toEqual(["area", "volume"]);
    expect(tags.tags).toEqual(["area"]);
  });

  it("sends a flag as a boolean and a note", () => {
    const draft = draftOf("FLAG", { blocking: true, note: "Review" });
    expect(valueOfDraft("FLAG", { ...draft, blocking: false })).toEqual({
      blocking: false,
      note: "Review",
    });
  });

  it("distinguishes plain text from JSON and rejects malformed JSON", () => {
    expect(parseNote("false", false)).toBe("false");
    expect(parseNote("false", true)).toBe(false);
    expect(() => parseNote("{", true)).toThrow();
    for (const value of ["123", 42, { refs: [1, 2] }])
      expect(valueOfDraft("NOTE", draftOf("NOTE", value))).toEqual(value);
  });
});
