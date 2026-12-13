"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import {
  awaitedRunEnded,
  droppedText,
  estimateText,
  progressText,
  runState,
  dollars,
  type LinkRun,
  type LinkRunEstimate,
} from "@/lib/concept-link-runs";
import { NETWORK } from "@/lib/use-catalogue";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "w-full rounded-md border border-zinc-300 px-3 py-2 font-normal dark:border-zinc-700 dark:bg-zinc-950";
const BUTTON = "rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";

type Choice = { id: string; label: string };

/** How often a run that is still going is read again, in milliseconds. */
const POLL_MS = 4000;

/**
 * "Suggest links" for one subject (C-08): choose a model, see what it would cost, then start.
 * The AI proposes; every proposal waits in the review list above. Costs count against the
 * budget of the person who starts the run.
 */
export function LinkRuns({ subjectId, onFinished }: { subjectId: string; onFinished: () => void }) {
  const [models, setModels] = useState<Choice[]>([]);
  const [model, setModel] = useState("");
  const [runs, setRuns] = useState<LinkRun[]>([]);
  const [estimate, setEstimate] = useState<LinkRunEstimate | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const working = useRef(false);
  // A run was started here, or seen going, and its proposals have not been read yet.
  const awaiting = useRef(false);

  const loadRuns = useCallback(async () => {
    try {
      const { data } = await api().GET("/api/v1/taxonomy/concept-link-runs");
      if (data) setRuns(data.data.filter((r) => r.subject_id === subjectId));
    } catch {
      // The next read tries again; the page keeps what it shows.
    }
  }, [subjectId]);

  useEffect(() => {
    void (async () => {
      try {
        const answer = await api().GET("/api/v1/ai/models", {
          params: { query: { enabled: true, available: true, kind: "CHAT" } },
        });
        if (answer.data) {
          setModels(
            answer.data.data.map((m) => ({ id: m.id, label: `${m.display_name} (${m.provider})` })),
          );
        }
      } catch {
        setError(NETWORK);
      }
    })();
    // `loadRuns` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadRuns();
  }, [loadRuns]);

  // A run that is still going is read again until it ends; then the review list is refreshed.
  const running = runs.some((r) => r.state === "RUNNING");
  useEffect(() => {
    if (!running) return;
    awaiting.current = true;
    const timer = setInterval(() => void loadRuns(), POLL_MS);
    return () => clearInterval(timer);
  }, [running, loadRuns]);

  useEffect(() => {
    if (!awaitedRunEnded(awaiting.current, runs)) return;
    awaiting.current = false;
    onFinished();
  }, [runs, onFinished]);

  /** One request at a time: a second press while one is out does nothing. */
  async function ask(dryRun: boolean) {
    if (working.current || !model) return;
    working.current = true;
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: failure,
        response,
      } = await api().POST("/api/v1/taxonomy/concept-link-runs", {
        params: { header: { "Idempotency-Key": crypto.randomUUID() } },
        body: { subject_id: subjectId, model_id: model, dry_run: dryRun },
      });
      if (!data) {
        setError(errorMessage(failure as never, response.status));
      } else if (dryRun) {
        setEstimate(data as LinkRunEstimate);
      } else {
        setEstimate(null);
        awaiting.current = true;
        await loadRuns();
      }
    } catch {
      setError(NETWORK);
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  async function cancel(run: LinkRun) {
    if (working.current) return;
    working.current = true;
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: failure,
        response,
      } = await api().POST("/api/v1/taxonomy/concept-link-runs/{run_id}/cancel", {
        params: { path: { run_id: run.id } },
      });
      if (!data) setError(errorMessage(failure as never, response.status));
      await loadRuns();
    } catch {
      setError(NETWORK);
    } finally {
      working.current = false;
      setBusy(false);
    }
  }

  return (
    <section
      aria-label="Suggest links"
      className="space-y-3 rounded-lg border border-zinc-200 p-4 dark:border-zinc-800"
    >
      <h2 className="text-lg font-medium">Ask the AI for more links</h2>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        The AI reads the names of this subject&apos;s concepts and proposes what to learn first. It
        never sees questions. You see the cost before anything is sent, and one run goes at a time.
      </p>
      <label className="block max-w-md text-sm font-medium">
        Model
        <select
          name="model"
          value={model}
          onChange={(e) => {
            setModel(e.target.value);
            setEstimate(null);
          }}
          className={`${FIELD} mt-1`}
        >
          <option value="">Choose a model…</option>
          {models.map((m) => (
            <option key={m.id} value={m.id}>
              {m.label}
            </option>
          ))}
        </select>
      </label>
      {error && (
        <p role="alert" className={ALERT}>
          {error}
        </p>
      )}
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          disabled={busy || !model}
          onClick={() => void ask(true)}
          className={BUTTON}
        >
          Check the cost
        </button>
        {estimate && (
          <button type="button" disabled={busy} onClick={() => void ask(false)} className={PRIMARY}>
            Start
          </button>
        )}
      </div>
      {estimate && <p role="status">{estimateText(estimate)}</p>}

      {runs.length > 0 && (
        <ul aria-label="Recent runs" className="space-y-2 text-sm">
          {runs.map((run) => {
            const left = droppedText(run.dropped);
            return (
              <li
                key={run.id}
                className="rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
              >
                <p>
                  <strong>{runState(run.state)}</strong> · {progressText(run)} · {run.proposed}{" "}
                  {run.proposed === 1 ? "link" : "links"} proposed · cost {dollars(run.cost_usd)}
                </p>
                {left && <p className="text-zinc-600 dark:text-zinc-400">Not saved: {left}.</p>}
                {run.error_code && (
                  <p className="text-zinc-600 dark:text-zinc-400">Stopped: {run.error_code}.</p>
                )}
                {run.state === "RUNNING" && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => void cancel(run)}
                    className={`${BUTTON} mt-2`}
                  >
                    Cancel
                  </button>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
