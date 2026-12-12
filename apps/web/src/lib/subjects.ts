import { api } from "@/lib/api";
import type { Node } from "@/lib/syllabus";

export type Subject = { id: string; label: string };

/** One page of the items of one kind. */
async function nodePage(
  kind: "CLASS" | "SUBJECT",
  cursor: string | null,
): Promise<{ items: Node[]; next: string | null }> {
  const result = await api().GET("/api/v1/taxonomy/nodes", {
    params: { query: { kind, limit: 100, ...(cursor ? { cursor } : {}) } },
  });
  if (!result.data) throw new Error("could not list the syllabus");
  return { items: result.data.data, next: result.data.page.next_cursor ?? null };
}

/** Every item of one kind, page by page. */
async function listNodes(kind: "CLASS" | "SUBJECT"): Promise<Node[]> {
  const all: Node[] = [];
  let cursor: string | null = null;
  do {
    const page: { items: Node[]; next: string | null } = await nodePage(kind, cursor);
    all.push(...page.items);
    cursor = page.next;
  } while (cursor);
  return all;
}

/** The active subjects to choose from, each named with its class ("Class 11 › Physics"). */
export async function loadSubjects(): Promise<Subject[]> {
  const classes = new Map((await listNodes("CLASS")).map((c) => [c.id, c.name]));
  return (await listNodes("SUBJECT"))
    .filter((s) => s.state === "ACTIVE")
    .map((s) => ({
      id: s.id,
      label: `${classes.get(s.parent_id ?? "") ?? "Class"} › ${s.name}`,
    }));
}
