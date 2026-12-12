import { describe, expect, it } from "vitest";

import {
  mergeLines,
  otherEnd,
  splitLinks,
  type Link,
  type MergeReport,
} from "../src/lib/concept-links";

const ref = (id: string, name: string) => ({
  id,
  name,
  subject_id: "s1",
  state: "ACTIVE" as const,
});
const link = (id: string, pre: [string, string], dep: [string, string]): Link => ({
  id,
  prerequisite: ref(...pre),
  dependent: ref(...dep),
  state: "APPROVED",
  source: "PERSON",
  reason: "",
  decided_by: null,
  decided_at: null,
  revision: 1,
  created_at: "2026-12-07T00:00:00Z",
});

describe("reading the links around a concept", () => {
  const a = link("1", ["x", "Vectors"], ["m", "Motion"]);
  const b = link("2", ["m", "Motion"], ["f", "Forces"]);

  it("splits what to learn first from what the concept leads to", () => {
    const { first, leadsTo } = splitLinks("m", [a, b]);
    expect(first.map((l) => l.id)).toEqual(["1"]);
    expect(leadsTo.map((l) => l.id)).toEqual(["2"]);
  });

  it("names the other end of a link", () => {
    expect(otherEnd("m", a).name).toBe("Vectors");
    expect(otherEnd("m", b).name).toBe("Forces");
  });
});

describe("what a merge preview says", () => {
  const report: MergeReport = {
    source_id: "a",
    source_name: "Newton 2",
    target_id: "b",
    target_name: "Newton's second law",
    aliases_added: ["Newton 2"],
    links_moved: 1,
    links_dropped: 0,
    redirected_before: 0,
    questions_tagged: 3,
  };

  it("lists each effect with counts", () => {
    const text = mergeLines(report).join("\n");
    expect(text).toContain('"Newton 2" will point to "Newton\'s second law"');
    expect(text).toContain("gains the 1 name: Newton 2");
    expect(text).toContain("1 prerequisite link moves");
    expect(text).toContain("3 questions carry");
    expect(text).not.toContain("left out");
  });

  it("mentions dropped links and earlier merges only when there are some", () => {
    const text = mergeLines({
      ...report,
      aliases_added: [],
      links_moved: 2,
      links_dropped: 1,
      redirected_before: 2,
      questions_tagged: 0,
    }).join("\n");
    expect(text).toContain("gains no new names");
    expect(text).toContain("2 prerequisite links move");
    expect(text).toContain("1 link is left out");
    expect(text).toContain("2 earlier merges now point");
    expect(text).toContain('No question carries "Newton 2"');
  });
});
