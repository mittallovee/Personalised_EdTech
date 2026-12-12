"use client";

import type { components, ErrorResponse } from "@qbank/api-client";
import Link from "next/link";
import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { rowsFor, variableNames, type Variable } from "@/lib/template";
import { NETWORK } from "@/lib/use-catalogue";

type Version = components["schemas"]["NumericVersionOut"];

const FIELD =
  "w-full rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const PARTS = ["minimum", "maximum", "step"] as const;

/** Value ranges and answer formula of a template numerical, and its versions (Q-08). */
export function TemplatePanel({
  questionId,
  content,
  prepare,
}: {
  questionId: string;
  content: Record<string, unknown>;
  prepare: () => Promise<boolean>; // save the text first: versions are made from what is saved
}) {
  const [known, setKnown] = useState<Variable[]>([]);
  const [formula, setFormula] = useState("");
  const [count, setCount] = useState(5);
  const [loaded, setLoaded] = useState(false);
  const [preview, setPreview] = useState<{ seed: number; versions: Version[] } | null>(null);
  const [made, setMade] = useState<Version[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const rows = rowsFor(variableNames(content), known);
  const path = { question_id: questionId };

  function failed(error: unknown, status: number) {
    setProblem(errorMessage(error as ErrorResponse | undefined, status));
  }

  async function run(work: () => Promise<void>) {
    setBusy(true);
    setProblem(null);
    try {
      await work();
    } catch {
      setProblem(NETWORK);
    }
    setBusy(false);
  }

  function load() {
    void run(async () => {
      const { data, error, response } = await api().GET(
        "/api/v1/questions/{question_id}/template",
        {
          params: { path },
        },
      );
      if (!data) return failed(error, response.status);
      setKnown(data.template?.variables ?? []);
      setFormula(data.template?.formula ?? "");
      setLoaded(true);
    });
  }

  /** Save the ranges, then preview versions, or make the previewed ones as drafts. */
  function generate(create: boolean) {
    void run(async () => {
      setMade([]);
      if (!(await prepare())) {
        setProblem("Save the question first: the latest text has not been saved.");
        return;
      }
      const saved = await api().PUT("/api/v1/questions/{question_id}/template", {
        params: { path },
        body: { variables: rows, formula },
      });
      if (!saved.data) return failed(saved.error, saved.response.status);
      const seed = create && preview ? preview.seed : Math.floor(Math.random() * 2 ** 31);
      const { data, error, response } = await api().POST(
        "/api/v1/questions/{question_id}/template/versions",
        { params: { path }, body: { count, seed, create } },
      );
      if (!data) return failed(error, response.status);
      if (create) {
        setMade(data.versions);
        setPreview(null);
      } else setPreview({ seed, versions: data.versions });
    });
  }

  return (
    <details
      className="rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
      onToggle={(event) => {
        if (event.currentTarget.open && !loaded) load();
      }}
    >
      <summary className="cursor-pointer text-sm font-medium">Versions from a template</summary>
      <div className="mt-2 grid gap-2 text-sm">
        <p className="text-zinc-600 dark:text-zinc-400">
          Write <code>[[u]]</code> in the text where a value goes, and <code>[[answer]]</code> in
          the solution for the result.
        </p>
        {problem && (
          <p role="alert" className="text-red-700 dark:text-red-300">
            {problem}
          </p>
        )}
        {loaded && rows.length === 0 && <p>The text has no placeholder yet.</p>}
        {loaded && rows.length > 0 && (
          <>
            {rows.map((row) => (
              <fieldset key={row.name} className="grid grid-cols-3 gap-2">
                <legend className="font-medium">{row.name}</legend>
                {PARTS.map((part) => (
                  <label key={part} className="capitalize">
                    {part}
                    <input
                      className={FIELD}
                      inputMode="decimal"
                      value={row[part]}
                      onChange={(event) => {
                        setPreview(null);
                        const next = { ...row, [part]: event.target.value };
                        setKnown(rows.map((r) => (r.name === row.name ? next : r)));
                      }}
                    />
                  </label>
                ))}
              </fieldset>
            ))}
            <label>
              Answer formula
              <input
                className={FIELD}
                value={formula}
                placeholder="u * t"
                maxLength={200}
                onChange={(event) => {
                  setPreview(null);
                  setFormula(event.target.value);
                }}
              />
            </label>
            <label>
              How many
              <input
                className={FIELD}
                type="number"
                min={1}
                max={50}
                value={count}
                onChange={(event) => {
                  setPreview(null);
                  setCount(Number(event.target.value));
                }}
              />
            </label>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                className={BUTTON}
                disabled={busy || !formula}
                onClick={() => generate(false)}
              >
                Preview
              </button>
              <button
                type="button"
                className={BUTTON}
                disabled={busy || !preview?.versions.length}
                onClick={() => generate(true)}
              >
                Make these drafts
              </button>
            </div>
          </>
        )}
        {preview && (
          <ul aria-label="Preview">
            {preview.versions.map((version) => (
              <li key={JSON.stringify(version.values)}>
                {Object.entries(version.values)
                  .map(([name, value]) => `${name} = ${value}`)
                  .join(", ")}
                : answer {version.answer}
              </li>
            ))}
            {preview.versions.length === 0 && <li>No values in these ranges give an answer.</li>}
          </ul>
        )}
        {made.length > 0 && (
          <p role="status">
            Made {made.length} drafts:{" "}
            {made.map((version) => (
              <Link
                key={version.question_id}
                className="mr-2 underline"
                href={`/questions/${version.question_id}`}
              >
                {version.code}
              </Link>
            ))}
          </p>
        )}
      </div>
    </details>
  );
}
