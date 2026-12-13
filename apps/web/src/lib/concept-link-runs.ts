import type { components } from "@qbank/api-client";

export type LinkRun = components["schemas"]["LinkRunOut"];
export type LinkRunEstimate = components["schemas"]["LinkRunEstimate"];

/** Why a proposal was not saved, in words for a teacher (the API sends the code). */
const DROPPED: Record<string, string> = {
  UNKNOWN_ID: "named a concept that does not exist",
  NOT_IN_BATCH: "was about a concept that was not asked about",
  SELF: "linked a concept to itself",
  DUPLICATE: "was repeated",
  TOO_MANY: "was beyond the three allowed for a concept",
  BAD_ENTRY: "could not be read",
  NOT_ACTIVE: "involved a retired or merged concept",
  EXISTS: "was already a link",
  REJECTED_BEFORE: "had been rejected before",
  CYCLE: "would have made a loop",
  LIMIT: "would have passed a limit",
  REFUSED: "was refused by the rules",
};

/** "3 would have made a loop; 1 had been rejected before", or "" when nothing was left out. */
export function droppedText(dropped: Record<string, number>): string {
  return Object.entries(dropped)
    .filter(([, n]) => n > 0)
    .map(([code, n]) => `${n} ${DROPPED[code] ?? code.toLowerCase()}`)
    .join("; ");
}

const STATE: Record<string, string> = {
  RUNNING: "Running",
  DONE: "Finished",
  PARTIAL: "Finished, but some parts failed",
  FAILED: "Failed",
  CANCELLED: "Cancelled",
};

export const runState = (state: string): string => STATE[state] ?? state;

/** Whether the run this screen is waiting for is over, so the proposals should be read again.
 * A short run can be over the first time it is read. */
export const awaitedRunEnded = (awaiting: boolean, runs: LinkRun[]): boolean =>
  awaiting && !runs.some((run) => run.state === "RUNNING");

/** A dollar amount as the cost screens show it: "$0.0015", "$0.250", or "unknown". */
export function dollars(value: string | null): string {
  if (value === null) return "unknown";
  const n = Number(value);
  return n < 0.01 ? `$${n.toFixed(4)}` : `$${n.toFixed(n < 1 ? 3 : 2)}`;
}

/** What starting a run would do, said before anyone presses Start. */
export function estimateText(estimate: LinkRunEstimate): string {
  const parts = [
    `${estimate.concepts} ${estimate.concepts === 1 ? "concept" : "concepts"} of ${estimate.discipline}`,
    `${estimate.batches} ${estimate.batches === 1 ? "request" : "requests"} to the AI`,
  ];
  return estimate.estimate_usd === null
    ? `${parts.join(", ")}. The model has no known price, so the cost cannot be estimated.`
    : `${parts.join(", ")}. At most ${dollars(estimate.estimate_usd)}; the real cost is usually lower.`;
}

/** How far a run has got: "2 of 5 requests done, 1 failed". */
export function progressText(run: LinkRun): string {
  const base = `${run.batches_done} of ${run.batches_total} ${run.batches_total === 1 ? "request" : "requests"} done`;
  return run.batches_failed > 0 ? `${base}, ${run.batches_failed} failed` : base;
}
