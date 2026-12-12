"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import { LEVELS, formats, grid, type Coverage } from "@/lib/coverage";
import { formatLabel } from "@/lib/question-content";
import { useAll } from "@/lib/use-all";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const CELL = "border border-zinc-200 px-2 py-1 text-center dark:border-zinc-800";

/** Coverage (Q-02): published questions of a subject by concept, difficulty and format. */
export default function CoveragePage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();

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
    <AppShell me={me} current="coverage" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Coverage</h1>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      <p className="mt-2 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
        Published questions by main concept and difficulty. The thinnest concepts come first.
      </p>
      <CoverageMap />
    </AppShell>
  );
}

function CoverageMap() {
  const fetchSubjects = useMemo(
    () => (cursor: string | null) =>
      api().GET("/api/v1/taxonomy/nodes", {
        params: { query: { kind: "SUBJECT", limit: 100, ...(cursor ? { cursor } : {}) } },
      }),
    [],
  );
  const subjects = useAll("subjects", fetchSubjects);
  const [subject, setSubject] = useState("");
  const [language, setLanguage] = useState("");
  const [format, setFormat] = useState("");
  const [found, setFound] = useState<Coverage | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // A late answer for a subject no longer chosen is dropped.
  const ticket = useRef(0);

  const load = useCallback(async () => {
    const mine = ++ticket.current;
    if (!subject) return;
    try {
      const result = await api().GET("/api/v1/bank/coverage", {
        params: { query: { subject_id: subject, ...(language ? { language } : {}) } },
      });
      if (mine !== ticket.current) return;
      setFound(result.data ?? null);
      setProblem(result.data ? null : errorMessage(result.error as never, result.response.status));
    } catch {
      if (mine === ticket.current) setProblem(NETWORK);
    }
  }, [subject, language]);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  return (
    <div className="mt-6 grid max-w-5xl gap-4">
      <div className="flex flex-wrap items-end gap-3 text-sm">
        <label className="grid gap-1">
          Subject
          <select
            className={FIELD}
            value={subject}
            onChange={(event) => {
              setFound(null);
              setLanguage("");
              setFormat("");
              setSubject(event.target.value);
            }}
          >
            <option value="">Choose…</option>
            {subjects.items.map((node) => (
              <option key={node.id} value={node.id}>
                {node.name}
              </option>
            ))}
          </select>
        </label>
        {found && (
          <label className="grid gap-1">
            Format
            <select
              className={FIELD}
              value={format}
              onChange={(event) => setFormat(event.target.value)}
            >
              <option value="">All formats</option>
              {formats(found).map((type) => (
                <option key={type} value={type}>
                  {formatLabel(type)}
                </option>
              ))}
            </select>
          </label>
        )}
        {found && found.languages.length > 1 && (
          <label className="grid gap-1">
            Language counted
            <select
              className={FIELD}
              value={found.language ?? ""}
              onChange={(event) => setLanguage(event.target.value)}
            >
              {found.languages.map((tag) => (
                <option key={tag} value={tag}>
                  {tag}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {subjects.failed && (
        <p role="alert" className={ALERT}>
          The subjects could not be loaded. Reload the page to try again.
        </p>
      )}
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
      {found && found.concepts.length === 0 && (
        <p className="text-sm">This subject has no concepts yet.</p>
      )}
      {found && found.concepts.length > 0 && (
        <div className="overflow-x-auto">
          <table className="border-collapse text-sm">
            <caption className="pb-2 text-left">Difficulty runs from 1 (easy) to 10.</caption>
            <thead>
              <tr>
                <th scope="col" className={`${CELL} text-left`}>
                  Concept
                </th>
                {LEVELS.map((level) => (
                  <th key={level} scope="col" className={CELL}>
                    {level}
                  </th>
                ))}
                <th scope="col" className={CELL}>
                  Total
                </th>
              </tr>
            </thead>
            <tbody>
              {grid(found, format).map((row) => (
                <tr key={row.id}>
                  <th scope="row" className={`${CELL} text-left font-normal`}>
                    {row.name}
                  </th>
                  {row.byLevel.map((count, i) => (
                    <td
                      key={i}
                      className={`${CELL} ${count ? "bg-blue-100 dark:bg-blue-950" : ""}`}
                    >
                      {count}
                    </td>
                  ))}
                  <td
                    className={`${CELL} font-medium ${
                      row.total ? "" : "bg-amber-100 dark:bg-amber-950"
                    }`}
                  >
                    {row.total}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
