"use client";

import type { components } from "@qbank/api-client";
import { QuestionPreview } from "@qbank/content-renderer";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { FORMATS, formatLabel } from "@/lib/question-content";
import { NETWORK } from "@/lib/use-catalogue";
import {
  MOST_VARIANTS,
  appliedText,
  groupsOf,
  isGoing,
  reasonText,
  requestText,
  type Applied,
  type GroupRow,
  type VariantRequest,
} from "@/lib/variants";

type Model = components["schemas"]["ModelChoiceOut"];
type Made = components["schemas"]["VariantItemOut"];
type Content = Record<string, unknown>;

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "rounded-md border border-zinc-300 bg-transparent px-2 py-1 text-sm dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const POLL_MS = 3000;

/**
 * Make variants (H-11): ask the AI for new questions that test the same idea, see the cost first,
 * follow the request, look at each proposal beside this question, and keep the ones ticked as
 * drafts of your own. Nothing is created until "Create drafts", and nothing is ever submitted or
 * published by the AI. The API decides what is allowed; this panel asks and reports.
 */
export function VariantsPanel({ questionId, source }: { questionId: string; source: Content }) {
  const [models, setModels] = useState<Model[]>([]);
  const [model, setModel] = useState("");
  const [rows, setRows] = useState<GroupRow[]>([{ count: "3", questionType: "", difficulty: "" }]);
  const [instruction, setInstruction] = useState("");
  const [estimate, setEstimate] = useState<string | null>(null);
  const [request, setRequest] = useState<VariantRequest | null>(null);
  const [picked, setPicked] = useState<number[]>([]);
  const [results, setResults] = useState<Applied[]>([]);
  const [made, setMade] = useState<Made[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadMade = useCallback(async () => {
    const { data } = await api().GET("/api/v1/questions/{question_id}/variants", {
      params: { path: { question_id: questionId } },
    });
    if (data) setMade(data);
  }, [questionId]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const { data } = await api().GET("/api/v1/ai/options");
        if (!cancelled && data) {
          setModels(data.models);
          setModel((chosen) => chosen || (data.models[0]?.id ?? ""));
        }
        await loadMade();
      } catch {
        if (!cancelled) setProblem(NETWORK);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [loadMade]);

  // While the request runs, ask again every few seconds.
  useEffect(() => {
    if (!isGoing(request) || request === null) return;
    const id = request.id;
    const timer = window.setTimeout(async () => {
      try {
        const { data } = await api().GET("/api/v1/variant-requests/{request_id}", {
          params: { path: { request_id: id } },
        });
        if (data) setRequest(data);
      } catch {
        setProblem(NETWORK);
      }
    }, POLL_MS);
    return () => window.clearTimeout(timer);
  }, [request]);

  async function ask(dryRun: boolean) {
    const checked = groupsOf(rows);
    if (!checked.ok) {
      setProblem(checked.message);
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/questions/{question_id}/variant-requests",
        {
          params: { path: { question_id: questionId }, query: { dry_run: dryRun } },
          body: { model_id: model, groups: checked.groups, instruction },
        },
      );
      if (!data) {
        setProblem(errorMessage(error, response.status));
        return;
      }
      if (dryRun) {
        setEstimate(
          data.estimate_usd === null || data.estimate_usd === undefined
            ? `${data.variants} variants. The model's price is not known, so the cost cannot be shown.`
            : `${data.variants} variants, costing at most US$ ${data.estimate_usd}, charged to you.`,
        );
      } else {
        setEstimate(null);
        setPicked([]);
        setResults([]);
        setRequest(data.request ?? null);
      }
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function cancel() {
    if (request === null) return;
    setBusy(true);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/variant-requests/{request_id}/cancel",
        { params: { path: { request_id: request.id } } },
      );
      if (data) setRequest(data);
      else setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function keep() {
    if (request === null || picked.length === 0) return;
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/variant-requests/{request_id}/apply",
        { params: { path: { request_id: request.id } }, body: { items: picked } },
      );
      if (data) {
        setRequest(data.request);
        setResults(data.results);
        setPicked([]);
        await loadMade();
      } else {
        setProblem(errorMessage(error, response.status));
      }
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  function setRow(index: number, change: Partial<GroupRow>) {
    setRows((current) => current.map((row, i) => (i === index ? { ...row, ...change } : row)));
    setEstimate(null);
  }

  const proposals = request?.variants.filter((v) => v.state === "PROPOSED" && v.content) ?? [];
  const notKept = request?.variants.filter((v) => v.state === "DROPPED" || v.state === "FAILED");

  return (
    <section
      aria-label="Make variants"
      className="grid gap-3 rounded-md border border-zinc-200 p-4 dark:border-zinc-800"
    >
      <div>
        <h2 className="text-base font-semibold">Make variants</h2>
        <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
          New questions on the same idea, for you to look at. Nothing is created until you keep
          some, and what you keep starts as your own draft, with this question&apos;s labels.
        </p>
      </div>
      {models.length === 0 ? (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          No AI model is available to you yet. An admin turns one on under Admin, AI.
        </p>
      ) : (
        <form
          aria-label="Variants to ask for"
          className="grid gap-2"
          onSubmit={(event) => {
            event.preventDefault();
            void ask(true);
          }}
        >
          {rows.map((row, index) => (
            <fieldset key={index} className="flex flex-wrap items-end gap-2">
              <legend className="sr-only">Group {index + 1}</legend>
              <label className="grid w-20 gap-1 text-sm">
                How many
                <input
                  className={FIELD}
                  inputMode="numeric"
                  value={row.count}
                  onChange={(event) => setRow(index, { count: event.target.value })}
                />
              </label>
              <label className="grid gap-1 text-sm">
                Format
                <select
                  className={FIELD}
                  value={row.questionType}
                  onChange={(event) => setRow(index, { questionType: event.target.value })}
                >
                  <option value="">Same as this question</option>
                  {FORMATS.map((format) => (
                    <option key={format.value} value={format.value}>
                      {format.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="grid w-28 gap-1 text-sm">
                Difficulty (1–10)
                <input
                  className={FIELD}
                  inputMode="numeric"
                  placeholder="Same"
                  value={row.difficulty}
                  onChange={(event) => setRow(index, { difficulty: event.target.value })}
                />
              </label>
              {rows.length > 1 && (
                <button
                  type="button"
                  className={BUTTON}
                  onClick={() => setRows((current) => current.filter((_, i) => i !== index))}
                >
                  Remove
                </button>
              )}
            </fieldset>
          ))}
          <div>
            <button
              type="button"
              className={BUTTON}
              disabled={rows.length >= MOST_VARIANTS}
              onClick={() =>
                setRows((current) => [...current, { count: "1", questionType: "", difficulty: "" }])
              }
            >
              Add a group
            </button>
          </div>
          <label className="grid gap-1 text-sm">
            Note for the AI (optional)
            <textarea
              className={FIELD}
              maxLength={500}
              rows={2}
              value={instruction}
              onChange={(event) => {
                setInstruction(event.target.value);
                setEstimate(null);
              }}
            />
          </label>
          <label className="grid max-w-sm gap-1 text-sm">
            Model
            <select
              className={FIELD}
              value={model}
              onChange={(event) => setModel(event.target.value)}
            >
              {models.map((choice) => (
                <option key={choice.id} value={choice.id}>
                  {choice.display_name} ({choice.provider})
                </option>
              ))}
            </select>
          </label>
          <div className="flex gap-2">
            <button type="submit" className={BUTTON} disabled={busy || isGoing(request)}>
              Check the cost
            </button>
            {estimate && (
              <button
                type="button"
                className={PRIMARY}
                disabled={busy}
                onClick={() => void ask(false)}
              >
                Start
              </button>
            )}
          </div>
          {estimate && <p className="text-sm">{estimate}</p>}
        </form>
      )}
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
      {request && (
        <div className="grid gap-3">
          <p role="status" className="text-sm">
            {requestText(request)}
          </p>
          {isGoing(request) && (
            <div>
              <button
                type="button"
                className={BUTTON}
                disabled={busy}
                onClick={() => void cancel()}
              >
                Stop
              </button>
            </div>
          )}
          {proposals.map((variant) => (
            <article
              key={variant.item_no}
              aria-label={`Variant ${variant.item_no}`}
              className="grid gap-2 rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
            >
              <label className="flex items-center gap-2 text-sm font-medium">
                <input
                  type="checkbox"
                  checked={picked.includes(variant.item_no)}
                  onChange={(event) =>
                    setPicked((current) =>
                      event.target.checked
                        ? [...current, variant.item_no]
                        : current.filter((n) => n !== variant.item_no),
                    )
                  }
                />
                Keep variant {variant.item_no} ({formatLabel(variant.question_type)}
                {variant.difficulty ? `, difficulty ${variant.difficulty}` : ""})
              </label>
              <div className="grid gap-3 md:grid-cols-2">
                <div>
                  <h3 className="text-xs font-semibold text-zinc-600 dark:text-zinc-400">
                    This question
                  </h3>
                  <QuestionPreview content={source} reveal />
                </div>
                <div>
                  <h3 className="text-xs font-semibold text-zinc-600 dark:text-zinc-400">
                    Variant {variant.item_no}
                  </h3>
                  <QuestionPreview content={variant.content ?? undefined} reveal />
                </div>
              </div>
            </article>
          ))}
          {proposals.length > 0 && (
            <div>
              <button
                type="button"
                className={PRIMARY}
                disabled={busy || picked.length === 0}
                onClick={() => void keep()}
              >
                Create drafts
              </button>
            </div>
          )}
          {notKept && notKept.length > 0 && (
            <ul className="grid gap-1 text-sm text-zinc-600 dark:text-zinc-400">
              {notKept.map((variant) => (
                <li key={variant.item_no}>
                  Variant {variant.item_no} was not kept: {reasonText(variant.reason)}.
                </li>
              ))}
            </ul>
          )}
          {results.length > 0 && (
            <ul className="grid gap-1 text-sm">
              {results.map((result) => (
                <li key={result.item_no}>
                  Variant {result.item_no}:{" "}
                  {result.question_id ? (
                    <Link href={`/questions/${result.question_id}`} className="underline">
                      {appliedText(result)}
                    </Link>
                  ) : (
                    appliedText(result)
                  )}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {made.length > 0 && (
        <div>
          <h3 className="text-sm font-semibold">Variants made from this question</h3>
          <ul className="mt-1 grid gap-1 text-sm">
            {made.map((item) => (
              <li key={item.question_id}>
                <Link href={`/questions/${item.question_id}`} className="font-mono underline">
                  {item.code}
                </Link>{" "}
                <span className="text-zinc-600 dark:text-zinc-400">
                  from version {item.source_version_number}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
