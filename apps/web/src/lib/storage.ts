// Words for the Storage screen (G-10, M13-D2). The numbers are the server's: it counts, this only
// turns them into text.

import type { components } from "@qbank/api-client";

export type StorageReport = components["schemas"]["StorageOut"];
export type StorageFile = components["schemas"]["StorageFileOut"];

const KB = 1024;
const MB = KB * 1024;
const GB = MB * 1024;

function amount(value: number): string {
  // One decimal while the number is small, none once it is 10 or more ("1.5 MB", "12 MB").
  return value < 10 ? value.toFixed(1).replace(/\.0$/, "") : String(Math.round(value));
}

/** A size in bytes as people read it ("0 bytes", "850 bytes", "1.5 MB", "12 GB"). */
export function bytesText(bytes: number): string {
  if (bytes < KB) return `${bytes} ${bytes === 1 ? "byte" : "bytes"}`;
  // A size that rounds up to 1024 of one unit is written in the next unit ("1 MB", not "1024 KB").
  if (bytes / KB < 1023.5) return `${amount(bytes / KB)} KB`;
  if (bytes / MB < 1023.5) return `${amount(bytes / MB)} MB`;
  return `${amount(bytes / GB)} GB`;
}

function plural(count: number, one: string, many: string): string {
  return `${count} ${count === 1 ? one : many}`;
}

export const filesText = (count: number) => plural(count, "file", "files");
export const pagesText = (count: number) => plural(count, "page", "pages");
export const picturesText = (count: number) => plural(count, "picture", "pictures");

/** What kind of file it is. The server already shows an old Word file as DOCX. */
export function kindText(kind: string): string {
  return kind === "IMAGE" ? "Picture" : kind;
}

/** How many questions were made from a file, or a plain "none yet". */
export function questionsMadeText(count: number): string {
  return count === 0 ? "None yet" : String(count);
}

/**
 * A line saying that the page-picture total is too low, or an empty string when every page is
 * counted. Pages made before sizes were kept are measured once by a clean-up job.
 */
export function notCountedText(pagesNotCounted: number): string {
  if (pagesNotCounted === 0) return "";
  return (
    `${plural(pagesNotCounted, "page", "pages")} made before sizes were kept ` +
    `${pagesNotCounted === 1 ? "is" : "are"} not counted yet, so the page pictures total is a little low.`
  );
}

/** Set when the list holds fewer files than the coaching has, so the screen can say so. */
export function listCutText(report: Pick<StorageReport, "originals" | "files">): string {
  const shown = report.files.length;
  const all = report.originals.files;
  return shown < all ? `Showing the ${shown} largest of ${all} originals.` : "";
}
