import { describe, expect, it } from "vitest";

import {
  cannotDeleteText,
  keptText,
  nameMatches,
  purgeProblem,
  removedLines,
  type PurgePreview,
} from "../src/lib/purge";

const preview: PurgePreview = {
  file_name: "Mock test 3.pdf",
  can_delete: true,
  pages: 12,
  picture_files: 30,
  text_pages: 12,
  bytes: 4_000_000,
  open_candidates: 1,
  questions_kept: 25,
  backups_note: "Backups keep this file until they expire, up to 6 months.",
};

describe("deleting an original (M13 13d)", () => {
  it("the typed name must match, spaces at the ends aside, as the server checks it", () => {
    expect(nameMatches("  Mock test 3.pdf ", "Mock test 3.pdf")).toBe(true);
    expect(nameMatches("mock test 3.pdf", "Mock test 3.pdf")).toBe(false);
    expect(nameMatches("", "Mock test 3.pdf")).toBe(false);
  });

  it("lists what goes and says what stays", () => {
    expect(removedLines(preview)).toEqual([
      "The original file and every stored copy of it",
      "30 page pictures (with thumbnails and figure crops)",
      "The text of 12 pages",
      '1 candidate question still waiting for a decision (closed as "The source file was deleted")',
    ]);
    expect(
      removedLines({ ...preview, picture_files: 0, text_pages: 0, open_candidates: 0 }),
    ).toHaveLength(1);
    expect(keptText(preview)).toMatch(/^All 25 questions made from it stay\./);
    expect(keptText({ ...preview, questions_kept: 0 })).toMatch(/^No questions were made/);
  });

  it("says why it cannot be deleted now, and the server's refusals in words", () => {
    expect(cannotDeleteText(preview)).toBeNull();
    expect(cannotDeleteText({ ...preview, can_delete: false })).toMatch(
      /cannot be deleted right now/,
    );
    const refused = (code: string) => ({ error: { code, message: "", details: {} } }) as never;
    expect(purgeProblem(refused("INGEST_PURGE_NAME_MISMATCH"), 422)).toMatch(/does not match/);
    expect(purgeProblem(refused("INGEST_ALREADY_PURGED"), 409)).toMatch(/already deleted/);
    expect(purgeProblem(undefined, 404)).toMatch(/switched off/);
    expect(purgeProblem(refused("OTHER"), 500)).toBeNull();
  });
});
