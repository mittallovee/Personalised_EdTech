import type { components } from "@qbank/api-client";

/** Past-paper trends (Q-04). The API counts; this only words and shades what came back. */

export type Trends = components["schemas"]["TrendsOut"];
export type TrendWeight = components["schemas"]["TrendWeight"];

export type Cell = { year: number; questions: number; share: number };

/** One row's cells, one for every year, with its share of that year's questions (0 to 100). */
export function cells(row: TrendWeight, years: Trends["years"]): Cell[] {
  const counts = new Map(row.counts.map((c) => [c.year, c.questions]));
  return years.map(({ year, questions: total }) => {
    const questions = counts.get(year) ?? 0;
    return { year, questions, share: total ? Math.round((questions * 100) / total) : 0 };
  });
}

/** What a cell reads: nothing for a year without any. */
export function cellText(cell: Cell): string {
  return cell.questions === 0 ? "–" : `${cell.questions} (${cell.share}%)`;
}
