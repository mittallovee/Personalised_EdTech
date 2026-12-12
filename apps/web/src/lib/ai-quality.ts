// Words for the AI quality table (H-16). The numbers and the rules for what counts are the
// server's; this only turns them into text.

import type { components } from "@qbank/api-client";

export type QualityRow = components["schemas"]["QualityRowOut"];
export type QualityReport = components["schemas"]["QualityOut"];

const OPERATIONS: Record<string, string> = {
  TAG: "Tagging",
  SOLVE: "Solve",
  VERIFY: "Verify",
  TRANSLATE: "Translation",
};

export function operationName(operation: string): string {
  return OPERATIONS[operation] ?? operation;
}

/** Which prompt answered: its name and version, or "one-off instructions" typed for one run. */
export function promptName(
  row: Pick<QualityRow, "prompt_name" | "prompt_version" | "prompt_source">,
): string {
  if (row.prompt_name) {
    return row.prompt_version
      ? `${row.prompt_name} (version ${row.prompt_version})`
      : row.prompt_name;
  }
  return row.prompt_source === "ONE_OFF" ? "One-off instructions" : "Unknown prompt";
}

/** A share as text: "80%", or a dash when there was nothing to measure. */
export function percentText(percent: number | null): string {
  return percent === null ? "–" : `${percent}%`;
}

/** "12 of 15" under a share, so a small sample is visible at a glance. */
export function ofText(part: number, whole: number): string {
  return `${part} of ${whole}`;
}

/** A cost in US dollars with enough decimals for a cheap run. */
export function costText(usd: string | null): string {
  if (usd === null) return "–";
  const value = Number(usd);
  return value < 0.01 ? "$" + value.toFixed(4) : "$" + value.toFixed(3);
}

export function secondsText(seconds: string | null): string {
  return seconds === null ? "–" : `${seconds} s`;
}

function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}

/** What was left out of the table, in a sentence; empty when nothing was. */
export function leftOutText(
  report: Pick<QualityReport, "test_runs" | "cancelled_runs" | "unfinished_runs">,
): string {
  const parts: string[] = [];
  if (report.test_runs) parts.push(plural(report.test_runs, "test run", "test runs"));
  if (report.cancelled_runs) {
    parts.push(plural(report.cancelled_runs, "cancelled run", "cancelled runs"));
  }
  if (report.unfinished_runs) {
    parts.push(`${plural(report.unfinished_runs, "run", "runs")} still going`);
  }
  return parts.length ? `Left out: ${parts.join(", ")}.` : "";
}

export const COLUMN_HELP = {
  success: "Runs that finished with an answer, out of runs that finished.",
  applied:
    "For solve, verify and translation: of the runs that suggested a change, how many a person applied.",
  kept: "Of the fields the AI wrote (labels, or answer and solution), how many are still the same in the version first sent for review.",
} as const;
