import type { components } from "@qbank/api-client";

import type { Content } from "./question-content";
import { metadataOf } from "./question-metadata";

/**
 * Acting on many questions at once (D-17). The API decides what may be done to each question; this
 * only shapes what is asked and words what came back.
 */

export type BulkResults = components["schemas"]["BulkActionOut"];
export type LabelPatch = components["schemas"]["LabelPatchIn"];
export type BulkAction = "labels" | "submit" | "archive" | "restore";

/** The most questions one request may name. */
export const MAX_SELECTED = 100;

export const ACTION_LABEL: Record<BulkAction, string> = {
  labels: "Set labels",
  submit: "Send for review",
  archive: "Archive",
  restore: "Restore",
};

/**
 * The labels chosen in the label form, as the patch to send: only what was filled in. Other
 * concepts are added to each question's own, never put in their place. Null if nothing is chosen.
 */
export function labelPatch(draft: Content): LabelPatch | null {
  const chosen = Object.entries(metadataOf(draft)).filter(
    ([, value]) =>
      value !== undefined && value !== "" && !(Array.isArray(value) && value.length === 0),
  );
  if (chosen.length === 0) return null;
  return { ...Object.fromEntries(chosen), secondary_concepts_mode: "add" } as LabelPatch;
}

/** What to send after a preview: only the questions it said would change, as it saw them. */
export function toConfirm(preview: BulkResults): { id: string; if_match?: string }[] {
  return preview.results
    .filter((result) => result.outcome === "OK")
    .map((result) => (result.etag ? { id: result.id, if_match: result.etag } : { id: result.id }));
}

/** "78 will change, 22 skipped, 1 failed", or the same in the past tense. */
export function summary(results: BulkResults): string {
  const parts = [`${results.ok} ${results.dry_run ? "will change" : "changed"}`];
  if (results.skipped) parts.push(`${results.skipped} skipped`);
  if (results.failed) parts.push(`${results.failed} failed`);
  return parts.join(", ");
}
