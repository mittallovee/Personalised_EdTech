import type { components } from "@qbank/api-client";

export type Extra = components["schemas"]["ExtraOut"];
export type Label = components["schemas"]["LabelOut"];
export type Registry = components["schemas"]["RegistryOut"];

export function validFlagName(name: string): boolean {
  return /^[a-z0-9_]+$/.test(name);
}

export function validNoteKey(key: string, registry: Registry): boolean {
  return registry.free_namespaces.some(
    (prefix) => key.startsWith(prefix) && key.slice(prefix.length).trim() !== "",
  );
}

/** Keep all registered fields in registry order, including ones with no saved value. */
export function groupExtras(registry: Registry, extras: Extra[]) {
  const byKey = new Map(extras.map((extra) => [extra.key, extra]));
  const labels = registry.labels.map((label) => ({ label, extra: byKey.get(label.key) }));
  const flags = extras.filter(({ key }) => key.startsWith(registry.flag_prefix));
  const notes = extras.filter(({ key }) => validNoteKey(key, registry));
  return { labels, flags, notes };
}

export type Draft = { text: string; tags: string[]; blocking: boolean; json: boolean };

export function draftOf(kind: string, value?: unknown): Draft {
  const empty = { text: "", tags: [], blocking: false, json: false };
  if (kind === "FLAG") {
    const flag = value as { blocking: boolean; note: string } | undefined;
    return { ...empty, text: flag?.note ?? "", blocking: flag?.blocking ?? false };
  }
  if (kind === "TAGS") return { ...empty, tags: Array.isArray(value) ? value : [] };
  if (kind === "NOTE" && value !== undefined && typeof value !== "string") {
    return { ...empty, text: JSON.stringify(value, null, 2), json: true };
  }
  return { ...empty, text: String(value ?? "") };
}

/** A note like "123" stays a string unless the person explicitly chooses JSON. */
export function parseNote(text: string, json: boolean): unknown {
  return json ? JSON.parse(text) : text;
}

export function valueOfDraft(kind: string, draft: Draft): unknown {
  switch (kind) {
    case "INT":
      if (!draft.text.trim() || !Number.isInteger(Number(draft.text))) {
        throw new Error("Enter a whole number.");
      }
      return Number(draft.text);
    case "TAGS": {
      const tag = draft.text.trim();
      return tag ? [...draft.tags, tag] : draft.tags;
    }
    case "FLAG":
      return { blocking: draft.blocking, note: draft.text };
    case "NOTE":
      return parseNote(draft.text, draft.json);
    default:
      return draft.text;
  }
}
