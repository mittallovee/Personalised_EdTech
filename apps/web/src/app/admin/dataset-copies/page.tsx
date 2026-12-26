"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import {
  askProblem,
  canDecline,
  COPY_TYPES,
  type CopyScope,
  countLines,
  type DatasetCopy,
  FLAG,
  otherSideText,
  ownerStep,
  resultText,
  scopeText,
  type SourcePlaces,
  stateText,
  toggled,
} from "@/lib/datasetcopy";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const NOTE =
  "rounded-md bg-zinc-50 px-3 py-2 text-sm text-zinc-700 dark:bg-zinc-900 dark:text-zinc-300";
const BUTTON =
  "rounded-md bg-teal-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-teal-800 disabled:opacity-50";
const QUIET =
  "rounded-md border border-zinc-300 px-3 py-1.5 text-sm hover:bg-zinc-50 disabled:opacity-50 dark:border-zinc-700 dark:hover:bg-zinc-900";
const NETWORK = "Cannot reach the server. Check your connection and try again.";

type Coaching = { id: string; display_name: string };

/**
 * Dataset copies (A-08, M13 13g). A platform admin asks to copy one coaching's published questions
 * into another and follows each copy. A coaching's Owner approves (as the source) or accepts (as
 * the receiving coaching). The server decides who may do what; this page only offers the step.
 */
