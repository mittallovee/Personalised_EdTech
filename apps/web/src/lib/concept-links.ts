import type { components } from "@qbank/api-client";

export type Link = components["schemas"]["LinkOut"];
export type MergeReport = components["schemas"]["MergeReport"];

/** "1 question" / "3 questions". */
function count(n: number, one: string, many: string): string {
  return `${n} ${n === 1 ? one : many}`;
}

/**
 * The links around one concept, split the way a person reads them: what to learn first (links
 * where this concept is the one that needs something) and what this concept leads to.
 */
export function splitLinks(conceptId: string, links: Link[]): { first: Link[]; leadsTo: Link[] } {
  return {
    first: links.filter((l) => l.dependent.id === conceptId),
    leadsTo: links.filter((l) => l.prerequisite.id === conceptId),
  };
}

/** The other end of a link, as seen from `conceptId`. */
export function otherEnd(conceptId: string, link: Link): Link["prerequisite"] {
  return link.prerequisite.id === conceptId ? link.dependent : link.prerequisite;
}

/** What a merge preview says will happen, in plain sentences (one per line). */
export function mergeLines(report: MergeReport): string[] {
  const lines = [
    `"${report.source_name}" will point to "${report.target_name}" from now on.`,
    report.aliases_added.length > 0
      ? `"${report.target_name}" gains the ${count(report.aliases_added.length, "name", "names")}: ${report.aliases_added.join(", ")}.`
      : `"${report.target_name}" gains no new names.`,
    `${count(report.links_moved, "prerequisite link moves", "prerequisite links move")} to "${report.target_name}".`,
  ];
  if (report.links_dropped > 0) {
    lines.push(
      `${count(report.links_dropped, "link is", "links are")} left out because "${report.target_name}" already has it, or it would link a concept to itself.`,
    );
  }
  if (report.redirected_before > 0) {
    lines.push(
      `${count(report.redirected_before, "earlier merge now points", "earlier merges now point")} straight to "${report.target_name}".`,
    );
  }
  lines.push(
    report.questions_tagged > 0
      ? `${count(report.questions_tagged, "question carries", "questions carry")} "${report.source_name}": saved versions are not changed, and searching for either concept finds them.`
      : `No question carries "${report.source_name}".`,
  );
  return lines;
}
