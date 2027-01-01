import type { components, ErrorResponse } from "@qbank/api-client";

/**
 * The test paper creator (M15 15b, J-01): presets, the request and the words on the screen. The
 * API draws, checks and saves; this only builds what to ask for and explains what came back.
 */

type Node = components["schemas"]["NodeOut"];

export type PatternBody = components["schemas"]["PatternIn"];
export type SaveBody = components["schemas"]["SavePatternIn"];
export type SwapBody = components["schemas"]["SwapIn"];
export type PatternDraw = components["schemas"]["PatternDrawOut"];
export type PatternPick = components["schemas"]["PatternPickOut"];
export type Shortage = components["schemas"]["ShortageOut"];
export type PaperText = components["schemas"]["PaperQuestionOut"];

/** The previewed questions read so far, by question; "failed": asked for and not got. */
export type PaperTexts = Partial<Record<string, PaperText | "failed">>;

/** Which of ``ids`` still have to be read. */
export function missingTexts(texts: PaperTexts, ids: string[]): string[] {
  return ids.filter((id) => texts[id] === undefined || texts[id] === "failed");
}

/** ``texts`` with the answer for ``asked``: those ``found`` does not name have failed, and with
 * no answer yet they are forgotten, so that they show as loading. */
export function withTexts(
  texts: PaperTexts,
  asked: string[],
  found: PaperText[] | undefined,
): PaperTexts {
  const next = { ...texts };
  for (const id of asked) {
    if (found === undefined) delete next[id];
    else next[id] = found.find((q) => q.master_id === id) ?? "failed";
  }
  return next;
}

/** ``attempt``: how many of the section's questions a student answers; empty means all. */
export type RowForm = {
  type: string;
  count: string;
  right: string;
  wrong: string;
  attempt: string;
};

export type Preset = { key: string; label: string; rows: RowForm[]; note?: string };

const row = (
  type: string,
  count: number,
  right: number,
  wrong: number,
  attempt?: number,
): RowForm => ({
  type,
  count: String(count),
  right: String(right),
  wrong: String(wrong),
  attempt: attempt ? String(attempt) : "",
});

/** The question types a pattern row can ask for. */
export const ROW_TYPES: { key: string; label: string }[] = [
  { key: "SCQ", label: "Single correct" },
  { key: "MULTI_CORRECT", label: "One or more correct" },
  { key: "INTEGER", label: "Integer" },
  { key: "SINGLE_DIGIT", label: "Single digit" },
  { key: "NUMERICAL", label: "Numerical" },
  { key: "MATCHING", label: "Matching" },
  { key: "ASSERTION_REASON", label: "Assertion and reason" },
  { key: "MULTIPLE_STATEMENT", label: "Statements" },
];

export function typeLabel(key: string): string {
  return ROW_TYPES.find((t) => t.key === key)?.label ?? key;
}

// JEE Advanced, per subject, from the official papers (design note §4).
const ADVANCED: Record<string, RowForm[]> = {
  "2026-1": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 4, 4, -1),
    row("NUMERICAL", 4, 4, 0),
    row("MATCHING", 4, 4, -1),
  ],
  "2026-2": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 5, 4, -1),
    row("NUMERICAL", 5, 4, 0),
    row("NUMERICAL", 4, 2, 0),
  ],
  "2025-1": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 3, 4, -2),
    row("NUMERICAL", 6, 4, 0),
    row("MATCHING", 3, 4, -1),
  ],
  "2025-2": [row("SCQ", 4, 3, -1), row("MULTI_CORRECT", 4, 4, -2), row("NUMERICAL", 8, 4, 0)],
  "2024-1": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 3, 4, -2),
    row("INTEGER", 6, 4, 0),
    row("MATCHING", 4, 3, -1),
  ],
  "2024-2": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 3, 4, -2),
    row("INTEGER", 6, 4, 0),
    row("NUMERICAL", 4, 3, 0),
  ],
  "2023-1": [
    row("MULTI_CORRECT", 3, 4, -2),
    row("SCQ", 4, 3, -1),
    row("INTEGER", 6, 4, 0),
    row("MATCHING", 4, 3, -1),
  ],
  "2023-2": [
    row("SCQ", 4, 3, -1),
    row("MULTI_CORRECT", 3, 4, -2),
    row("INTEGER", 6, 4, 0),
    row("NUMERICAL", 4, 3, 0),
  ],
  "2022-1": [row("NUMERICAL", 8, 3, 0), row("MULTI_CORRECT", 6, 4, -2), row("MATCHING", 4, 3, -1)],
  "2022-2": [row("SINGLE_DIGIT", 8, 3, -1), row("MULTI_CORRECT", 6, 4, -2), row("SCQ", 4, 3, -1)],
  "2021-1": [
    row("SCQ", 4, 3, -1),
    row("NUMERICAL", 6, 2, 0),
    row("MULTI_CORRECT", 6, 4, -2),
    row("INTEGER", 3, 4, 0),
  ],
  "2021-2": [
    row("MULTI_CORRECT", 6, 4, -2),
    row("NUMERICAL", 6, 2, 0),
    row("SCQ", 4, 3, -1),
    row("INTEGER", 3, 4, 0),
  ],
  "2020-1": [row("SCQ", 6, 3, -1), row("MULTI_CORRECT", 6, 4, -2), row("NUMERICAL", 6, 4, 0)],
  "2020-2": [
    row("SINGLE_DIGIT", 6, 3, -1),
    row("MULTI_CORRECT", 6, 4, -2),
    row("NUMERICAL", 6, 4, 0),
  ],
};