export default function DatasetCopiesPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();
  const [switchedOn, setSwitchedOn] = useState<boolean | null>(null);
  const [copies, setCopies] = useState<DatasetCopy[]>([]);
  const [coachings, setCoachings] = useState<Coaching[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const platform = me !== null && me.is_platform_admin && me.acting_organization_id === null;
  const owner = me !== null && me.organization?.role === "OWNER" && !me.acting_organization_id;
  const allowed = platform || owner;

  const load = useCallback(async () => {
    setProblem(null);
    try {
      const features = await api().GET("/api/v1/features");
      const on = features.data?.enabled.includes(FLAG) ?? false;
      setSwitchedOn(on);
      if (!on) return;
      const listed = platform
        ? await api().GET("/api/v1/platform/dataset-copies")
        : await api().GET("/api/v1/dataset-copies");
      if (listed.data) setCopies(listed.data.data);
      else setProblem(errorMessage(listed.error, listed.response.status));
      if (platform) {
        const orgs = await api().GET("/api/v1/platform/organizations", {
          params: { query: { limit: 100 } },
        });
        if (orgs.data) setCoachings(orgs.data.data);
      }
    } catch {
      setProblem(NETWORK);
    }
  }, [platform]);

  useEffect(() => {
    if (!allowed) return;
    // `load` sets state only after the network calls return, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [allowed, load]);

  async function act(copy: DatasetCopy, step: "approve" | "accept" | "decline") {
    setBusy(true);
    setProblem(null);
    setNotice(null);
    try {
      const params = { path: { copy_id: copy.id } };
      const { data, error, response } =
        step === "approve"
          ? await api().POST("/api/v1/dataset-copies/{copy_id}/approve", { params })
          : step === "accept"
            ? await api().POST("/api/v1/dataset-copies/{copy_id}/accept", { params })
            : await api().POST("/api/v1/dataset-copies/{copy_id}/decline", { params });
      if (!data) {
        setProblem(errorMessage(error, response.status));
        return;
      }
      setNotice(
        step === "accept"
          ? "Accepted. The copy runs in the background; refresh to see when it is done."
          : step === "approve"
            ? "Approved. The receiving coaching's Owner now decides."
            : "Declined.",
      );
      await load();
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function ask(source: string, target: string, scope: CopyScope) {
    const wrong = askProblem(source, target);
    if (wrong) {
      setProblem(wrong);
      return;
    }
    setBusy(true);
    setProblem(null);
    setNotice(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/platform/dataset-copies", {
        body: { source_organization_id: source, target_organization_id: target, scope },
      });
      if (!data) {
        setProblem(errorMessage(error, response.status));
        return;
      }
      setNotice("Asked. The source's Owner approves next.");
      await load();
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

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

  return (
    <AppShell me={me} current="dataset-copies" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Dataset copies</h1>
      <p className="mt-1 max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">
        A one-time copy of one coaching&apos;s published questions, with their syllabus, into
        another. Both Owners agree first. Every question arrives as a draft, and nothing stays
        linked to where it came from.
      </p>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      {!allowed ? (
        <p role="alert" className={`mt-6 max-w-2xl ${ALERT}`}>
          Only a coaching&apos;s Owner and platform admins may see dataset copies.
        </p>
      ) : switchedOn === false ? (
        <p className={`mt-6 max-w-2xl ${NOTE}`}>Dataset copies are not switched on.</p>
      ) : (
        <>
          {problem && (
            <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
              {problem}
            </p>
          )}
          {notice && (
            <p role="status" className={`mt-4 max-w-2xl ${NOTE}`}>
              {notice}
            </p>
          )}
          {platform && <AskForm coachings={coachings} busy={busy} onAsk={ask} />}
          <section aria-label="Copies" className="mt-6 max-w-4xl space-y-4">
            {switchedOn && copies.length === 0 && (
              <p className="text-sm text-zinc-600 dark:text-zinc-400">No copies yet.</p>
            )}
            {copies.map((copy) => (
              <CopyCard key={copy.id} copy={copy} busy={busy} onAct={act} />
            ))}
          </section>
        </>
      )}
    </AppShell>
  );
}

function AskForm({
  coachings,
  busy,
  onAsk,
}: {
  coachings: Coaching[];
  busy: boolean;
  onAsk: (source: string, target: string, scope: CopyScope) => void;
}) {
  const [source, setSource] = useState("");
  const [target, setTarget] = useState("");
  const [places, setPlaces] = useState<SourcePlaces | null>(null);
  const [subjects, setSubjects] = useState<string[]>([]);
  const [chapters, setChapters] = useState<string[]>([]);
  const [types, setTypes] = useState<string[]>([]);
  const [solutions, setSolutions] = useState(true);
  const scope: CopyScope = {
    subject_ids: subjects,
    chapter_ids: chapters,
    question_types: types,
    with_solutions: solutions,
  };

  async function chooseSource(id: string) {
    setSource(id);
    setSubjects([]);
    setChapters([]);
    setPlaces(null);
    if (!id) return;
    try {
      const { data } = await api().GET("/api/v1/platform/dataset-copies/places", {
        params: { query: { organization_id: id } },
      });
      if (data) setPlaces(data);
    } catch {
      // The choice of subjects is optional: without the list, the copy takes everything.
    }
  }

  const options = coachings.map((c) => (
    <option key={c.id} value={c.id}>
      {c.display_name}
    </option>
  ));
  const SELECT =
    "mt-1 block rounded-md border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-900";
  return (
    <form
      aria-label="Ask for a copy"
      className="mt-6 max-w-4xl space-y-4 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
      onSubmit={(event) => {
        event.preventDefault();
        onAsk(source, target, scope);
      }}
    >
      <div className="flex flex-wrap items-end gap-3">
        <div className="text-sm">
          <label htmlFor="copy-source">Copy from</label>
          <select
            id="copy-source"
            value={source}
            onChange={(e) => void chooseSource(e.target.value)}
            className={SELECT}
          >
            <option value="">Choose a coaching</option>
            {options}
          </select>
        </div>
        <div className="text-sm">
          <label htmlFor="copy-target">Into</label>
          <select
            id="copy-target"
            value={target}
            onChange={(e) => setTarget(e.target.value)}
            className={SELECT}
          >
            <option value="">Choose a coaching</option>
            {options}
          </select>
        </div>
      </div>

      {places && places.subjects.length > 0 && (
        <fieldset>
          <legend className="text-sm font-medium">
            Subjects and chapters (none ticked: all of them)
          </legend>
          <ul className="mt-1 grid gap-2 sm:grid-cols-2">
            {places.subjects.map((subject) => (
              <li key={subject.id} className="text-sm">
                <label className="font-medium">
                  <input
                    type="checkbox"
                    className="mr-2"
                    checked={subjects.includes(subject.id)}
                    onChange={() => setSubjects(toggled(subjects, subject.id))}
                  />
                  {subject.name}
                </label>
                <ul className="ml-6">
                  {subject.chapters.map((chapter) => (
                    <li key={chapter.id}>
                      <label>
                        <input
                          type="checkbox"
                          className="mr-2"
                          checked={chapters.includes(chapter.id)}
                          onChange={() => setChapters(toggled(chapters, chapter.id))}
                        />
                        {chapter.name}
                      </label>
                    </li>
                  ))}
                </ul>
              </li>
            ))}
          </ul>
        </fieldset>
      )}

      <fieldset>
        <legend className="text-sm font-medium">Question types (none ticked: all of them)</legend>
        <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1 text-sm">
          {COPY_TYPES.map((type) => (
            <label key={type.key}>
              <input
                type="checkbox"
                className="mr-1"
                checked={types.includes(type.key)}
                onChange={() => setTypes(toggled(types, type.key))}
              />
              {type.label}
            </label>
          ))}
        </div>
      </fieldset>

      <label className="block text-sm">
        <input
          type="checkbox"
          className="mr-2"
          checked={solutions}
          onChange={(e) => setSolutions(e.target.checked)}
        />
        Copy the solutions too
      </label>

      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        This copy takes: {scopeText(scope, places ?? undefined)}
      </p>
      <button type="submit" disabled={busy} className={BUTTON}>
        Ask for a copy
      </button>
    </form>
  );
}

function CopyCard({
  copy,
  busy,
  onAct,
}: {
  copy: DatasetCopy;
  busy: boolean;
  onAct: (copy: DatasetCopy, step: "approve" | "accept" | "decline") => void;
}) {
  const step = ownerStep(copy);
  const counts = countLines(copy.counts);
  const result = resultText(copy);
  return (
    <article
      aria-label={otherSideText(copy)}
      className="rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
    >
      <h2 className="font-medium">{otherSideText(copy)}</h2>
      <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">{stateText(copy)}</p>
      <p className="mt-1 text-sm">Takes: {scopeText(copy.scope)}</p>
      {counts.length > 0 && (
        <div className="mt-3 grid gap-4 sm:grid-cols-2">
          <div>
            <h3 className="text-sm font-medium">What is copied</h3>
            <ul className="mt-1 list-disc pl-5 text-sm">
              {counts.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="text-sm font-medium">What is not copied</h3>
            <ul className="mt-1 list-disc pl-5 text-sm">
              {copy.not_copied.map((line) => (
                <li key={line}>{line}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
      {result && <p className="mt-3 text-sm">{result}</p>}
      {step && (
        <div className="mt-4 flex gap-2">
          <button
            type="button"
            disabled={busy}
            className={BUTTON}
            onClick={() => onAct(copy, step)}
          >
            {step === "approve" ? "Approve the copy" : "Accept into my coaching"}
          </button>
          {canDecline(copy) && (
            <button
              type="button"
              disabled={busy}
              className={QUIET}
              onClick={() => onAct(copy, "decline")}
            >
              Decline
            </button>
          )}
        </div>
      )}
    </article>
  );
}
