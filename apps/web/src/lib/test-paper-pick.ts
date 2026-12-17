/** Rank a visible bank page by seed and stable ID. This is reproducible, not cryptographic. */
export function pickForPaper<T extends { question_id: string }>(
  page: readonly T[],
  seed: string,
  count: number,
): T[] {
  const rank = (id: string) => {
    let h = 2166136261;
    for (const c of `${seed}\0${id}`) {
      h = Math.imul(h ^ c.charCodeAt(0), 16777619);
    }
    return h >>> 0;
  };
  return [...page]
    .sort(
      (a, b) =>
        rank(a.question_id) - rank(b.question_id) || a.question_id.localeCompare(b.question_id),
    )
    .slice(0, count);
}
