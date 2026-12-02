"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import {
  COLUMN_HELP,
  costText,
  leftOutText,
  ofText,
  operationName,
  percentText,
  promptName,
  secondsText,
  type QualityReport,
  type QualityRow,
} from "@/lib/ai-quality";
import { canManageCatalogues } from "@/lib/syllabus";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD = "rounded-md border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-950";
const NETWORK = "Cannot reach the server. Check your connection and try again.";
const OPERATIONS = ["TAG", "SOLVE", "VERIFY", "TRANSLATE"] as const;

type Filters = { from: string; to: string; operation: string };

/**
 * Admin, AI quality (M8, H-16): is the AI helping? Counts and shares from the server, by
 * operation, model and prompt. This page only asks and shows; the server decides what counts.
 */
export default function AiQualityPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();
  const [filters, setFilters] = useState<Filters>({ from: "", to: "", operation: "" });
  const [report, setReport] = useState<QualityReport | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const allowed = me !== null && canManageCatalogues(me);

  const load = useCallback(async (asked: Filters) => {
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().GET("/api/v1/ai/quality", {
        params: {
          query: {
            ...(asked.from ? { from: asked.from } : {}),
            ...(asked.to ? { to: asked.to } : {}),
            ...(asked.operation
              ? { operation: asked.operation as (typeof OPERATIONS)[number] }
              : {}),
          },
        },
      });
      if (data) {
        setReport(data);
        return;
      }
      setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (!allowed) return;
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load({ from: "", to: "", operation: "" });
  }, [allowed, load]);

  function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void load(filters);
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
    <AppShell me={me} current="ai-quality" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">AI quality</h1>
      <p className="mt-1 max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">
        Is the AI helping? For each operation, model and prompt: how often it worked, how often its
        suggestions were applied, and how much of what it wrote was kept as it was. Only counts and
        shares are shown, never question text.
      </p>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}

      {!allowed ? (
        <p role="alert" className={`mt-6 max-w-2xl ${ALERT}`}>
          Only the Owner and admins may see the AI quality table.
        </p>
      ) : (
        <>
          <form
            onSubmit={ask}
            aria-label="Choose what to show"
            className="mt-6 flex flex-wrap items-end gap-4 text-sm"
          >
            <label className="space-y-1">
              <span className="block font-medium">From</span>
              <input
                type="date"
                name="from"
                value={filters.from}
                onChange={(event) => setFilters({ ...filters, from: event.target.value })}
                className={FIELD}
              />
            </label>
            <label className="space-y-1">
              <span className="block font-medium">To</span>
              <input
                type="date"
                name="to"
                value={filters.to}
                onChange={(event) => setFilters({ ...filters, to: event.target.value })}
                className={FIELD}
              />
            </label>
            <label className="space-y-1">
              <span className="block font-medium">Operation</span>
              <select
                name="operation"
                value={filters.operation}
                onChange={(event) => setFilters({ ...filters, operation: event.target.value })}
                className={FIELD}
              >
                <option value="">All</option>
                {OPERATIONS.map((operation) => (
                  <option key={operation} value={operation}>
                    {operationName(operation)}
                  </option>
                ))}
              </select>
            </label>
            <button
              type="submit"
              disabled={busy}
              className="rounded-md bg-zinc-900 px-3 py-2 font-medium text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900"
            >
              {busy ? "Loading…" : "Show"}
            </button>
            <span className="text-zinc-500">Leave the dates empty for the last 30 days.</span>
          </form>

          {problem && (
            <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
              {problem}
            </p>
          )}
          {report && <Table report={report} />}
        </>
      )}
    </AppShell>
  );
}

