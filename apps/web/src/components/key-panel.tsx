"use client";

import { useState } from "react";

import { api, errorMessage, ifMatch } from "@/lib/api";
import type { Candidate } from "@/lib/ingest";
import { pairingText, pairingTone, keyButtonLabel } from "@/lib/ingest-groups";
import { NETWORK } from "@/lib/use-catalogue";

const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const TONE = {
  ok: "border-emerald-300 bg-emerald-50 dark:border-emerald-800 dark:bg-emerald-950",
  look: "border-amber-300 bg-amber-50 dark:border-amber-800 dark:bg-amber-950",
  quiet: "border-zinc-200 dark:border-zinc-800",
} as const;

/**
 * What the paper's answer key says about this question (M9, G-07), beside what the page printed. It
 * is only a suggestion: the answer changes only when the person presses the button, and then it
 * goes through the same checks as a typed one. The server decides every match.
 */
export function KeyPanel({
  candidate,
  unsaved,
  onUsed,
}: {
  candidate: Candidate;
  unsaved: boolean;
  onUsed: (updated: Candidate) => void;
}) {
  const [withSolution, setWithSolution] = useState(false);
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const key = candidate.key;
  const usable =
    candidate.state === "NEW" &&
    key !== null &&
    ["MATCHED", "CONFLICT"].includes(candidate.pairing);

  async function use() {
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/ingest/candidates/{candidate_id}/use-key",
        {
          params: {
            path: { candidate_id: candidate.id },
            header: { "If-Match": ifMatch(candidate.revision) },
          },
          body: { include_solution: withSolution },
        },
      );
      if (data) onUsed(data);
      else setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section
      aria-label="Answer key"
      className={`grid gap-2 rounded-md border p-3 text-sm ${TONE[pairingTone(candidate.pairing)]}`}
    >
      <h3 className="font-medium">Answer key</h3>
      {candidate.printed_number && (
        <p className="text-zinc-600 dark:text-zinc-400">
          Printed as number {candidate.printed_number}
          {candidate.section ? `, ${candidate.section}` : ""}.
        </p>
      )}
      <p role="status">{pairingText(candidate.pairing)}.</p>
      {candidate.pairing_note && <p>{candidate.pairing_note}</p>}
      {key && (
        <>
          <dl className="grid gap-1">
            <div>
              <dt className="inline font-medium">The key says: </dt>
              <dd className="inline">{key.answer_text ?? "no answer"}</dd>
            </div>
            {key.solution_text && (
              <div>
                <dt className="inline font-medium">Its solution: </dt>
                <dd className="inline whitespace-pre-wrap">{key.solution_text}</dd>
              </div>
            )}
          </dl>
          <p className="text-zinc-600 dark:text-zinc-400">
            From {key.file_name}, page {key.page_no}
            {key.confidence !== "HIGH"
              ? ` (read with ${key.confidence.toLowerCase()} confidence)`
              : ""}
            .
          </p>
        </>
      )}
      {usable && (
        <div className="grid gap-2">
          {key?.solution_text && (
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={withSolution}
                onChange={(event) => setWithSolution(event.target.checked)}
              />
              Also use its solution
            </label>
          )}
          <button
            type="button"
            className={BUTTON}
            disabled={busy || unsaved}
            onClick={() => void use()}
          >
            {busy ? "Using…" : keyButtonLabel(key)}
          </button>
          {unsaved && <p className="text-zinc-600">Save your changes first.</p>}
        </div>
      )}
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
    </section>
  );
}
