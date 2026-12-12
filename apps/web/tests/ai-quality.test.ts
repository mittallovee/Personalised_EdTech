import { describe, expect, it } from "vitest";

import {
  costText,
  leftOutText,
  ofText,
  operationName,
  percentText,
  promptName,
  secondsText,
} from "../src/lib/ai-quality";

describe("the AI quality table's words", () => {
  it("names the operations and passes an unknown one through", () => {
    expect(operationName("TAG")).toBe("Tagging");
    expect(operationName("TRANSLATE")).toBe("Translation");
    expect(operationName("NEW_THING")).toBe("NEW_THING");
  });

  it("names the prompt with its version, or says it was one-off", () => {
    expect(promptName({ prompt_name: "Solve", prompt_version: 3, prompt_source: "COACHING" })).toBe(
      "Solve (version 3)",
    );
    expect(promptName({ prompt_name: null, prompt_version: null, prompt_source: "ONE_OFF" })).toBe(
      "One-off instructions",
    );
    expect(promptName({ prompt_name: null, prompt_version: null, prompt_source: "PLATFORM" })).toBe(
      "Unknown prompt",
    );
  });

  it("shows a share, or a dash when there is nothing to measure", () => {
    expect(percentText(80)).toBe("80%");
    expect(percentText(0)).toBe("0%");
    expect(percentText(null)).toBe("–");
    expect(ofText(12, 15)).toBe("12 of 15");
  });

  it("shows cost and time with sensible decimals", () => {
    expect(costText(null)).toBe("–");
    expect(costText("0.001500")).toBe("$0.0015");
    expect(costText("0.250000")).toBe("$0.250");
    expect(secondsText("2.5")).toBe("2.5 s");
    expect(secondsText(null)).toBe("–");
  });

  it("says what was left out, and nothing when nothing was", () => {
    expect(leftOutText({ test_runs: 0, cancelled_runs: 0, unfinished_runs: 0 })).toBe("");
    expect(leftOutText({ test_runs: 1, cancelled_runs: 2, unfinished_runs: 3 })).toBe(
      "Left out: 1 test run, 2 cancelled runs, 3 runs still going.",
    );
    expect(leftOutText({ test_runs: 0, cancelled_runs: 0, unfinished_runs: 1 })).toBe(
      "Left out: 1 run still going.",
    );
  });
});