function Table({ report }: { report: QualityReport }) {
  const leftOut = leftOutText(report);
  return (
    <section aria-label="Results" className="mt-6">
      <p className="mb-3 text-sm text-zinc-600 dark:text-zinc-400">
        {report.start} to {report.end} (India time). {leftOut}
      </p>
      {report.truncated && (
        <p
          role="status"
          className="mb-3 max-w-3xl rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-200"
        >
          There were more runs than this table reads at once. Choose a shorter range to see them
          all.
        </p>
      )}
      {report.data.length === 0 ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          No finished runs in this range yet.
        </p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[56rem] border-collapse text-left text-sm">
            <caption className="sr-only">AI runs by operation, model and prompt</caption>
            <thead>
              <tr className="border-b border-zinc-300 dark:border-zinc-700">
                <th scope="col" className="py-2 pr-3">
                  Operation
                </th>
                <th scope="col" className="py-2 pr-3">
                  Model
                </th>
                <th scope="col" className="py-2 pr-3">
                  Prompt
                </th>
                <th scope="col" className="py-2 pr-3">
                  Runs
                </th>
                <th scope="col" className="py-2 pr-3" title={COLUMN_HELP.success}>
                  Worked
                </th>
                <th scope="col" className="py-2 pr-3" title={COLUMN_HELP.applied}>
                  Applied
                </th>
                <th scope="col" className="py-2 pr-3" title={COLUMN_HELP.kept}>
                  Kept as is
                </th>
                <th scope="col" className="py-2 pr-3">
                  Typical cost
                </th>
                <th scope="col" className="py-2">
                  Typical time
                </th>
              </tr>
            </thead>
            <tbody>
              {report.data.map((row, index) => (
                <Line key={index} row={row} />
              ))}
            </tbody>
          </table>
        </div>
      )}
      <dl className="mt-6 max-w-3xl space-y-1 text-sm text-zinc-600 dark:text-zinc-400">
        <div>
          <dt className="inline font-medium">Worked: </dt>
          <dd className="inline">{COLUMN_HELP.success}</dd>
        </div>
        <div>
          <dt className="inline font-medium">Applied: </dt>
          <dd className="inline">{COLUMN_HELP.applied}</dd>
        </div>
        <div>
          <dt className="inline font-medium">Kept as is: </dt>
          <dd className="inline">{COLUMN_HELP.kept}</dd>
        </div>
      </dl>
    </section>
  );
}

function Share({
  percent,
  part,
  whole,
  tooFew,
}: {
  percent: number | null;
  part: number;
  whole: number;
  tooFew: boolean;
}) {
  if (whole === 0) return <span>–</span>;
  return (
    <span className={tooFew ? "text-zinc-500" : undefined}>
      {percentText(percent)}
      <span className="block text-xs text-zinc-500">{ofText(part, whole)}</span>
    </span>
  );
}

function Line({ row }: { row: QualityRow }) {
  return (
    <tr className="border-b border-zinc-200 align-top dark:border-zinc-800">
      <th scope="row" className="py-2 pr-3 font-medium">
        {operationName(row.operation)}
      </th>
      <td className="py-2 pr-3">{row.model ?? "–"}</td>
      <td className="py-2 pr-3">{promptName(row)}</td>
      <td className="py-2 pr-3">
        {row.runs}
        {row.too_few && <span className="block text-xs text-zinc-500">too few to judge</span>}
      </td>
      <td className="py-2 pr-3">
        <Share
          percent={row.success_percent}
          part={row.succeeded}
          whole={row.succeeded + row.failed}
          tooFew={row.too_few}
        />
      </td>
      <td className="py-2 pr-3">
        <Share
          percent={row.applied_percent}
          part={row.applied}
          whole={row.offered}
          tooFew={row.too_few}
        />
      </td>
      <td className="py-2 pr-3">
        <Share
          percent={row.kept_percent}
          part={row.fields_kept}
          whole={row.fields_checked}
          tooFew={row.too_few}
        />
      </td>
      <td className="py-2 pr-3">{costText(row.median_cost_usd)}</td>
      <td className="py-2">{secondsText(row.median_seconds)}</td>
    </tr>
  );
}
