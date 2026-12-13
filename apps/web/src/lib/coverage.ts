import type { components } from "@qbank/api-client";

/** The syllabus coverage map (Q-02). The API counts; this lays the counts out as a grid. */

export type Coverage = components["schemas"]["CoverageOut"];

export const LEVELS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] as const;

export type Row = { id: string; name: string; byLevel: number[]; total: number };

/** One row per concept, the thinnest first. `format` narrows to one question type. */
export function grid(found: Coverage, format: string): Row[] {
  const rows = new Map<string, Row>(
    found.concepts.map((c) => [
      c.id,
      { id: c.id, name: c.name, byLevel: LEVELS.map(() => 0), total: 0 },
    ]),
  );
  for (const cell of found.cells) {
    const row = rows.get(cell.concept_id);
    if (!row || (format && cell.question_type !== format)) continue;
    row.total += cell.questions;
    if (cell.difficulty !== null && cell.difficulty >= 1 && cell.difficulty <= 10) {
      const at = cell.difficulty - 1;
      row.byLevel[at] = (row.byLevel[at] ?? 0) + cell.questions;
    }
  }
  return [...rows.values()].sort((a, b) => a.total - b.total || a.name.localeCompare(b.name));
}

/** The question types that have any question, for the format choice. */
export function formats(found: Coverage): string[] {
  return [
    ...new Set(found.cells.flatMap((c) => (c.question_type ? [c.question_type] : []))),
  ].sort();
}
