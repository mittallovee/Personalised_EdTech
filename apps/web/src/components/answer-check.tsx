"use client";

import type { components, ErrorResponse } from "@qbank/api-client";
import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { OUTCOME_TEXT, answerText, type AnswerCheck } from "@/lib/answer-check";

type Model = components["schemas"]["ModelChoiceOut"];

const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

/** The key beside what each model answered. */
export function CheckAnswers({ check }: { check: AnswerCheck }) {
  return (
    <ul className="text-sm">
      <li>Stored key: {answerText(check.key)}</li>
      {check.answers.map((one) => (
        <li key={one.model}>
          {one.model}: {answerText(one.answer)}
          {one.agrees === false && " (disagrees)"}
        </li>
      ))}
    </ul>
  );
}

/** Ask two models to solve this question (Q-01). `working` saves first and keeps the text still. */
export function AnswerCheckForm({
  questionId,
  models,
  busy,
  working,
}: {
  questionId: string;
  models: Model[];
  busy: boolean;
  working: (work: () => Promise<void>) => Promise<void>;
}) {
  const [first, setFirst] = useState(models[0]?.id ?? "");
  const [second, setSecond] = useState(models[1]?.id ?? "");
  const [result, setResult] = useState<AnswerCheck | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  function run() {
    void working(async () => {
      setProblem(null);
      setResult(null);
      const { data, error, response } = await api().POST(
        "/api/v1/questions/{question_id}/answer-checks",
        { params: { path: { question_id: questionId } }, body: { model_ids: [first, second] } },
      );
      if (data) setResult(data);
      else setProblem(errorMessage(error as ErrorResponse | undefined, response.status));
    });
  }

  if (models.length < 2) return null;
  return (
    <section aria-label="Answer check" className="grid gap-2">
      <h3 className="text-base font-semibold">Check the answer with two models</h3>
      <div className="flex flex-wrap items-end gap-3">
        {(
          [
            ["First model", first, setFirst],
            ["Second model", second, setSecond],
          ] as const
        ).map(([label, value, set]) => (
          <label key={label} className="grid gap-1 text-sm">
            {label}
            <select className={FIELD} value={value} onChange={(e) => set(e.target.value)}>
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.display_name}
                </option>
              ))}
            </select>
          </label>
        ))}
        <button type="button" className={BUTTON} disabled={busy || first === second} onClick={run}>
          Check answer (two paid runs)
        </button>
      </div>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      {result && (
        <div role="status" className="grid gap-1">
          <p className="text-sm font-medium">{OUTCOME_TEXT[result.outcome]}</p>
          <CheckAnswers check={result} />
        </div>
      )}
    </section>
  );
}