const UNTIL = "until the bank has linked questions they are drawn as ordinary ones.";
const PAIRS = `Its last section is numerical questions in pairs on one paragraph; ${UNTIL}`;
const STEMS = `Section 2 is three question stems with two numerical questions each; ${UNTIL}`;

/** Papers whose sections share a paragraph or a question stem, which the bank cannot pair yet. */
const NOTES: Record<string, string> = {
  "2026-2": PAIRS,
  "2024-2": PAIRS,
  "2023-2": PAIRS,
  "2021-1": STEMS,
  "2021-2": `Section 2 is three question stems with two numerical questions each, and section 3 is two paragraphs with two single correct questions each; ${UNTIL}`,
};

function advanced(year: string): Preset[] {
  const one = ADVANCED[`${year}-1`]!;
  const two = ADVANCED[`${year}-2`]!;
  const [noteOne, noteTwo] = [NOTES[`${year}-1`], NOTES[`${year}-2`]];
  const both = [noteOne && `Paper 1: ${noteOne}`, noteTwo && `Paper 2: ${noteTwo}`]
    .filter(Boolean)
    .join(" ");
  return [
    {
      key: `ADV-${year}-1`,
      label: `JEE Advanced ${year}, Paper 1`,
      rows: one,
      ...(noteOne ? { note: noteOne } : {}),
    },
    {
      key: `ADV-${year}-2`,
      label: `JEE Advanced ${year}, Paper 2`,
      rows: two,
      ...(noteTwo ? { note: noteTwo } : {}),
    },
    {
      key: `ADV-${year}-12`,
      label: `JEE Advanced ${year}, both papers`,
      rows: [...one, ...two],
      ...(both ? { note: both } : {}),
    },
  ];
}

// Checked against NTA's information bulletins (JEE Main 2021, 2023 and 2027; NEET 2023 and 2026)
// on 2026-12-28. JEE Main's integer answers are whole numbers typed in, rounded to the nearest one.
const CHOOSE = "Students answer 5 of the 10 integer questions.";

/** Ready-made patterns, per subject (M15-D1). Changing any row makes the pattern "Custom". */
export const PRESETS: Preset[] = [
  {
    key: "MAIN-2025",
    label: "JEE Main 2025-27",
    rows: [row("SCQ", 20, 4, -1), row("INTEGER", 5, 4, -1)],
  },
  {
    key: "MAIN-2022",
    label: "JEE Main 2022-24",
    rows: [row("SCQ", 20, 4, -1), row("INTEGER", 10, 4, -1, 5)],
    note: CHOOSE,
  },
  {
    key: "MAIN-2021",
    label: "JEE Main 2021",
    rows: [row("SCQ", 20, 4, -1), row("INTEGER", 10, 4, 0, 5)],
    note: `${CHOOSE} In 2021 a wrong integer answer lost no marks.`,
  },
  {
    key: "NEET-2025",
    label: "NEET 2025-26",
    rows: [row("SCQ", 45, 4, -1)],
    note: "Biology has 90 questions in the real paper (Botany and Zoology); the bank has no Biology yet.",
  },
  {
    key: "NEET-2021",
    label: "NEET 2021-24",
    rows: [row("SCQ", 35, 4, -1), row("SCQ", 15, 4, -1, 10)],
    note: "Students answer 10 of the 15 questions in the second section. Biology was Botany and Zoology, 50 each.",
  },
  ...["2026", "2025", "2024", "2023", "2022", "2021", "2020"].flatMap(advanced),
];

