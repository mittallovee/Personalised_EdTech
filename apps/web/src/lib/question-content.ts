/**
 * Helpers for a question's content (schema version 1, ADR-0016) as the editor changes it. They
 * only build and change the JSON; what is wrong with it is decided by the server's findings.
 */

export type Block = Record<string, unknown> & { kind?: unknown };
export type Content = Record<string, unknown>;

export type Format = { value: string; label: string; hint: string };

/** The eight formats an author can start (the ninth, passage-based, is shared context: 3h). */
export const FORMATS: Format[] = [
  { value: "SCQ", label: "Single correct", hint: "Four options, one is right" },
  {
    value: "MULTI_CORRECT",
    label: "Multiple correct",
    hint: "Four options, one or more are right",
  },
  { value: "INTEGER", label: "Integer", hint: "A whole number from 0 to 999" },
  { value: "SINGLE_DIGIT", label: "Single digit", hint: "A whole number from 0 to 9" },
  { value: "NUMERICAL", label: "Numerical", hint: "A value or a range, two decimal places" },
  { value: "MATCHING", label: "Matching", hint: "Match List I to List II, four options" },
  {
    value: "ASSERTION_REASON",
    label: "Assertion–reason",
    hint: "An assertion, a reason, four options",
  },
  { value: "MULTIPLE_STATEMENT", label: "Multiple statement", hint: "Statements, four options" },
];

export const formatLabel = (type: unknown): string =>
  FORMATS.find((format) => format.value === type)?.label ?? "Unknown format";

export const paragraph = (text = ""): Block => ({ kind: "paragraph", text });

const OPTION_IDS = ["A", "B", "C", "D"];
const textOptions = (): Block[] => OPTION_IDS.map((id) => ({ id, content: [paragraph()] }));

/**
 * The content of a new question of ``type``: an empty stem and the parts its format needs, so
 * the findings say at once what is still to be written. Nothing here is an answer.
 */
export function emptyContent(type: string, language = "en"): Content {
  const content: Content = {
    schema_version: 1,
    question_type: type,
    language,
    stem: [paragraph()],
  };
  switch (type) {
    case "SCQ":
    case "MULTI_CORRECT":
      content.options = textOptions();
      break;
    case "ASSERTION_REASON":
      content.assertion = [paragraph()];
      content.reason = [paragraph()];
      content.options = textOptions();
      break;
    case "MULTIPLE_STATEMENT":
      content.statements = ["S1", "S2"].map((id) => ({ id, content: [paragraph()] }));
      content.options = textOptions();
      break;
    case "MATCHING":
      content.left = ["L1", "L2"].map((id) => ({ id, content: [paragraph()] }));
      content.right = ["R1", "R2"].map((id) => ({ id, content: [paragraph()] }));
      content.options = OPTION_IDS.map((id) => ({ id, mapping: {} }));
      break;
    default:
      break; // integer, single digit and numerical have no parts besides the answer
  }
  return content;
}

/** A list of blocks with the block at ``index`` replaced; the list is returned unchanged if
 *  ``index`` is outside it. */
export function replaceBlock(blocks: Block[], index: number, block: Block): Block[] {
  if (index < 0 || index >= blocks.length) return blocks;
  return blocks.map((existing, i) => (i === index ? block : existing));
}

export function removeBlock(blocks: Block[], index: number): Block[] {
  return blocks.filter((_, i) => i !== index);
}

/** The blocks of a field, or an empty list when it is missing or not a list. */
export function blocksOf(value: unknown): Block[] {
  return Array.isArray(value)
    ? value.filter((b): b is Block => typeof b === "object" && b !== null && !Array.isArray(b))
    : [];
}

/** A copy of ``content`` with one field set (the original is not changed). */
export function withField(content: Content, field: string, value: unknown): Content {
  return { ...content, [field]: value };
}

/** "Saved 10:42" in the person's own time zone. */
export function savedLabel(at: Date): string {
  return `Saved ${at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`;
}

export type Option = { id: string; content: Block[] };

/** The options of a content that has them (single and multiple correct, assertion-reason,
 *  multiple statement), read defensively: anything that is not an option is left out. */
export function optionsOf(content: Content): Option[] {
  const raw = Array.isArray(content.options) ? content.options : [];
  return raw.filter(isOption).map((o) => ({ id: o.id, content: blocksOf(o.content) }));
}

/**
 * A copy of ``content`` with the blocks of the option with id ``optionId`` replaced. The option is
 * found by its id, not by its place in the list shown on screen: a saved draft may hold an entry
 * that is not an option (it is not shown), and that must not take the edit.
 */
export function setOptionContent(content: Content, optionId: string, blocks: Block[]): Content {
  const raw = Array.isArray(content.options) ? content.options : [];
  if (!raw.some((o) => isOption(o) && o.id === optionId)) return content;
  const options = raw.map((o) =>
    isOption(o) && o.id === optionId ? { ...o, content: blocks } : o,
  );
  return withField(content, "options", options);
}

