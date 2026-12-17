"use client";

import type { ErrorResponse } from "@qbank/api-client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import type { AnswerCheck } from "@/lib/answer-check";
import { NETWORK } from "@/lib/use-catalogue";

import { CheckAnswers } from "./answer-check";

const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

/** Answers a model disputes (Q-01), for a reviewer to look at and close. Hidden when there are
 * none, and from people who may not review (the API answers them 403). */
export function Disagreements() {
  const [checks, setChecks] = useState<AnswerCheck[]>([]);
  const [problem, setProblem] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const { data } = await api().GET("/api/v1/answer-checks");
      if (data) setChecks(data.data);
    } catch {
      setProblem(NETWORK);
    }
  }, []);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function close(id: string, note: string) {
    setProblem(null);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/answer-checks/{check_id}/resolve",
        { params: { path: { check_id: id } }, body: { note } },
      );
      if (!data) setProblem(errorMessage(error as ErrorResponse | undefined, response.status));
      await load();
    } catch {
      setProblem(NETWORK);
    }
  }

  if (checks.length === 0 && !problem) return null;
  return (
    <section aria-labelledby="disagreements" className="mt-8 grid max-w-5xl gap-3">
      <h2 id="disagreements" className="text-lg font-semibold">
        Answers a model disputes ({checks.length})
      </h2>
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      <ul className="grid gap-3">
        {checks.map((check) => (
          <li
            key={check.id}
            className="grid gap-2 rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
          >
            <Link href={`/questions/${check.question_id}`} className="text-sm underline">
              Open the question
            </Link>
            {check.question_changed && (
              <p className="text-sm text-amber-800 dark:text-amber-300">
                The question has been edited since this check.
              </p>
            )}
            <CheckAnswers check={check} />
            <form
              className="flex flex-wrap items-end gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                const note = new FormData(event.currentTarget).get("note");
                if (typeof note === "string" && note.trim()) void close(check.id, note);
              }}
            >
              <label className="grid gap-1 text-sm">
                What you found
                <input name="note" required maxLength={1000} className={FIELD} />
              </label>
              <button type="submit" className={BUTTON}>
                Close
              </button>
            </form>
          </li>
        ))}
      </ul>
    </section>
  );
}