export const CUSTOM = "CUSTOM";

/** The screen's paper levels: percent easy (1-3), middle (4-6), hard (7-10) (M15-D3). */
export const LEVELS: Record<string, [number, number, number]> = {
  EASY: [60, 30, 10],
  MEDIUM: [30, 50, 20],
  HARD: [10, 40, 50],
};

export type SubjectChoice = {
  /** The subject's ids under the chosen classes (one subject node per class). */
  subjectIds: string[];
  /** Empty: the full syllabus. */
  chapterIds: string[];
  /** Numbers typed for some chapters, as typed. */
  counts: Record<string, string>;
  /** False when "Full syllabus" is unticked: then no chapter is a mistake, not every chapter. */
  full?: boolean;
};

export type PaperForm = {
  name: string;
  rows: RowForm[];
  subjects: SubjectChoice[];
  mix: [string, string, string] | null;
  sources: string[];
  leaveOutUsed: boolean;
  otherChapters: boolean;
  nearDifficulty: boolean;
  seed: string;
};

function whole(text: string, low: number, high: number): number | null {
  const value = text.trim();
  if (!/^-?\d{1,10}$/.test(value)) return null;
  const n = Number(value);
  return n >= low && n <= high ? n : null;
}

/** How many questions each subject has, from the rows (0 when a row is not a number yet). */
export function perSubject(rows: RowForm[]): number {
  return rows.reduce((sum, r) => sum + (whole(r.count, 0, 200) ?? 0), 0);
}

/** "How many are still to be placed" for one subject: its total less the typed chapter numbers. */
export function stillToPlace(rows: RowForm[], choice: SubjectChoice): number {
  const typed = choice.chapterIds.reduce(
    (sum, id) => sum + (whole(choice.counts[id] ?? "", 0, 200) ?? 0),
    0,
  );
  return perSubject(rows) - typed;
}

/** The request for the form, or a sentence saying what to fix first. */
export function patternBody(form: PaperForm): PatternBody | string {
  if (form.rows.length === 0) return "Add at least one row of questions.";
  const rows: PatternBody["rows"] = [];
  for (const r of form.rows) {
    const count = whole(r.count, 0, 200);
    const right = whole(r.right, 0, 20);
    const wrong = whole(r.wrong, -20, 0);
    if (count === null) return "A row's number of questions must be a whole number from 0 to 200.";
    if (right === null) return "Marks for a right answer must be a whole number from 0 to 20.";
    if (wrong === null) return "Marks for a wrong answer must be 0 or a negative whole number.";
    const attempt = r.attempt.trim() ? whole(r.attempt, 1, 200) : undefined;
    if (attempt === null || (attempt !== undefined && attempt > count))
      return "A row's number to answer must be from 1 to its number of questions, or empty.";
    rows.push({
      question_type: r.type,
      count,
      marks_correct: right,
      marks_wrong: wrong,
      attempt,
    });
  }
  const total = rows.reduce((sum, r) => sum + r.count, 0);
  if (total === 0) return "The paper needs at least one question.";
  if (form.subjects.length === 0) return "Choose at least one subject.";
  if (form.subjects.length > 4) return "A paper can have at most four subjects.";
  if (total * form.subjects.length > 200) return "A paper can have at most 200 questions.";
  const groups: PatternBody["groups"] = [];
  for (const s of form.subjects) {
    if (s.subjectIds.length === 0) return "Choose a class for every subject.";
    if (s.full === false && s.chapterIds.length === 0)
      return "Choose at least one chapter, or tick Full syllabus.";
    const chapter_counts: Record<string, number> = {};
    for (const id of s.chapterIds) {
      const text = s.counts[id]?.trim() ?? "";
      if (!text) continue;
      const n = whole(text, 0, 200);
      if (n === null) return "A chapter's number must be a whole number.";
      chapter_counts[id] = n;
    }
    if (stillToPlace(form.rows, s) < 0)
      return "The chapters' numbers add up to more than the subject's total.";
    groups.push({ subject_ids: s.subjectIds, chapter_ids: s.chapterIds, chapter_counts });
  }
  const body: PatternBody = {
    rows,
    groups,
    sources: form.sources,
    leave_out_used: form.leaveOutUsed,
    other_chapters: form.otherChapters,
    near_difficulty: form.nearDifficulty,
  };
  if (form.mix) {
    const [easy, middle, hard] = form.mix.map((t) => whole(t, 0, 100));
    if (easy == null || middle == null || hard == null)
      return "Each difficulty share is a whole percent.";
    if (easy + middle + hard !== 100) return "The easy, middle and hard shares must add up to 100.";
    body.mix = { easy, middle, hard };
  }
  if (form.seed.trim()) {
    const seed = whole(form.seed, 0, 2 ** 31);
    if (seed === null) return "The seed is a whole number (leave it empty for a new paper).";
    body.seed = seed;
  }
  return body;
}

