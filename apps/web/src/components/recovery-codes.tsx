"use client";

import { useState } from "react";

import { codesAsText } from "@/lib/second-factor";

const PRIMARY =
  "w-full rounded-md bg-zinc-900 px-3 py-2 text-sm font-medium text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";

/** The recovery codes, shown once, with a required "I saved them" before going on. */
export function RecoveryCodes({
  title,
  codes,
  onDone,
}: {
  title: string;
  codes: string[];
  onDone: () => void;
}) {
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState<"yes" | "no" | null>(null);

  async function copy() {
    try {
      await navigator.clipboard.writeText(codesAsText(codes));
      setCopied("yes");
    } catch {
      setCopied("no");
    }
  }

  return (
    <section aria-label={title} className="space-y-3 text-sm">
      <h2 className="font-medium">{title}</h2>
      <p>
        If you lose your phone, each of these codes lets you sign in once. They are shown{" "}
        <strong>only this one time</strong>. Keep them somewhere safe outside this browser, such as
        a password manager or a sheet of paper.
      </p>
      <ol
        aria-label="Recovery codes"
        className="grid grid-cols-2 gap-1 rounded-md border border-zinc-200 p-3 font-mono dark:border-zinc-800"
      >
        {codes.map((code) => (
          <li key={code}>{code}</li>
        ))}
      </ol>
      <button
        type="button"
        onClick={() => void copy()}
        className="rounded-md border border-zinc-300 px-3 py-1 dark:border-zinc-700"
      >
        Copy all
      </button>
      {copied === "yes" && <span role="status"> Copied.</span>}
      {copied === "no" && <span role="status"> Could not copy; write them down instead.</span>}
      <label className="flex items-start gap-2">
        <input
          type="checkbox"
          checked={saved}
          onChange={(event) => setSaved(event.target.checked)}
          className="mt-1"
        />
        <span>I have saved these codes somewhere safe.</span>
      </label>
      <button type="button" className={PRIMARY} disabled={!saved} onClick={onDone}>
        Continue
      </button>
    </section>
  );
}
