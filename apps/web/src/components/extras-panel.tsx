"use client";

import { useEffect, useId, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import {
  draftOf,
  groupExtras,
  validFlagName,
  validNoteKey,
  valueOfDraft,
  type Draft,
  type Extra,
  type Label,
  type Registry,
} from "@/lib/extras";
import { NETWORK } from "@/lib/use-catalogue";

const FIELD =
  "w-full min-w-0 rounded-md border border-zinc-300 px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-2 py-1 text-xs disabled:opacity-60 dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-2 py-1 text-xs text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";

type Loaded = { registry: Registry; extras: Extra[] };

export function ExtrasPanel({ questionId }: { questionId: string }) {
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [problem, setProblem] = useState("");
  const [attempt, setAttempt] = useState(0);
  // Closed until asked for: nothing is fetched, and the fields stay out of the page (and out of
  // the accessibility tree) for everyone who does not need them.
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    async function load() {
      try {
        const [rules, list] = await Promise.all([
          api().GET("/api/v1/question-extras/registry"),
          api().GET("/api/v1/questions/{question_id}/extras", {
            params: { path: { question_id: questionId } },
          }),
        ]);
        if (cancelled) return;
        if (!rules.data) setProblem(errorMessage(rules.error, rules.response.status));
        else if (!list.data) setProblem(errorMessage(list.error, list.response.status));
        else setLoaded({ registry: rules.data, extras: list.data.data });
      } catch {
        if (!cancelled) setProblem(NETWORK);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [questionId, attempt, open]);

  return (
    <details
      className="grid min-w-0 gap-3 rounded-md border border-zinc-200 p-4 text-sm dark:border-zinc-800"
      onToggle={(event) => setOpen(event.currentTarget.open)}
    >
      <summary className="cursor-pointer text-base font-semibold">Extras</summary>
      {problem ? (
        <p role="alert" className={ALERT}>
          {problem}{" "}
          <button
            type="button"
            className="underline"
            onClick={() => {
              setProblem("");
              setAttempt((n) => n + 1);
            }}
          >
            Try again
          </button>
        </p>
      ) : loaded ? (
        <Extras questionId={questionId} {...loaded} />
      ) : (
        <p>Loading extras…</p>
      )}
    </details>
  );
}

function Extras({ questionId, registry, extras }: Loaded & { questionId: string }) {
  const [items, setItems] = useState(extras);
  const [status, setStatus] = useState("");
  const { labels, flags, notes } = groupExtras(registry, items);

  function changed(key: string, saved?: Extra) {
    setItems((current) => {
      if (!saved) return current.filter((item) => item.key !== key);
      if (!current.some((item) => item.key === key)) return [...current, saved];
      return current.map((item) => (item.key === key ? saved : item));
    });
    setStatus(saved ? "Saved" : "Cleared");
  }
  const props = { questionId, registry, changed, reset: () => setStatus("") };
  return (
    <>
      <p className="text-xs text-zinc-600 dark:text-zinc-400">
        Save each extra separately from the question.
      </p>
      <h3 className="font-medium">Registered labels</h3>
      {labels.map(({ label, extra }) => (
        <Row key={label.key} {...props} label={label} kind={label.kind} extra={extra} />
      ))}
      <h3 className="font-medium">Flags</h3>
      {flags.map((extra) => (
        <Row key={extra.key} {...props} kind="FLAG" extra={extra} />
      ))}
      <Row {...props} kind="FLAG" existing={flags} />
      <h3 className="font-medium">Free notes</h3>
      <p className="text-xs text-zinc-600 dark:text-zinc-400">
        Up to {registry.max_value_bytes} bytes per value.
      </p>
      {notes.map((extra) => (
        <Row key={extra.key} {...props} kind="NOTE" extra={extra} />
      ))}
      <Row {...props} kind="NOTE" existing={notes} />
      <p role="status" className="text-emerald-800 empty:hidden dark:text-emerald-300">
        {status}
      </p>
    </>
  );
}

type RowProps = {
  questionId: string;
  registry: Registry;
  kind: string;
  label?: Label;
  extra?: Extra;
  existing?: Extra[];
  changed: (key: string, saved?: Extra) => void;
  reset: () => void;
};

function Row({ questionId, registry, kind, label, extra, existing, changed, reset }: RowProps) {
  const [name, setName] = useState("");
  const [draft, setDraft] = useState(() => draftOf(kind, extra?.value));
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const flag = kind === "FLAG";
  const key = label?.key ?? extra?.key ?? (flag ? registry.flag_prefix + name : name);
  const action = existing ? (flag ? "Add flag" : "Add note") : "Save";

  async function send(clear: boolean) {
    if (busy) return;
    reset();
    setProblem("");
    if (existing) {
      if (flag && !validFlagName(name))
        return setProblem("Use lower-case letters, digits or underscores.");
      if (!flag && !validNoteKey(name, registry))
        return setProblem("Start the key with a listed prefix and add a name.");
      if (existing.some((item) => item.key === key))
        return setProblem("That key already exists. Edit it above.");
    }
    const params = { path: { question_id: questionId, key } };
    setBusy(true);
    try {
      if (clear) {
        const { error, response } = await api().DELETE(
          "/api/v1/questions/{question_id}/extras/{key}",
          { params },
        );
        if (!response.ok && !(response.status === 404 && error?.error.code === "EXTRA_NOT_FOUND")) {
          return setProblem(errorMessage(error, response.status));
        }
        changed(key);
        setDraft(draftOf(kind));
      } else {
        let value;
        try {
          value = valueOfDraft(kind, draft);
        } catch {
          return setProblem(
            kind === "NOTE"
              ? "Enter valid JSON or turn off JSON to save plain text."
              : "Enter a whole number.",
          );
        }
        const { data, error, response } = await api().PUT(
          "/api/v1/questions/{question_id}/extras/{key}",
          { params, body: { value } },
        );
        if (!data) return setProblem(errorMessage(error, response.status));
        changed(key, data);
        setDraft(draftOf(kind, existing ? undefined : data.value));
        setName("");
      }
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  const input = {
    className: FIELD,
    value: draft.text,
    onChange: (
      event: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>,
    ) => setDraft({ ...draft, text: event.target.value }),
  };
  return (
    <form
      className="min-w-0 border-t border-zinc-200 pt-2 dark:border-zinc-800"
      onChange={reset}
      onSubmit={(event) => {
        event.preventDefault();
        void send(false);
      }}
    >
      <fieldset disabled={busy} className="grid min-w-0 gap-2 text-xs">
        {!label && (
          <legend className="mb-1 break-all font-medium">{existing ? action : key}</legend>
        )}
        {existing && (
          <label>
            {flag
              ? "Flag name (lower-case letters, digits, underscores)"
              : "Note key starting with " + registry.free_namespaces.join(", ")}
            <input
              className={FIELD}
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </label>
        )}
        {flag && (
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={draft.blocking}
              onChange={(event) => setDraft({ ...draft, blocking: event.target.checked })}
            />
            Blocking
          </label>
        )}
        {kind === "NOTE" && (
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={draft.json}
              onChange={(event) => setDraft({ ...draft, json: event.target.checked })}
            />
            Parse as JSON
          </label>
        )}
        {kind === "TAGS" && label ? (
          <Tags label={label} draft={draft} onChange={setDraft} />
        ) : (
          <label>
            {label?.meaning ?? (flag ? "Note" : "Value")}
            {kind === "INT" ? (
              <input
                {...input}
                required
                type="number"
                step={1}
                min={label?.low ?? undefined}
                max={label?.high ?? undefined}
              />
            ) : kind === "ENUM" ? (
              <select {...input} required>
                <option value="">Choose…</option>
                {label?.allowed?.map((option) => (
                  <option key={option}>{option}</option>
                ))}
              </select>
            ) : (
              <textarea {...input} rows={2} maxLength={flag ? 200 : (label?.high ?? undefined)} />
            )}
            {kind === "TEXT" && (
              <span>
                {draft.text.length} / {label?.high} characters
              </span>
            )}
          </label>
        )}
        <div className="flex gap-2">
          <button className={PRIMARY} type="submit">
            {action}
          </button>
          {!existing && (
            <button className={BUTTON} type="button" onClick={() => void send(true)}>
              {label ? "Clear" : "Delete"}
            </button>
          )}
        </div>
        {problem && (
          <p role="alert" className={ALERT}>
            {problem}
          </p>
        )}
      </fieldset>
    </form>
  );
}

function Tags({
  label,
  draft,
  onChange,
}: {
  label: Label;
  draft: Draft;
  onChange: (draft: Draft) => void;
}) {
  const id = useId();
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [problem, setProblem] = useState("");
  const full = label.high != null && draft.tags.length >= label.high;
  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const result = await api().GET("/api/v1/question-extras/tags", {
          params: { query: { key: label.key } },
        });
        if (cancelled) return;
        if (result.data) setSuggestions(result.data.data);
        else setProblem(errorMessage(result.error, result.response.status));
      } catch {
        if (!cancelled) setProblem(NETWORK);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [label.key]);
  function add() {
    if (!full && draft.text.trim())
      onChange({ ...draft, text: "", tags: [...draft.tags, draft.text.trim()] });
  }
  return (
    <>
      <label>
        {label.meaning} ({draft.tags.length} / {label.high})
        <input
          className={FIELD}
          list={id}
          value={draft.text}
          disabled={full}
          onChange={(event) => onChange({ ...draft, text: event.target.value })}
          onKeyDown={(event) => {
            if (event.key === "Enter" && !event.nativeEvent.isComposing) {
              event.preventDefault();
              add();
            }
          }}
        />
      </label>
      <datalist id={id}>
        {suggestions.map((tag) => (
          <option key={tag} value={tag} />
        ))}
      </datalist>
      <div className="flex flex-wrap gap-1">
        {draft.tags.map((tag, i) => (
          <button
            key={i}
            type="button"
            className="break-all rounded-full bg-zinc-100 px-2 py-1 dark:bg-zinc-800"
            onClick={() =>
              onChange({ ...draft, tags: draft.tags.filter((_, index) => index !== i) })
            }
          >
            <span className="sr-only">Remove </span>
            {tag} ×
          </button>
        ))}
        <button
          type="button"
          className={BUTTON}
          disabled={full || !draft.text.trim()}
          onClick={add}
        >
          Add tag
        </button>
      </div>
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
    </>
  );
}
