"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import { cellText, cells, type TrendWeight, type Trends } from "@/lib/trends";
import { useAll } from "@/lib/use-all";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const CELL = "border border-zinc-200 px-3 py-1 dark:border-zinc-800";

/** Past-paper trends (Q-04): how much each chapter and concept weighed in an exam, by year. */
export default function TrendsPage() {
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
    <AppShell me={me} current="trends" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Past-paper trends</h1>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      <p className="mt-2 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
        Counted from the published past-year questions in your bank, so it is only as complete as
        the papers you have added.
      </p>
      <TrendView />
    </AppShell>
  );
}

function fetchExams(cursor: string | null) {
  return api().GET("/api/v1/exams", {
    params: { query: { limit: 100, ...(cursor ? { cursor } : {}) } },
  });
}

function TrendView() {
  const exams = useAll("exams", fetchExams);
  const [exam, setExam] = useState("");
  const [language, setLanguage] = useState("");
  const [found, setFound] = useState<Trends | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  // A late answer for an exam no longer chosen is dropped.
  const ticket = useRef(0);

  const load = useCallback(async () => {
    const mine = ++ticket.current;
    if (!exam) return;
    try {
      const result = await api().GET("/api/v1/bank/trends", {
        params: { query: { exam_id: exam, ...(language ? { language } : {}) } },
      });
      if (mine !== ticket.current) return;
      setFound(result.data ?? null);
      setProblem(result.data ? null : errorMessage(result.error as never, result.response.status));
    } catch {
      if (mine === ticket.current) setProblem(NETWORK);
    }
  }, [exam, language]);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  return (
    <div className="mt-6 grid max-w-5xl gap-6">
      <div className="flex flex-wrap items-end gap-3 text-sm">
        <label className="grid gap-1">
          Exam
          <select
            className={FIELD}
            value={exam}
            onChange={(event) => {
              setFound(null);
              setLanguage("");
              setExam(event.target.value);
            }}
          >
            <option value="">Choose…</option>
            {exams.items.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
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
      {exams.failed && (
        <p role="alert" className={ALERT}>
          The exams could not be loaded. Reload the page to try again.
        </p>
      )}
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
      {found && found.years.length === 0 && (
        <p className="text-sm">No published past-year questions for this exam yet.</p>
      )}
      {found && found.years.length > 0 && (
        <>
          <Weights title="Chapters" rows={found.chapters} years={found.years} />
          <Weights title="Concepts" rows={found.concepts} years={found.years} />
        </>
      )}
    </div>
  );
}

function Weights({
  title,
  rows,
  years,
}: {
  title: string;
  rows: TrendWeight[];
  years: Trends["years"];
}) {
  return (
    <div className="overflow-x-auto">
      <table className="border-collapse text-sm">
        <caption className="pb-2 text-left text-lg font-medium">{title}</caption>
        <thead>
          <tr>
            <th scope="col" className={`${CELL} text-left`}>
              Name
            </th>
            {years.map((y) => (
              <th key={y.year} scope="col" className={CELL}>
                {y.year}
                <span className="block text-xs font-normal text-zinc-600 dark:text-zinc-400">
                  {y.questions} questions
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.id ?? "none"}>
              <th scope="row" className={`${CELL} text-left font-normal`}>
                {row.name ?? "Not labelled"}
              </th>
              {cells(row, years).map((cell) => (
                <td
                  key={cell.year}
                  className={`${CELL} text-center`}
                  // The number is always written; the shade only makes heavy cells easy to spot.
                  style={{ backgroundColor: `rgb(59 130 246 / ${Math.min(cell.share, 50)}%)` }}
                >
                  {cellText(cell)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
