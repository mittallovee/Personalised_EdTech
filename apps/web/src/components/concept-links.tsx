"use client";

import type { components } from "@qbank/api-client";
import { useCallback, useEffect, useRef, useState } from "react";

import { ConfirmPanel } from "@/components/confirm-panel";
import { NeighbourhoodPicture } from "@/components/neighbourhood-picture";
import { api, errorMessage, ifMatch } from "@/lib/api";
import {
  mergeLines,
  otherEnd,
  splitLinks,
  type Link as ConceptLink,
  type MergeReport,
} from "@/lib/concept-links";
import { NETWORK } from "@/lib/use-catalogue";

type Concept = components["schemas"]["ConceptOut"];

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "w-full rounded-md border border-zinc-300 px-3 py-2 font-normal dark:border-zinc-700 dark:bg-zinc-950";
const BUTTON = "rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";

/** Finds active concepts of the same subject by name, to link or merge with. */
function ConceptFinder({
  concept,
  label,
  onPick,
}: {
  concept: Concept;
  label: string;
  onPick: (found: Concept) => void;
}) {
  const [text, setText] = useState("");
  const [found, setFound] = useState<Concept[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function find(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    try {
      const {
        data,
        error: failure,
        response,
      } = await api().GET("/api/v1/taxonomy/concepts", {
        params: {
          query: { subject_id: concept.subject_id, q: text.trim(), state: "ACTIVE", limit: 20 },
        },
      });
      if (!data) {
        setError(errorMessage(failure as never, response.status));
        return;
      }
      setFound(data.data.filter((c) => c.id !== concept.id));
    } catch {
      setError(NETWORK);
    }
  }

  return (
    <div className="space-y-2">
      <form onSubmit={(e) => void find(e)} className="flex gap-2">
        <label className="flex-1 text-sm font-medium">
          {label}
          <input
            name="find"
            value={text}
            onChange={(e) => setText(e.target.value)}
            maxLength={200}
            className={`${FIELD} mt-1`}
          />
        </label>
        <button type="submit" className={`${BUTTON} self-end`}>
          Find
        </button>
      </form>
      {error && (
        <p role="alert" className={ALERT}>
          {error}
        </p>
      )}
      {found && found.length === 0 && (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">No other concept matches.</p>
      )}
      {found && found.length > 0 && (
        <ul aria-label="Matching concepts" className="space-y-1">
          {found.map((c) => (
            <li key={c.id} className="flex items-center justify-between gap-2 text-sm">
              <span>{c.name}</span>
              <button
                type="button"
                onClick={() => onPick(c)}
                className={BUTTON}
                aria-label={`Choose ${c.name}`}
              >
                Choose
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/**
 * The prerequisite links of one concept (C-07): what to learn first and what it leads to, with
 * a way to add or remove a link, and to merge the concept into another one (C-09, with a preview
 * first). The API decides what is allowed; this only shows its answers.
 */
export function ConceptLinks({ concept, onChanged }: { concept: Concept; onChanged: () => void }) {
  const [links, setLinks] = useState<ConceptLink[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [adding, setAdding] = useState<"first" | "leads" | null>(null);
  const [merging, setMerging] = useState<{
    target: Concept | null;
    report: MergeReport | null;
  } | null>(null);
  const [version, setVersion] = useState(0);
  const working = useRef(false);

  const load = useCallback(async () => {
    try {
      const {
        data,
        error: failure,
        response,
      } = await api().GET("/api/v1/taxonomy/concept-links", {
        params: { query: { concept_id: concept.id, state: "APPROVED", limit: 100 } },
      });
      if (!data) {
        setError(errorMessage(failure as never, response.status));
        return;
      }
      setLinks(data.data);
      setError(null);
    } catch {
      setError(NETWORK);
    }
  }, [concept.id]);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  /** One change at a time; the answer's own error text is shown when the API refuses. */
  async function run(
    send: () => Promise<{ data?: unknown; error?: unknown; response: Response }>,
    done: string,
    after?: () => void,
  ) {
    if (working.current) return;
    working.current = true;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const result = await send();
      if (result.data) {
        setNotice(done);
        after?.();
        await load();
        setVersion((v) => v + 1);
      } else if (result.response.status === 412) {
        setError("Someone else changed this. The links were reloaded; please try again.");
        await load();
      } else {
        setError(errorMessage(result.error as never, result.response.status));
      }
    } catch {
      setError(NETWORK);
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  const addLink = (other: Concept, direction: "first" | "leads") =>
    run(
      () =>
        api().POST("/api/v1/taxonomy/concept-links", {
          params: { header: { "Idempotency-Key": crypto.randomUUID() } },
          body:
            direction === "first"
              ? { prerequisite_id: other.id, dependent_id: concept.id, reason: "" }
              : { prerequisite_id: concept.id, dependent_id: other.id, reason: "" },
        }),
      direction === "first"
        ? `${other.name} is now a prerequisite of ${concept.name}.`
        : `${concept.name} now leads to ${other.name}.`,
      () => setAdding(null),
    );

  const removeLink = (link: ConceptLink) =>
    run(
      () =>
        api().POST("/api/v1/taxonomy/concept-links/{link_id}/reject", {
          params: {
            path: { link_id: link.id },
            header: { "If-Match": ifMatch(link.revision) },
          },
        }),
      "The link was removed.",
    );

  async function preview(target: Concept) {
    if (working.current) return;
    working.current = true;
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: failure,
        response,
      } = await api().POST("/api/v1/taxonomy/concepts/{concept_id}/merge-preview", {
        params: { path: { concept_id: concept.id } },
        body: { target_id: target.id },
      });
      if (data) setMerging({ target, report: data });
      else setError(errorMessage(failure as never, response.status));
    } catch {
      setError(NETWORK);
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  const merge = (target: Concept) =>
    run(
      () =>
        api().POST("/api/v1/taxonomy/concepts/{concept_id}/merge", {
          params: {
            path: { concept_id: concept.id },
            header: { "If-Match": ifMatch(concept.revision) },
          },
          body: { target_id: target.id },
        }),
      `${concept.name} was merged into ${target.name}.`,
      () => {
        setMerging(null);
        onChanged();
      },
    );

  const keep = merging?.target ?? null;
  const { first, leadsTo } = links ? splitLinks(concept.id, links) : { first: [], leadsTo: [] };
  return (
    <section aria-label={`Links of ${concept.name}`} className="mt-3 space-y-4 text-sm">
      {error && (
        <p role="alert" className={ALERT}>
          {error}
        </p>
      )}
      {notice && <p role="status">{notice}</p>}
      {!links && !error && <p>Loading…</p>}
      {links && (
        <>
          <LinkList
            title="Learn first"
            empty="No prerequisites yet."
            concept={concept}
            links={first}
            busy={busy}
            onRemove={(l) => void removeLink(l)}
          />
          <LinkList
            title="Leads to"
            empty="Nothing needs this concept yet."
            concept={concept}
            links={leadsTo}
            busy={busy}
            onRemove={(l) => void removeLink(l)}
          />
        </>
      )}

      {links && links.length > 0 && (
        <div>
          <h4 className="font-medium">Picture</h4>
          <NeighbourhoodPicture conceptId={concept.id} version={version} />
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={() => setAdding("first")} className={BUTTON}>
          Add a prerequisite
        </button>
        <button type="button" onClick={() => setAdding("leads")} className={BUTTON}>
          Add a concept that needs this one
        </button>
        <button
          type="button"
          onClick={() => setMerging({ target: null, report: null })}
          className={BUTTON}
        >
          Merge into another concept…
        </button>
      </div>

      {adding && (
        <div className="rounded-md border border-dashed border-zinc-300 p-3 dark:border-zinc-700">
          <ConceptFinder
            concept={concept}
            label={
              adding === "first"
                ? "Find the concept to learn first"
                : "Find the concept that needs this one"
            }
            onPick={(other) => void addLink(other, adding)}
          />
          <button type="button" onClick={() => setAdding(null)} className={`${BUTTON} mt-2`}>
            Cancel
          </button>
        </div>
      )}

      {merging && merging.report === null && (
        <div className="rounded-md border border-dashed border-zinc-300 p-3 dark:border-zinc-700">
          <p className="mb-2">
            Choose the concept to keep. {concept.name} will point to it; you see what changes before
            anything happens.
          </p>
          {keep ? (
            <p className="mb-2">
              Keep: <strong>{keep.name}</strong>{" "}
              <button
                type="button"
                disabled={busy}
                onClick={() => void preview(keep)}
                className={PRIMARY}
              >
                See what would change
              </button>
            </p>
          ) : null}
          <ConceptFinder
            concept={concept}
            label="Find the concept to keep"
            onPick={(target) => setMerging({ target, report: null })}
          />
          <button type="button" onClick={() => setMerging(null)} className={`${BUTTON} mt-2`}>
            Cancel
          </button>
        </div>
      )}
      {merging && keep && merging.report && (
        <ConfirmPanel
          question={`Merge ${concept.name} into ${keep.name}?`}
          detail={`${mergeLines(merging.report).join(" ")} There is no undo button.`}
          confirmLabel="Merge"
          busy={busy}
          onConfirm={() => void merge(keep)}
          onCancel={() => setMerging(null)}
        />
      )}
    </section>
  );
}

function LinkList({
  title,
  empty,
  concept,
  links,
  busy,
  onRemove,
}: {
  title: string;
  empty: string;
  concept: Concept;
  links: ConceptLink[];
  busy: boolean;
  onRemove: (link: ConceptLink) => void;
}) {
  return (
    <div>
      <h4 className="font-medium">{title}</h4>
      {links.length === 0 ? (
        <p className="text-zinc-600 dark:text-zinc-400">{empty}</p>
      ) : (
        <ul aria-label={title} className="mt-1 space-y-1">
          {links.map((link) => {
            const other = otherEnd(concept.id, link);
            return (
              <li key={link.id} className="flex flex-wrap items-center justify-between gap-2">
                <span className={other.state === "DEPRECATED" ? "text-zinc-500" : ""}>
                  {other.name}
                  {other.state === "DEPRECATED" ? " (retired)" : ""}
                  {link.source === "AI" ? " · suggested by AI, approved" : ""}
                  {link.reason ? ` — ${link.reason}` : ""}
                </span>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => onRemove(link)}
                  className={BUTTON}
                  aria-label={`Remove the link with ${other.name}`}
                >
                  Remove
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
