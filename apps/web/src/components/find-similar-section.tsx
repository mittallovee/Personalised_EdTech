"use client";

import { useCallback, useEffect, useState } from "react";

import { parseAmount } from "@/lib/ai-admin";
import { api, errorMessage, ifMatch } from "@/lib/api";
import {
  embeddingStateText,
  estimateText,
  lastStopText,
  type Backfill,
  type Embedding,
} from "@/lib/similar";
import { NETWORK } from "@/lib/use-catalogue";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const OK =
  "rounded-md bg-green-50 px-3 py-2 text-sm text-green-800 dark:bg-green-950 dark:text-green-200";
const FIELD =
  "rounded-md border border-zinc-300 bg-transparent px-2 py-1 text-sm dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

const PROGRESS_MS = 3000;

type Choice = { id: string; label: string };
type Message = { ok: boolean; text: string };

/**
 * Find similar (F-04, M11): the switch, the embedding model, the monthly cap, preparing the bank
 * (with the cost shown first) and deleting what was prepared. The API decides what is allowed and
 * who is charged; this section asks and reports.
 */
export function FindSimilarSection({ version }: { version: number }) {
  const [state, setState] = useState<Embedding | null>(null);
  const [choices, setChoices] = useState<Choice[]>([]);
  const [enabled, setEnabled] = useState(false);
  const [model, setModel] = useState("");
  const [cap, setCap] = useState("5");
  const [estimate, setEstimate] = useState<Backfill | null>(null);
  const [message, setMessage] = useState<Message | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [settings, models] = await Promise.all([
        api().GET("/api/v1/ai/embedding"),
        api().GET("/api/v1/ai/models", {
          params: { query: { enabled: true, available: true, kind: "EMBEDDING" } },
        }),
      ]);
      if (settings.data) {
        setState(settings.data);
        setEnabled(settings.data.enabled);
        setModel(settings.data.model?.id ?? "");
        setCap(settings.data.monthly_cap_usd);
      }
      if (models.data) {
        setChoices(
          models.data.data.map((m) => ({ id: m.id, label: `${m.display_name} (${m.provider})` })),
        );
      }
    } catch {
      setMessage({ ok: false, text: NETWORK });
    }
  }, []);

  useEffect(() => {
    // `load` sets state only after the network calls return, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load, version]);

  // While the bank is being prepared, read the progress again every few seconds. Only the state
  // is read again, so what the admin is typing in the form stays as it is.
  useEffect(() => {
    if (!state?.preparing) return;
    const timer = window.setTimeout(async () => {
      try {
        const { data } = await api().GET("/api/v1/ai/embedding");
        if (data) setState(data);
      } catch {
        setMessage({ ok: false, text: NETWORK });
      }
    }, PROGRESS_MS);
    return () => window.clearTimeout(timer);
  }, [state]);

  async function act(work: () => Promise<Message | null>) {
    setBusy(true);
    setMessage(null);
    try {
      setMessage(await work());
      await load();
    } catch {
      setMessage({ ok: false, text: NETWORK });
    } finally {
      setBusy(false);
    }
  }

  function save() {
    const amount = parseAmount(cap, { maxDecimals: 2, max: 10000, allowEmpty: false });
    if (!amount.ok || state === null) {
      setMessage({ ok: false, text: amount.ok ? NETWORK : amount.message });
      return;
    }
    void act(async () => {
      const { data, error, response } = await api().PUT("/api/v1/ai/embedding", {
        params: { header: { "If-Match": ifMatch(state.revision) } },
        body: {
          enabled,
          model_id: model === "" ? null : model,
          monthly_cap_usd: amount.value ?? "0",
        },
      });
      return data
        ? {
            ok: true,
            text: data.enabled
              ? "Saved. New and changed questions are prepared from now on."
              : "Saved. Find similar is off.",
          }
        : { ok: false, text: errorMessage(error, response.status) };
    });
  }

  function prepare(dryRun: boolean) {
    void act(async () => {
      const { data, error, response } = await api().POST("/api/v1/ai/embedding/backfill", {
        params: { query: { dry_run: dryRun } },
      });
      if (!data) return { ok: false, text: errorMessage(error, response.status) };
      setEstimate(dryRun ? data : null);
      return dryRun
        ? null
        : { ok: true, text: "Preparing the bank. This page shows the progress." };
    });
  }

  function cancel() {
    void act(async () => {
      const { error, response } = await api().POST("/api/v1/ai/embedding/backfill/cancel");
      return response.ok
        ? { ok: true, text: "Stopped after the batch being sent." }
        : { ok: false, text: errorMessage(error, response.status) };
    });
  }

  function remove() {
    void act(async () => {
      const { data, error, response } = await api().DELETE("/api/v1/ai/embedding");
      return data
        ? { ok: true, text: `Deleted what was prepared for ${data.deleted} questions.` }
        : { ok: false, text: errorMessage(error, response.status) };
    });
  }

  const stop = lastStopText(state?.last_stop);
  return (
    <section aria-label="Find similar" className="grid gap-3">
      <div>
        <h2 className="text-lg font-medium">Find similar</h2>
        <p className="mt-1 max-w-2xl text-sm text-zinc-700 dark:text-zinc-300">
          Shows the questions closest in meaning to a question. When it is on, the text of your
          coaching&apos;s questions (drafts too) is sent to the chosen provider with your own key,
          and the cost is charged to the admin who switched it on, up to the monthly cap.
        </p>
      </div>
      {state && (
        <p role="status" className="text-sm">
          {embeddingStateText(state)}
          {state.charged_to ? ` Charged to ${state.charged_to}.` : ""}
        </p>
      )}
      {stop && <p className="text-sm text-amber-800 dark:text-amber-300">{stop}</p>}
      <form
        aria-label="Find similar settings"
        className="flex flex-wrap items-end gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          save();
        }}
      >
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={enabled}
            onChange={(event) => setEnabled(event.target.checked)}
          />
          On
        </label>
        <label className="grid min-w-64 gap-1 text-sm">
          Embedding model
          <select
            className={FIELD}
            value={model}
            onChange={(event) => setModel(event.target.value)}
          >
            <option value="">None chosen</option>
            {choices.map((choice) => (
              <option key={choice.id} value={choice.id}>
                {choice.label}
              </option>
            ))}
          </select>
        </label>
        <label className="grid w-32 gap-1 text-sm">
          Monthly cap (US$)
          <input
            className={FIELD}
            inputMode="decimal"
            value={cap}
            onChange={(event) => setCap(event.target.value)}
          />
        </label>
        <button type="submit" disabled={busy || state === null} className={PRIMARY}>
          Save
        </button>
      </form>
      {choices.length === 0 && (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          No embedding model is turned on yet. Refresh the OpenAI or Google model list above and
          turn one on.
        </p>
      )}
      {state?.enabled && (
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" className={BUTTON} disabled={busy} onClick={() => prepare(true)}>
            Check the cost of preparing the bank
          </button>
          {state.preparing && (
            <button type="button" className={BUTTON} disabled={busy} onClick={cancel}>
              Stop preparing
            </button>
          )}
        </div>
      )}
      {estimate && (
        <div className="grid gap-2 rounded-md border border-zinc-200 p-3 text-sm dark:border-zinc-800">
          <p>{estimateText(estimate.due, estimate.estimate_usd)}</p>
          {estimate.due > 0 && (
            <div className="flex gap-2">
              <button
                type="button"
                className={PRIMARY}
                disabled={busy}
                onClick={() => prepare(false)}
              >
                Prepare the bank
              </button>
              <button type="button" className={BUTTON} onClick={() => setEstimate(null)}>
                Not now
              </button>
            </div>
          )}
        </div>
      )}
      {state && !state.enabled && state.ready > 0 && (
        <div>
          <button type="button" className={BUTTON} disabled={busy} onClick={remove}>
            Delete what was prepared
          </button>
        </div>
      )}
      {message && (
        <p role={message.ok ? "status" : "alert"} className={message.ok ? OK : ALERT}>
          {message.text}
        </p>
      )}
    </section>
  );
}