/**
 * The choices a preview was made from. When they differ from the screen's, the preview is out of
 * date: saving it would record a pattern the questions were not drawn for.
 */
export function recipeKey(form: PaperForm): string {
  return JSON.stringify(patternBody(form));
}

const BANDS: Record<string, string> = {
  EASY: "easy",
  MIDDLE: "middle",
  HARD: "hard",
  ANY: "any difficulty",
};

/** One line for each place the bank could not fill. */
export function shortageText(
  s: Shortage,
  rows: RowForm[],
  subjectName: (group: number) => string,
  chapterName: (id: string) => string,
): string {
  const type = typeLabel(rows[s.row]?.type ?? "").toLowerCase();
  const what = `${s.short} ${BANDS[s.band] ?? s.band} ${type}`;
  return `${subjectName(s.group)}, ${chapterName(s.chapter_id)}: ${what} question${s.short === 1 ? "" : "s"} short.`;
}

/** Why a pick is not what its place asked for, or null. */
export function borrowedText(p: PatternPick, chapterName: (id: string) => string): string | null {
  if (p.borrowed === "OTHER_CHAPTER" && p.wanted_chapter_id) {
    return `Taken from this chapter because ${chapterName(p.wanted_chapter_id)} ran short.`;
  }
  if (p.borrowed === "NEAR_DIFFICULTY")
    return `A nearby difficulty: the ${BANDS[p.band]} ones ran short.`;
  return null;
}

/** What went wrong, in words, for the codes this screen can meet. */
export function paperProblem(error: ErrorResponse | undefined, status: number): string | null {
  if (status === 404) return "The test builder is switched off.";
  switch (error?.error.code) {
    case "BANK_TOO_SMALL":
      return "The bank cannot fill every place. Preview to see what is short, then allow borrowing or change the pattern.";
    case "TEST_NO_OTHER_QUESTION":
      return "There is no other question for this place.";
    case "TEST_PATTERN_INVALID":
    case "TEST_TOO_LARGE":
      return error.error.message;
    default:
      return null;
  }
}

export function printLink(
  id: string,
  kind: "paper" | "solutions" | "booklet",
  format: "print" | "word" = "print",
): string {
  const base = `/api/v1/quick-tests/${encodeURIComponent(id)}/${format}`;
  if (kind === "solutions") return `${base}?solutions=true`;
  if (kind === "booklet") return `${base}?solutions_only=true`;
  return base;
}

export type SubjectByName = {
  name: string;
  /** The same subject under each class that has it, in class order. */
  classes: { classId: string; className: string; subjectId: string }[];
};

/** Physics in Class 11 and Physics in Class 12 are one choice with two classes. */
export function bySubjectName(classes: Node[], subjects: Node[]): SubjectByName[] {
  const names = new Map(classes.map((c) => [c.id, c.name]));
  const order = new Map(classes.map((c, i) => [c.id, i]));
  const found = new Map<string, SubjectByName>();
  for (const s of subjects) {
    const key = s.name.trim().toLowerCase();
    const entry = found.get(key) ?? { name: s.name.trim(), classes: [] };
    entry.classes.push({
      classId: s.parent_id ?? "",
      className: names.get(s.parent_id ?? "") ?? "Class",
      subjectId: s.id,
    });
    found.set(key, entry);
  }
  for (const entry of found.values()) {
    entry.classes.sort((a, b) => (order.get(a.classId) ?? 0) - (order.get(b.classId) ?? 0));
  }
  return [...found.values()].sort((a, b) => a.name.localeCompare(b.name));
}