/** The mistake a wrong option targets (Q-05), or "" when none is written. */
export function misconceptionOf(content: Content, optionId: string): string {
  const raw = Array.isArray(content.options) ? content.options : [];
  const found = raw.filter(isOption).find((o) => o.id === optionId);
  const value = (found as { misconception?: unknown } | undefined)?.misconception;
  return typeof value === "string" ? value : "";
}

/** A copy of ``content`` with that option's misconception; an empty one is removed. */
export function setMisconception(content: Content, optionId: string, text: string): Content {
  const raw = Array.isArray(content.options) ? content.options : [];
  if (!raw.some((o) => isOption(o) && o.id === optionId)) return content;
  const options = raw.map((o) => {
    if (!isOption(o) || o.id !== optionId) return o;
    const rest: Record<string, unknown> = { ...o };
    delete rest.misconception;
    return text ? { ...rest, misconception: text } : rest;
  });
  return withField(content, "options", options);
}

const isOption = (o: unknown): o is { id: string; content?: unknown } =>
  typeof o === "object" && o !== null && typeof (o as { id?: unknown }).id === "string";

/** The ids of the options marked correct, from an answer of either shape. */
export function correctIds(content: Content): string[] {
  const answer = content.answer;
  if (typeof answer !== "object" || answer === null) return [];
  const { option_id: one, option_ids: many } = answer as Record<string, unknown>;
  if (typeof one === "string") return [one];
  return Array.isArray(many) ? many.filter((id): id is string => typeof id === "string") : [];
}

/**
 * Mark an option correct (or not). A single-correct question has one correct option, so marking
 * another replaces it; a multiple-correct one keeps the marked options in their order. With
 * nothing marked there is no answer at all, so the findings say "choose the correct answer".
 * An id that is not an option of the question changes nothing.
 */
export function setCorrect(content: Content, optionId: string, on: boolean): Content {
  const options = optionsOf(content);
  if (!options.some((o) => o.id === optionId)) return content;
  const { answer: _answer, ...rest } = content;
  void _answer;
  if (content.question_type === "MULTI_CORRECT") {
    const marked = new Set(correctIds(content).filter((id) => id !== optionId));
    if (on) marked.add(optionId);
    const ids = options.map((o) => o.id).filter((id) => marked.has(id));
    return ids.length > 0 ? { ...rest, answer: { option_ids: ids } } : rest;
  }
  if (on) return { ...rest, answer: { option_id: optionId } };
  return correctIds(content).includes(optionId) ? rest : content;
}

// --- Answers typed in: integer, single digit and numerical -------------------------------------

/** The answer of an integer or single-digit question, as the text in its box. */
export function wholeNumberText(content: Content): string {
  const answer = content.answer;
  if (typeof answer !== "object" || answer === null) return "";
  const value = (answer as { value?: unknown }).value;
  return typeof value === "number" || typeof value === "string" ? String(value) : "";
}

/**
 * Set the answer of an integer or single-digit question from what was typed. Digits are stored as a
 * JSON integer (never a float or a string); anything else, and a number too big to be exact, is
 * kept as typed so the server's findings can say what is wrong with it. An empty box means no
 * answer.
 */
export function setWholeNumberAnswer(content: Content, typed: string): Content {
  const { answer: _answer, ...rest } = content;
  void _answer;
  const text = typed.trim();
  if (text === "") return rest;
  const whole = /^-?[0-9]+$/.test(text) ? Number(text) : Number.NaN;
  return { ...rest, answer: { value: Number.isSafeInteger(whole) ? whole : text } };
}

export type NumericalAnswer = {
  mode: "exact" | "range";
  value: string;
  lower: string;
  upper: string;
};

const text = (value: unknown): string => (typeof value === "string" ? value : "");

/** The answer of a numerical question as text for its boxes (an empty exact answer if none). */
export function numericalAnswer(content: Content): NumericalAnswer {
  const answer = content.answer;
  const empty: NumericalAnswer = { mode: "exact", value: "", lower: "", upper: "" };
  if (typeof answer !== "object" || answer === null) return empty;
  const a = answer as Record<string, unknown>;
  if (a.mode === "exact") return { ...empty, value: text(a.value) };
  if (a.mode === "range")
    return { ...empty, mode: "range", lower: text(a.lower), upper: text(a.upper) };
  return empty;
}

/**
 * Set the answer of a numerical question: an exact value or one range, each number a decimal
 * string kept exactly as typed (never rounded, never a float). Everything blank means no answer.
 */
export function setNumericalAnswer(content: Content, next: NumericalAnswer): Content {
  const { answer: _answer, ...rest } = content;
  void _answer;
  if (next.mode === "exact") {
    return next.value.trim() === ""
      ? rest
      : { ...rest, answer: { mode: "exact", value: next.value.trim() } };
  }
  const lower = next.lower.trim();
  const upper = next.upper.trim();
  return lower === "" && upper === "" ? rest : { ...rest, answer: { mode: "range", lower, upper } };
}
