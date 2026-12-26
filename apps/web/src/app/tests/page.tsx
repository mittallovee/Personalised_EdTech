"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import {
  EMPTY,
  TYPES,
  buildBody,
  printPath,
  problemText,
  type BuildBody,
  type Drawn,
  type Form,
  type TestRow,
} from "@/lib/quick-tests";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

/** Quick tests (M14 14i): draw published questions into a paper and print it with an answer key. */
export default function TestsPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();

  if (loadError) {
    return (
      <main className="p-8">
        <p role="alert" className={ALERT}>
          {loadError}
        </p>
        <button type="button" onClick={retry} className="mt-4 underline">
          Try again
        </button>
      </main>
    );
  }
  if (!me) return <main className="p-8">Loading…</main>;

  return (
    <AppShell me={me} current="tests" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Tests</h1>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      <p className="mt-2 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
        Draw published questions into a paper (one question for each family of questions). The same
        seed gives the same paper. A saved test keeps the exact version of each question, so later
        edits never change it. Print it, or save it as PDF from the print window.
      </p>
      <p className="mt-2 text-sm">
        <Link href="/tests/paper" className="underline">
          Make a test paper to an exam pattern
        </Link>{" "}
        (subjects, chapters, sections with marks, difficulty, preview with swap).
      </p>
      <Builder />
    </AppShell>
  );
}

function Builder() {
  const [form, setForm] = useState<Form>(EMPTY);
  const [preview, setPreview] = useState<Drawn | null>(null);
  const [saved, setSaved] = useState<TestRow[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data, error, response } = await api().GET("/api/v1/quick-tests");
      if (data) setSaved(data);
      else setProblem(problemText(error, response.status) ?? errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    }
  }, []);

  useEffect(() => {
    // Loading what was saved before is the one thing this screen does on its own.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function run(save: boolean) {
    const body: BuildBody | string = buildBody(form);
    if (typeof body === "string") {
      setProblem(body);
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      if (save) {
        const { data, error, response } = await api().POST("/api/v1/quick-tests", { body });
        if (!data) {
          setProblem(problemText(error, response.status) ?? errorMessage(error, response.status));
          return;
        }
        setPreview(null);
        await load();
      } else {
        const { data, error, response } = await api().POST("/api/v1/quick-tests/draw", { body });
        if (!data) {
          setProblem(problemText(error, response.status) ?? errorMessage(error, response.status));
          return;
        }
        setPreview(data);
        setForm({ ...form, seed: String(data.seed) });
      }
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-6 grid max-w-3xl gap-6">
      <form
        className="grid gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          void run(false);
        }}
      >
        <label className="grid gap-1 text-sm">
          Name
          <input
            className={FIELD}
            value={form.name}
            maxLength={120}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
        </label>
        <fieldset className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          <legend className="text-sm">How many questions of each type</legend>
          {TYPES.map((t) => (
            <label key={t.key} className="grid gap-1 text-sm">
              {t.label}
              <input
                className={FIELD}
                inputMode="numeric"
                value={form.counts[t.key] ?? ""}
                onChange={(e) =>
                  setForm({ ...form, counts: { ...form.counts, [t.key]: e.target.value } })
                }
              />
            </label>
          ))}
        </fieldset>
        <div className="flex flex-wrap gap-3">
          <label className="grid gap-1 text-sm">
            Easiest (1 to 10)
            <input
              className={FIELD}
              inputMode="numeric"
              value={form.minDifficulty}
              onChange={(e) => setForm({ ...form, minDifficulty: e.target.value })}
            />
          </label>
          <label className="grid gap-1 text-sm">
            Hardest (1 to 10)
            <input
              className={FIELD}
              inputMode="numeric"
              value={form.maxDifficulty}
              onChange={(e) => setForm({ ...form, maxDifficulty: e.target.value })}
            />
          </label>
          <label className="grid gap-1 text-sm">
            Seed (empty for a new paper)
            <input
              className={FIELD}
              inputMode="numeric"
              value={form.seed}
              onChange={(e) => setForm({ ...form, seed: e.target.value })}
            />
          </label>
        </div>
        <div className="flex gap-2">
          <button type="submit" className={BUTTON} disabled={busy}>
            Preview
          </button>
          <button type="button" className={BUTTON} disabled={busy} onClick={() => void run(true)}>
            Save test
          </button>
        </div>
      </form>

      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}

      {preview && (
        <section aria-label="Preview">
          <h2 className="text-lg font-medium">Preview (seed {preview.seed})</h2>
          <ol className="mt-2 list-decimal pl-6 text-sm">
            {preview.picks.map((p) => (
              <li key={p.master_id}>
                {p.code} <span className="text-zinc-500">{p.question_type}</span>
              </li>
            ))}
          </ol>
          <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
            Press Save test to keep this paper. The seed above is now filled in, so Preview again
            gives the same paper.
          </p>
        </section>
      )}

      <section aria-label="Saved tests">
        <h2 className="text-lg font-medium">Saved tests</h2>
        {saved === null ? (
          <p className="mt-2 text-sm">Loading…</p>
        ) : saved.length === 0 ? (
          <p className="mt-2 text-sm">Nothing saved yet.</p>
        ) : (
          <ul className="mt-2 grid gap-2 text-sm">
            {saved.map((t) => (
              <li key={t.id} className="flex flex-wrap items-center gap-3">
                <span className="font-medium">{t.name}</span>
                <span className="text-zinc-500">seed {t.seed}</span>
                <a
                  className="underline"
                  href={printPath(t.id, false)}
                  target="_blank"
                  rel="noreferrer"
                >
                  Print paper and answer key
                </a>
                <a
                  className="underline"
                  href={printPath(t.id, true)}
                  target="_blank"
                  rel="noreferrer"
                >
                  With solutions
                </a>
                <a
                  className="underline"
                  href={`/api/v1/quick-tests/${encodeURIComponent(t.id)}/word`}
                  download
                >
                  Word
                </a>
                <a
                  className="underline"
                  href={`/api/v1/quick-tests/${encodeURIComponent(t.id)}/print?solutions_only=true`}
                  target="_blank"
                  rel="noreferrer"
                >
                  Solutions booklet
                </a>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
