import { describe, expect, it } from "vitest";

import {
  ROLES,
  keyButtonLabel,
  keyUseText,
  pairingText,
  pairingTone,
  roleText,
  skippedText,
  summaryText,
  whoPlaced,
} from "../src/lib/ingest-groups";

const summary = (changes: Partial<Parameters<typeof summaryText>[0]> = {}) => ({
  questions: 8,
  matched: 5,
  conflict: 0,
  ambiguous: 0,
  none: 0,
  unmatched_key_lines: [],
  ...changes,
});

describe("papers, answer keys and solutions: the words", () => {
  it("names every role", () => {
    expect(ROLES.map(roleText)).toEqual([
      "Questions",
      "Answer key",
      "Solutions",
      "Questions with answers",
      "Something else",
    ]);
  });

  it("says who placed a file", () => {
    expect(whoPlaced("AI")).toBe("Placed by the AI");
    expect(whoPlaced("PERSON")).toBe("Placed by a person");
  });

  it("describes each way a question can match, and how loudly to show it", () => {
    expect(pairingText("MATCHED")).toBe("Matches a line of the answer key");
    expect(pairingText("CONFLICT")).toBe("The key disagrees with the page");
    expect(pairingText("AMBIGUOUS")).toContain("Not clear");
    expect(pairingText("NONE")).toContain("No line");
    expect(pairingTone("MATCHED")).toBe("ok");
    expect(pairingTone("CONFLICT")).toBe("look");
    expect(pairingTone("AMBIGUOUS")).toBe("look");
    expect(pairingTone("NONE")).toBe("quiet");
  });

  it("sums up a group in one sentence, naming only what is there", () => {
    expect(summaryText(summary())).toBe("5 of 8 questions matched.");
    expect(summaryText(summary({ conflict: 1, ambiguous: 2, none: 3 }))).toBe(
      "5 of 8 questions matched, 1 conflict, 2 unclear, 3 without a key line.",
    );
    expect(summaryText(summary({ conflict: 2 }))).toContain("2 conflicts");
    expect(summaryText(summary({ questions: 0, matched: 0 }))).toBe(
      "No questions in this group yet.",
    );
  });

  it("explains why a question was left when the key was used", () => {
    expect(skippedText("CONFLICT")).toContain("look at it yourself");
    expect(skippedText("PAGE_HAS_ITS_OWN_ANSWER")).toBe("The page already printed an answer.");
    expect(skippedText("SOMETHING_NEW")).toBe("Left for a person to look at.");
    expect(skippedText(null)).toBe("");
  });

  it("says what a preview or a run did", () => {
    expect(keyUseText({ dry_run: true, applied: 0, would_apply: 0, skipped: 3 })).toContain(
      "Nothing to fill in",
    );
    expect(keyUseText({ dry_run: true, applied: 0, would_apply: 1, skipped: 2 })).toBe(
      "The key's answer would be filled in for 1 question; 2 left for you.",
    );
    expect(keyUseText({ dry_run: false, applied: 4, would_apply: 0, skipped: 0 })).toBe(
      "The key's answer was filled in for 4 questions; 0 left for you.",
    );
  });

  it("puts the key's answer on the button when there is one", () => {
    expect(keyButtonLabel({ answer_text: " C " })).toBe("Use the key's answer (C)");
    expect(keyButtonLabel({ answer_text: null })).toBe("Use the key's answer");
    expect(keyButtonLabel(null)).toBe("Use the key's answer");
  });
});
