"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { LinkRuns } from "@/components/link-runs";
import { StatusNotice } from "@/components/status-notice";
import { api, ifMatch } from "@/lib/api";
import type { Link } from "@/lib/concept-links";
import { loadSubjects, type Subject } from "@/lib/subjects";
import { canManageCatalogues } from "@/lib/syllabus";
import { STALE, useCatalogueList, useChanges } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "w-full rounded-md border border-zinc-300 px-3 py-2 font-normal dark:border-zinc-700 dark:bg-zinc-950";
const BUTTON = "rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";

/**
 * Concept links to review (C-07, C-08): the prerequisite links the AI proposed, each waiting for a
 * person. Nothing proposed is used until it is approved. Admins can also ask the AI for more
 * proposals for one subject, after seeing what it would cost.
 */
export default function ConceptLinksPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();
  const [subjects, setSubjects] = useState<Subject[] | null>(null);
  const [subjectsError, setSubjectsError] = useState<string | null>(null);
  const [subjectId, setSubjectId] = useState("");
  // Bumped when a run finishes, so the list shows what it proposed.
  const [proposalsVersion, setProposalsVersion] = useState(0);
  const canManage = me ? canManageCatalogues(me) : false;

  useEffect(() => {
    void (async () => {
      try {
        setSubjects(await loadSubjects());
      } catch {
        setSubjectsError("Could not load the subjects. Check your connection and reload.");
      }
    })();
  }, []);

  if (loadError) {
    return (
      <main className="p-8">
        <p role="alert" className={ALERT}>
          {loadError}
        </p>
        <button type="button" onClick={retry} className="mt-4 underline">
          Try again
        </button>
      </main>
    );
  }
  if (!me) return <main className="p-8">Loading…</main>;

  const subjectLabel = subjects?.find((s) => s.id === subjectId)?.label;
  return (
    <AppShell me={me} current="concept-links" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Concept links to review</h1>
      <p className="mt-1 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
        A link says &ldquo;learn this concept before that one&rdquo;. The AI only proposes: a
        proposal is used for nothing until a person approves it. A link you reject stays on record,
        so it is not proposed again.
      </p>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}

      <div className="mt-6 max-w-3xl space-y-6">
        {subjectsError && (
          <p role="alert" className={ALERT}>
            {subjectsError}
          </p>
        )}
        {!subjects && !subjectsError && <p>Loading…</p>}
        {subjects && (
          <label className="block max-w-md text-sm font-medium">
            Subject
            <select
              name="subject"
              value={subjectId}
              onChange={(e) => setSubjectId(e.target.value)}
              className={`${FIELD} mt-1`}
            >
              <option value="">All subjects</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
        )}

        {subjects && (
          <ProposalList
            key={`${subjectId}-${proposalsVersion}`}
            subjectId={subjectId}
            title={subjectLabel ?? "All subjects"}
            canManage={canManage}
          />
        )}

        {subjects && subjectId && canManage && (
          <LinkRuns
            key={subjectId}
            subjectId={subjectId}
            onFinished={() => setProposalsVersion((v) => v + 1)}
          />
        )}
      </div>
    </AppShell>
  );
}

/** The proposed links, oldest first, each to approve or reject. */
function ProposalList({
  subjectId,
  title,
  canManage,
}: {
  subjectId: string;
  title: string;
  canManage: boolean;
}) {
  const [notice, setNotice] = useState<string | null>(null);
  const fetchPage = useCallback(
    (cursor: string | null) =>
      api().GET("/api/v1/taxonomy/concept-links", {
        params: {
          query: {
            state: "PROPOSED",
            limit: 50,
            ...(subjectId ? { subject_id: subjectId } : {}),
            ...(cursor ? { cursor } : {}),
          },
        },
      }),
    [subjectId],
  );
  const list = useCatalogueList<Link>(fetchPage);
  const changes = useChanges<Link>(list.replace, list.reload);
  const deciding = useRef(false);

  async function decide(link: Link, verdict: "approve" | "reject") {
    if (deciding.current) return;
    deciding.current = true;
    try {
      await changes.change(
        link,
        () =>
          api().POST(
            verdict === "approve"
              ? "/api/v1/taxonomy/concept-links/{link_id}/approve"
              : "/api/v1/taxonomy/concept-links/{link_id}/reject",
            {
              params: {
                path: { link_id: link.id },
                header: { "If-Match": ifMatch(link.revision) },
              },
            },
          ),
        () => {
          setNotice(
            verdict === "approve"
              ? `${link.prerequisite.name} now comes before ${link.dependent.name}.`
              : `The link between ${link.prerequisite.name} and ${link.dependent.name} was rejected.`,
          );
          void list.reload();
        },
        () => undefined,
      );
    } finally {
      deciding.current = false;
    }
  }

  return (
    <section aria-label="Proposed links" className="space-y-3">
      <h2 className="text-lg font-medium">{title}</h2>
      {notice && <StatusNotice>{notice}</StatusNotice>}
      {changes.stale && (
        <p role="alert" className={ALERT}>
          {STALE}
        </p>
      )}
      {list.state === "denied" && (
        <p role="alert" className={ALERT}>
          You don&apos;t have access to the concept links.
        </p>
      )}
      {list.state === "failed" && (
        <>
          <p role="alert" className={ALERT}>
            {list.listError}
          </p>
          <button type="button" onClick={list.retry} className="underline">
            Try again
          </button>
        </>
      )}
      {list.state === "loading" && <p>Loading…</p>}
      {list.state === "ready" && list.items.length === 0 && (
        <p className="text-zinc-600 dark:text-zinc-400">No links are waiting for review.</p>
      )}
      {list.state === "ready" && list.items.length > 0 && (
        <ul aria-label="Links waiting for review" className="space-y-3">
          {list.items.map((link) => {
            const busy = changes.busyId === link.id;
            const locked = changes.busyId !== null && !busy;
            const error = changes.itemError?.id === link.id ? changes.itemError.message : null;
            return (
              <li
                key={link.id}
                className="rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p>
                      Learn <strong>{link.prerequisite.name}</strong> before{" "}
                      <strong>{link.dependent.name}</strong>
                    </p>
                    {link.reason && (
                      <p className="text-sm text-zinc-600 dark:text-zinc-400">
                        The AI says: {link.reason}
                      </p>
                    )}
                  </div>
                  {canManage && (
                    <div className="flex gap-2">
                      <button
                        type="button"
                        disabled={busy || locked}
                        onClick={() => void decide(link, "approve")}
                        className={PRIMARY}
                        aria-label={`Approve: ${link.prerequisite.name} before ${link.dependent.name}`}
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        disabled={busy || locked}
                        onClick={() => void decide(link, "reject")}
                        className={BUTTON}
                        aria-label={`Reject: ${link.prerequisite.name} before ${link.dependent.name}`}
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
                {error && (
                  <p role="alert" className={`mt-3 ${ALERT}`}>
                    {error}
                  </p>
                )}
              </li>
            );
          })}
        </ul>
      )}
      {list.nextCursor && list.state === "ready" && (
        <button type="button" onClick={() => void list.showMore()} className={BUTTON}>
          Show more
        </button>
      )}
    </section>
  );
}
