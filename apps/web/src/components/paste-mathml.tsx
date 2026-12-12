"use client";

import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { NETWORK } from "@/lib/use-catalogue";

const BUTTON = "rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700";
const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";

/**
 * A box for an equation copied as MathML (from a web page, or Word's "Copy as MathML"). The server
 * turns it into LaTeX (ADR-0029) and hands it back; nothing is saved until the person keeps it, and
 * it then goes through the same checks and the same renderer as a typed equation. A part the
 * server does not convert is refused whole, with a sentence, and nothing is guessed.
 */
export function PasteMathml({
  where,
  onUse,
  onCancel,
}: {
  where: string;
  onUse: (latex: string) => void;
  onCancel: () => void;
}) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function convert() {
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/equations/from-mathml", {
        body: { mathml: text },
      });
      if (data) onUse(data.latex);
      else setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-2 rounded-md border border-zinc-300 p-3 dark:border-zinc-700">
      <label className="grid gap-1 text-sm">
        <span>Paste MathML</span>
        <textarea
          aria-label={`${where}: MathML to convert`}
          rows={4}
          value={text}
          maxLength={20000}
          spellCheck={false}
          className="rounded-md border border-zinc-300 bg-transparent px-3 py-2 font-mono text-xs dark:border-zinc-700"
          onChange={(event) => setText(event.target.value)}
        />
      </label>
      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}
      <div className="flex gap-2">
        <button
          type="button"
          className={BUTTON}
          disabled={busy || text.trim() === ""}
          onClick={() => void convert()}
        >
          {busy ? "Converting…" : "Convert to LaTeX"}
        </button>
        <button type="button" className={BUTTON} onClick={onCancel}>
          Cancel
        </button>
      </div>
    </div>
  );
}
