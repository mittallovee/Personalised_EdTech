// M13 13d (G-10, M13-D4): words and checks for deleting an original for good. The server counts,
// checks the typed name again and does the deletion; this only explains and gates the button.

import type { components, ErrorResponse } from "@qbank/api-client";

export type PurgePreview = components["schemas"]["PurgePreviewOut"];

export const FLAG = "original_deletion";

/** True when the person typed the name the server will accept (it ignores spaces at the ends). */
export function nameMatches(typed: string, fileName: string): boolean {
  return typed.trim() === fileName;
}

function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}

/** What goes, one line each, for the warning. */
export function removedLines(preview: PurgePreview): string[] {
  const lines = ["The original file and every stored copy of it"];
  if (preview.picture_files > 0) {
    lines.push(
      `${plural(preview.picture_files, "page picture", "page pictures")} (with thumbnails and figure crops)`,
    );
  }
  if (preview.text_pages > 0) {
    lines.push(`The text of ${plural(preview.text_pages, "page", "pages")}`);
  }
  if (preview.open_candidates > 0) {
    lines.push(
      `${plural(preview.open_candidates, "candidate question", "candidate questions")} still waiting for a decision (closed as "The source file was deleted")`,
    );
  }
  return lines;
}

/** What stays, in one sentence. */
export function keptText(preview: PurgePreview): string {
  const questions =
    preview.questions_kept === 0
      ? "No questions were made from this file."
      : `All ${plural(preview.questions_kept, "question", "questions")} made from it stay.`;
  return `${questions} The file's name, size and who uploaded it stay in the list and the audit log.`;
}

/** Why the button is not offered, or null when it is. */
export function cannotDeleteText(preview: PurgePreview): string | null {
  return preview.can_delete
    ? null
    : "This file cannot be deleted right now: it is still being read, or its deletion was already asked for.";
}

/** The server's refusals in words. */
export function purgeProblem(error: ErrorResponse | undefined, status: number): string | null {
  if (status === 404) return "Deleting originals is switched off, or the file is no longer there.";
  switch (error?.error.code) {
    case "INGEST_PURGE_NAME_MISMATCH":
      return "The name does not match. Type the file's name exactly as shown.";
    case "INGEST_ALREADY_PURGED":
      return "This file was already deleted.";
    case "INGEST_PURGE_BUSY":
      return "This file is still being read. Try again when it is ready.";
    default:
      return null;
  }
}
