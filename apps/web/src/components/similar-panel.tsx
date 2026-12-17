"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { CLOSENESS_LABEL, refusalText, type Similar } from "@/lib/similar";
import { NETWORK } from "@/lib/use-catalogue";
import { STATE_LABEL, type State } from "@/lib/workflow";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const BUTTON =
  "rounded-md border border-zinc-300 px-2 py-1 text-xs disabled:opacity-60 dark:border-zinc-700";

/**
 * Find similar (F-04): the questions of the coaching closest in meaning to this one, closest first,
 * among those this person may open. Evidence only: nothing here changes either question. The API
 * says when the feature is off or the question is not prepared yet, and this panel says so.
 */
export function SimilarPanel({ questionId, stamp }: { questionId: string; stamp: number }) {
  const [found, setFound] = useState<Similar | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [fresh, setFresh] = useState(0);
  const ticket = useRef(0);

  const look = useCallback(async () => {
    const mine = ++ticket.current;
    try {
      const result = await api().GET("/api/v1/bank/similar", {
        params: { query: { master_id: questionId } },
      });
      if (mine !== ticket.current) return;
      if (result.data) {
        setFound(result.data);
        setNotice(null);
        setProblem(null);
        return;
      }
      const said = refusalText(result.error?.error.code);
      setFound(null);
      if (said) {
        setNotice(said);
        setProblem(null);
      } else if (result.response.status === 503) {
        setProblem("Finding similar questions took too long. Try again in a moment.");
      } else {
        setProblem(errorMessage(result.error, result.response.status));
      }
    } catch {
      if (mine === ticket.current) setProblem(NETWORK);
    }
  }, [questionId]);

  useEffect(() => {
    // `look` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void look();
  }, [look, stamp, fresh]);

  return (
    <section
      id="find-similar"
      aria-label="Similar questions"
      className="rounded-md border border-zinc-200 p-4 dark:border-zinc-800"
    >
      <div className="flex items-center justify-between gap-2">
        <h2 className="text-base font-semibold">Similar in meaning</h2>
        <button type="button" className={BUTTON} onClick={() => setFresh((n) => n + 1)}>
          Check again
        </button>
      </div>
      {problem && (
        <p role="alert" className={`mt-2 ${ALERT}`}>
          {problem}
        </p>
      )}
      {notice && (
        <p role="status" className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
          {notice}
        </p>
      )}
      {found === null && !notice && !problem && <p className="mt-2 text-sm">Looking…</p>}
      {found?.other_model && (
        <p role="status" className="mt-2 text-sm text-amber-800 dark:text-amber-300">
          A new model was chosen; this question is compared with the old one&apos;s until the bank
          is prepared again.
        </p>
      )}
      {found && found.data.length === 0 && (
        <p className="mt-2 text-sm text-emerald-800 dark:text-emerald-300">
          No question close in meaning was found.
        </p>
      )}
      {found && found.data.length > 0 && (
        <ul className="mt-2 grid gap-3">
          {found.data.map((item) => (
            <li
              key={item.question.question_id}
              className="rounded-md border border-zinc-200 p-3 text-sm dark:border-zinc-800"
            >
              <p>
                <Link
                  href={`/questions/${item.question.question_id}`}
                  className="font-mono underline"
                >
                  {item.question.code}
                </Link>{" "}
                <span className="text-zinc-600 dark:text-zinc-400">
                  {CLOSENESS_LABEL[item.closeness]}
                  {item.exact_duplicate ? " · also an exact duplicate" : ""} ·{" "}
                  {STATE_LABEL[item.question.state as State] ?? item.question.state}
                  {item.distance !== null ? ` · distance ${item.distance}` : ""}
                </span>
              </p>
              <p className="mt-1 break-words">{item.question.preview}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
