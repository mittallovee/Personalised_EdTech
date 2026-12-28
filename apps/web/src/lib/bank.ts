import type { paths } from "@qbank/api-client";

/**
 * The bank screen's filters, turned into the query the API reads (F-01, F-02, F-03). The API
 * decides what each person may see and counts the matches; this only says what was asked for.
 */

export type BankQuery = NonNullable<paths["/api/v1/bank/questions"]["get"]["parameters"]["query"]>;

export type BankFilters = {
  words: string; // free text (search)
  subject: string;
  chapter: string;
  topic: string;
  concept: string; // a concept id: tagged with it, or with a concept merged into it
  difficulty: string; // "" or "1" … "10"
  bloom: string;
  format: string;
  language: string;
  state: string;
  pyq: boolean;
  solution: boolean;
  video: boolean;
  mine: boolean;
  archived: boolean;
  picture: boolean; // any picture in the question, its options or its solution
  variants: boolean; // has at least one variant (M14 14j)
  translatedTo: string; // "" or a language with a published translation in the family
  origin: string; // "" or ORIGINAL, MODIFIED, VARIANT, TRANSLATION
  flag: string; // "" or one flag's name (admins and the Owner only)
};

export const NO_FILTERS: BankFilters = {
  words: "",
  subject: "",
  chapter: "",
  topic: "",
  concept: "",
  difficulty: "",
  bloom: "",
  format: "",
  language: "",
  state: "",
  pyq: false,
  solution: false,
  video: false,
  mine: false,
  archived: false,
  picture: false,
  variants: false,
  translatedTo: "",
  origin: "",
  flag: "",
};

export const ORIGINS: readonly { value: string; label: string }[] = [
  { value: "ORIGINAL", label: "Original" },
  { value: "MODIFIED", label: "Modified from another" },
  { value: "VARIANT", label: "A variant" },
  { value: "TRANSLATION", label: "A translation" },
];

export const BLOOM_LEVELS: readonly { value: string; label: string }[] = [
  { value: "REMEMBER", label: "Remember" },
  { value: "UNDERSTAND", label: "Understand" },
  { value: "APPLY", label: "Apply" },
  { value: "ANALYZE", label: "Analyse" },
  { value: "EVALUATE", label: "Evaluate" },
  { value: "CREATE", label: "Create" },
];

/** The longest search the API accepts. */
export const MAX_WORDS = 200;

/** Whether anything narrows the list (the search words included). */
export function isFiltered(filters: BankFilters): boolean {
  return (Object.keys(NO_FILTERS) as (keyof BankFilters)[]).some(
    (key) => filters[key] !== NO_FILTERS[key],
  );
}

/**
 * The query for these filters. "Only mine" is the signed-in person as the author. A search sends
 * no cursor (the API ranks and does not page it) and asks for the most it shows.
 */
export function bankQuery(filters: BankFilters, myId: string, cursor: string | null): BankQuery {
  const words = filters.words.trim().slice(0, MAX_WORDS);
  const query: BankQuery = { limit: words ? 100 : 50 };
  if (words) query.q = words;
  else if (cursor) query.cursor = cursor;
  if (filters.subject) query.subject_id = [filters.subject];
  if (filters.chapter) query.chapter_id = [filters.chapter];
  if (filters.topic) query.topic_id = [filters.topic];
  if (filters.concept) query.concept_id = [filters.concept];
  if (filters.difficulty) query.difficulty = [Number(filters.difficulty)];
  if (filters.bloom) query.bloom_level = [filters.bloom];
  if (filters.format) query.question_type = [filters.format];
  if (filters.language) query.language = [filters.language];
  if (filters.state) query.state = [filters.state];
  if (filters.mine) query.author_id = [myId];
  if (filters.pyq) query.is_pyq = true;
  if (filters.solution) query.has_solution = true;
  if (filters.video) query.has_video = true;
  if (filters.archived) query.archived = true;
  if (filters.picture) query.has_picture = true;
  if (filters.variants) query.has_variants = true;
  if (filters.translatedTo) query.has_translation = filters.translatedTo;
  if (filters.origin) query.origin = [filters.origin as NonNullable<BankQuery["origin"]>[number]];
  if (filters.flag) query.flag = [filters.flag];
  return query;
}

/** The line above the results: how many match, and for a search whether more matched. */
export function countLine(total: number, searching: boolean, truncated: boolean): string {
  const noun = total === 1 ? "question" : "questions";
  if (!searching) return `${total} ${noun}`;
  if (truncated) return `The best ${total} matches are shown. Add a word or a filter to narrow it.`;
  return total === 1 ? "1 question matches" : `${total} questions match`;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

/** The concept a link asked for (`?concept=<id>`), or "" when there is none or it is not an id. */
export function conceptFromSearch(search: string): string {
  const value = new URLSearchParams(search).get("concept") ?? "";
  return UUID.test(value) ? value : "";
}

/** A flag's name as people read it: "no_answer" is "no answer". */
export function flagText(name: string): string {
  return name.replaceAll("_", " ");
}

/** A question's family in a few words, or "" when it stands alone. */
export function familyText(item: {
  family_size?: number;
  translation_count?: number;
  variant_count?: number;
}): string {
  const parts: string[] = [];
  const t = item.translation_count ?? 0;
  const v = item.variant_count ?? 0;
  if (t) parts.push(`${t} ${t === 1 ? "translation" : "translations"}`);
  if (v) parts.push(`${v} ${v === 1 ? "variant" : "variants"}`);
  return parts.join(", ");
}
