import { api } from "@/lib/api";
import { bySubjectName, type SubjectByName } from "@/lib/paper";
import type { Node } from "@/lib/syllabus";

/** M15 15b. The syllabus the paper creator chooses from: subjects by name, each in its classes. */

export type { SubjectByName };

export type Chapter = { id: string; name: string; subjectId: string };

async function page(
  kind: "CLASS" | "SUBJECT" | "CHAPTER",
  parent: string | undefined,
  cursor: string | null,
): Promise<{ items: Node[]; next: string | null }> {
  const result = await api().GET("/api/v1/taxonomy/nodes", {
    params: {
      query: {
        kind,
        limit: 100,
        ...(parent ? { parent_id: parent } : {}),
        ...(cursor ? { cursor } : {}),
      },
    },
  });
  if (!result.data) throw new Error("could not list the syllabus");
  return { items: result.data.data, next: result.data.page.next_cursor ?? null };
}

async function every(kind: "CLASS" | "SUBJECT" | "CHAPTER", parent?: string): Promise<Node[]> {
  const all: Node[] = [];
  let cursor: string | null = null;
  do {
    const found: { items: Node[]; next: string | null } = await page(kind, parent, cursor);
    all.push(...found.items);
    cursor = found.next;
  } while (cursor);
  return all.filter((n) => n.state === "ACTIVE");
}

export async function loadSubjectsByName(): Promise<SubjectByName[]> {
  const [classes, subjects] = await Promise.all([every("CLASS"), every("SUBJECT")]);
  return bySubjectName(classes, subjects);
}

export async function loadChapters(subjectIds: string[]): Promise<Chapter[]> {
  const lists = await Promise.all(subjectIds.map((id) => every("CHAPTER", id)));
  return lists.flatMap((nodes, i) =>
    nodes.map((n) => ({ id: n.id, name: n.name, subjectId: subjectIds[i]! })),
  );
}
