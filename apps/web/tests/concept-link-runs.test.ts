import { describe, expect, it } from "vitest";

import {
  awaitedRunEnded,
  dollars,
  droppedText,
  estimateText,
  progressText,
  runState,
  type LinkRun,
} from "../src/lib/concept-link-runs";

describe("the words of a Suggest links run", () => {
  it("says why proposals were left out, and nothing when none were", () => {
    expect(droppedText({})).toBe("");
    expect(droppedText({ CYCLE: 3, REJECTED_BEFORE: 1, EXISTS: 0 })).toBe(
      "3 would have made a loop; 1 had been rejected before",
    );
    expect(droppedText({ SOMETHING_NEW: 2 })).toBe("2 something_new");
  });

  it("names the states and passes an unknown one through", () => {
    expect(runState("PARTIAL")).toBe("Finished, but some parts failed");
    expect(runState("ODD")).toBe("ODD");
  });

  it("shows dollars with sensible decimals", () => {
    expect(dollars(null)).toBe("unknown");
    expect(dollars("0.001500")).toBe("$0.0015");
    expect(dollars("0.250000")).toBe("$0.250");
    expect(dollars("12.5")).toBe("$12.50");
  });

  it("says what a run would do before it starts", () => {
    expect(
      estimateText({ discipline: "Physics", concepts: 60, batches: 3, estimate_usd: "0.4200" }),
    ).toBe(
      "60 concepts of Physics, 3 requests to the AI. At most $0.420; the real cost is usually lower.",
    );
    expect(
      estimateText({ discipline: "Physics", concepts: 1, batches: 1, estimate_usd: null }),
    ).toContain("no known price");
  });

  it("shows progress, with failures only when there are some", () => {
    const run = { batches_total: 5, batches_done: 2, batches_failed: 0 } as LinkRun;
    expect(progressText(run)).toBe("2 of 5 requests done");
    expect(progressText({ ...run, batches_failed: 1 })).toBe("2 of 5 requests done, 1 failed");
  });
});

describe("when the list of proposed links is read again", () => {
  const run = (state: string) => ({ state }) as LinkRun;

  it("reads it for a run that was over before it was ever seen running", () => {
    expect(awaitedRunEnded(true, [run("DONE")])).toBe(true);
  });

  it("waits while the run is going, and ignores old runs nobody is waiting for", () => {
    expect(awaitedRunEnded(true, [run("RUNNING"), run("DONE")])).toBe(false);
    expect(awaitedRunEnded(false, [run("DONE")])).toBe(false);
  });
});
