import type { components } from "@qbank/api-client";

/** Template numericals (Q-08). The API works out the values and answers; this handles the form. */

export type Template = components["schemas"]["NumericTemplateIn"];
export type Variable = Template["variables"][number];

export const NUMERIC_TYPES = ["NUMERICAL", "INTEGER", "SINGLE_DIGIT"];

/** The `[[name]]` placeholders in the question's text, without `answer`, in order of first use. */
export function variableNames(content: Record<string, unknown>): string[] {
  const text = JSON.stringify({ ...content, metadata: undefined });
  const names = new Set<string>();
  for (const [, name] of text.matchAll(/\[\[([a-z][a-z0-9_]{0,15})\]\]/g)) {
    if (name && name !== "answer") names.add(name);
  }
  return [...names];
}

/** One row per name in the text, keeping the range already typed or saved for it. */
export function rowsFor(names: string[], known: Variable[]): Variable[] {
  return names.map(
    (name) =>
      known.find((v) => v.name === name) ?? { name, minimum: "1", maximum: "10", step: "1" },
  );
}
