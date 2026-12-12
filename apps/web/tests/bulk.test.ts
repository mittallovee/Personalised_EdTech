import { describe, expect, it } from "vitest";

import { labelPatch, summary, toConfirm, type BulkResults } from "../src/lib/bulk";
import type { Content } from "../src/lib/question-content";

const draft = (metadata: Record<string, unknown>) => ({ metadata }) as unknown as Content;

const results = (dryRun: boolean): BulkResults => ({
  dry_run: dryRun,
  ok: 2,
  skipped: 1,
  failed: 0,
  results: [
    { id: "a", outcome: "OK", reason: null, message: null, etag: '"rev-3"' },
    { id: "b", outcome: "SKIPPED", reason: "NO_CHANGE", message: "Already so.", etag: null },
    { id: "c", outcome: "OK", reason: null, message: null, etag: null },
  ],
});

describe("labelPatch", () => {
  it("sends only what was filled in, adding concepts", () => {
    expect(
      labelPatch(draft({ difficulty: 7, bloom_level: "", secondary_concept_ids: [] })),
    ).toEqual({ difficulty: 7, secondary_concepts_mode: "add" });
  });

  it("is null while nothing is chosen", () => {
    expect(labelPatch(draft({}))).toBeNull();
    expect(labelPatch(draft({ topic_id: undefined }))).toBeNull();
  });
});

describe("after a preview", () => {
  it("sends only the questions that would change, as they were seen", () => {
    expect(toConfirm(results(true))).toEqual([{ id: "a", if_match: '"rev-3"' }, { id: "c" }]);
  });

  it("words the counts", () => {
    expect(summary(results(true))).toBe("2 will change, 1 skipped");
    expect(summary(results(false))).toBe("2 changed, 1 skipped");
  });
});
