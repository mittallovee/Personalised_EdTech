// Words and choices for the dataset copy screens (A-08, M13 13g). The server decides who may do
// what and refuses everyone else; this only picks the text and which button to offer.

import type { components } from "@qbank/api-client";

export type DatasetCopy = components["schemas"]["DatasetCopyOut"];

export const FLAG = "dataset_copy";

const STATES: Record<DatasetCopy["state"], string> = {
  REQUESTED: "Waiting for the source's Owner to approve",
  APPROVED: "Waiting for the receiving coaching's Owner to accept",
  ACCEPTED: "Accepted, starting soon",
  RUNNING: "Copying now",
  DONE: "Copied",
  FAILED: "Stopped; what it made is archived",
  DECLINED: "Declined",
};

export function stateText(copy: Pick<DatasetCopy, "state">): string {
  return STATES[copy.state];
}

const COUNTS: [key: string, one: string, many: string][] = [
  ["questions", "published question", "published questions"],
  ["syllabus_items", "syllabus item", "syllabus items"],
  ["concepts", "concept", "concepts"],
  ["concept_links", "concept link", "concept links"],
  ["exams", "exam name", "exam names"],
];

/** "12 published questions", "1 concept"…, in a fixed order; empty while nothing is counted. */
export function countLines(counts: DatasetCopy["counts"]): string[] {
  if (!counts) return [];
  return COUNTS.filter(([key]) => key in counts).map(([key, one, many]) => {
    const value = counts[key] ?? 0;
    return `${value} ${value === 1 ? one : many}`;
  });
}

/** The step this Owner can take now, if any. Platform admins only ask and watch. */
export function ownerStep(copy: DatasetCopy): "approve" | "accept" | null {
  if (copy.your_side === "source" && copy.state === "REQUESTED") return "approve";
  if (copy.your_side === "target" && copy.state === "APPROVED") return "accept";
  return null;
}

/** Whether this Owner may still say no. */
export function canDecline(copy: DatasetCopy): boolean {
  return ownerStep(copy) !== null;
}

/** Who the copy is with, from this Owner's side. The receiving side never learns the source. */
export function otherSideText(copy: DatasetCopy): string {
  if (copy.your_side === "source") return `Copy your published dataset into ${copy.target_name}`;
  if (copy.your_side === "target") return "A copied dataset offered to your coaching";
  return `${copy.source_name ?? "?"} → ${copy.target_name}`;
}

/** What a finished copy made, in words; empty while it has not finished. */
export function resultText(copy: Pick<DatasetCopy, "state" | "result">): string {
  const result = copy.result ?? {};
  if (copy.state === "FAILED") {
    const archived = Number(result["archived"] ?? 0);
    return `${archived} ${archived === 1 ? "draft was" : "drafts were"} archived. Ask again to retry.`;
  }
  if (copy.state !== "DONE") return "";
  const questions = (result["questions"] ?? {}) as Record<string, number>;
  const made = questions["questions_copied"] ?? 0;
  const skipped = questions["questions_skipped"] ?? 0;
  const tail = skipped ? `, ${skipped} skipped` : "";
  return `${made} ${made === 1 ? "question" : "questions"} copied as drafts${tail}.`;
}

/** The two coachings a platform admin picked can be asked about: different, both chosen. */
export function askProblem(source: string, target: string): string | null {
  if (!source || !target) return "Choose both coachings.";
  if (source === target) return "Choose two different coachings.";
  return null;
}
