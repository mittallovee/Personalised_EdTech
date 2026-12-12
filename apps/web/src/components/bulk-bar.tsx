"use client";

import Link from "next/link";
import { useState } from "react";

import { ConfirmPanel } from "@/components/confirm-panel";
import { MetadataField } from "@/components/metadata-field";
import { api, errorMessage } from "@/lib/api";
import {
  ACTION_LABEL,
  labelPatch,
  summary,
  toConfirm,
  type BulkAction,
  type BulkResults,
  type LabelPatch,
} from "@/lib/bulk";
import type { Content } from "@/lib/question-content";
import { NETWORK } from "@/lib/use-catalogue";

const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";

type Items = { id: string; if_match?: string }[];
type Pending = { action: BulkAction; labels: LabelPatch | null; preview: BulkResults; key: string };

const NO_LABELS = { metadata: {} } as unknown as Content;

/** One bulk request; a preview when there is no key. */
function send(action: BulkAction, items: Items, labels: LabelPatch | null, key: string | null) {
  const params = {
    query: { dry_run: key === null },
    ...(key === null ? {} : { header: { "Idempotency-Key": key } }),
  };
  if (action === "labels") {
    return api().POST("/api/v1/questions/bulk/labels", {
      params,
      body: { items, labels: labels as LabelPatch },
    });
  }
  return api().POST(`/api/v1/questions/bulk/${action}`, { params, body: { items } });
}

/**
 * The actions for the ticked questions (D-17): first a preview of what would happen to each, then,
 * on confirming, the run itself. Every refusal and its reason come from the API.
 */
export function BulkBar({
  selected,
  codes,
  archived,
  onDone,
}: {
  selected: string[];
  codes: ReadonlyMap<string, string>;
  archived: boolean;
  onDone: () => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState<Content>(NO_LABELS);
  const [pending, setPending] = useState<Pending | null>(null);
  const [done, setDone] = useState<BulkResults | null>(null);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  // The codes as they were at the preview: the list may no longer hold a changed question.
  const [names, setNames] = useState(codes);

  async function run(
    action: BulkAction,
    items: Items,
    labels: LabelPatch | null,
    key: string | null,
    then: (results: BulkResults) => void,
  ) {
    setBusy(true);
    setProblem(null);
    try {
      const result = await send(action, items, labels, key);
      if (result.data) then(result.data);
      else setProblem(errorMessage(result.error as never, result.response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  function preview(action: BulkAction, labels: LabelPatch | null = null) {
    setNames(codes);
    setDone(null);
    setPending(null);
    const items = selected.map((id) => ({ id }));
    void run(action, items, labels, null, (results) =>
      setPending({ action, labels, preview: results, key: crypto.randomUUID() }),
    );
  }

  function confirm({ action, labels, preview, key }: Pending) {
    void run(action, toConfirm(preview), labels, key, (results) => {
      setPending(null);
      setEditing(false);
      setDraft(NO_LABELS);
      setDone(results);
      onDone();
    });
  }

  const actions: BulkAction[] = archived ? ["restore"] : ["submit", "archive"];
  const patch = labelPatch(draft);

  return (
    <section aria-label="Bulk actions" className="grid gap-3">
      {selected.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <span role="status">{selected.length} selected</span>
          {!archived && (
            <button
              type="button"
              className={BUTTON}
              aria-expanded={editing}
              disabled={busy}
              onClick={() => {
                setPending(null);
                setEditing((now) => !now);
              }}
            >
              {ACTION_LABEL.labels}
            </button>
          )}
          {actions.map((action) => (
            <button
              key={action}
              type="button"
              className={BUTTON}
              disabled={busy}
              onClick={() => {
                setEditing(false);
                preview(action);
              }}
            >
              {ACTION_LABEL[action]}
            </button>
          ))}
        </div>
      )}
      {editing && selected.length > 0 && (
        <div className="grid gap-3 rounded-md border border-zinc-200 p-3 dark:border-zinc-800">
          <p className="text-sm text-zinc-600 dark:text-zinc-400">
            Only what you fill in is changed. Other concepts are added to each question&apos;s own.
          </p>
          <MetadataField
            content={draft}
            disabled={busy}
            onChange={(next) => {
              setPending(null);
              setDraft(next);
            }}
          />
          <button
            type="button"
            className={`${BUTTON} justify-self-start`}
            disabled={busy || patch === null}
            onClick={() => preview("labels", patch)}
          >
            Preview the change
          </button>
        </div>
      )}
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
      {pending && (
        <>
          <Results results={pending.preview} codes={names} />
          {pending.preview.ok > 0 && (
            <ConfirmPanel
              question={`${ACTION_LABEL[pending.action]}: ${pending.preview.ok} of ${pending.preview.results.length}`}
              detail="Questions that would be skipped or fail are left as they are."
              confirmLabel="Go ahead"
              busy={busy}
              onConfirm={() => confirm(pending)}
              onCancel={() => setPending(null)}
            />
          )}
        </>
      )}
      {done && <Results results={done} codes={names} />}
    </section>
  );
}

function Results({ results, codes }: { results: BulkResults; codes: ReadonlyMap<string, string> }) {
  const refused = results.results.filter((result) => result.outcome !== "OK");
  return (
    <div className="grid gap-1 text-sm">
      <p role="status" className="font-medium">
        {summary(results)}
      </p>
      {refused.length > 0 && (
        <ul
          aria-label="Questions left as they were"
          className="max-h-60 overflow-auto rounded-md border border-zinc-200 px-3 py-2 dark:border-zinc-800"
        >
          {refused.map((result) => (
            <li key={result.id}>
              <Link href={`/questions/${result.id}`} className="font-mono underline">
                {codes.get(result.id) ?? "question"}
              </Link>
              : {result.message}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
