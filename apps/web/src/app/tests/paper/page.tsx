"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { PaperQuestion } from "@/components/paper-question";
import { api, errorMessage } from "@/lib/api";
import {
  CUSTOM,
  LEVELS,
  PRESETS,
  ROW_TYPES,
  borrowedText,
  paperProblem,
  patternBody,
  perSubject,
  recipeKey,
  printLink,
  shortageText,
  stillToPlace,
  typeLabel,
  type PaperForm,
  type PatternDraw,
  type PatternPick,
  type RowForm,
  type SubjectChoice,
} from "@/lib/paper";
import {
  loadChapters,
  loadSubjectsByName,
  type Chapter,
  type SubjectByName,
} from "@/lib/paper-syllabus";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";
import { usePaperTexts } from "@/lib/use-paper-texts";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "rounded-md border border-zinc-300 bg-white px-2 py-1 text-sm dark:border-zinc-700 dark:bg-zinc-900";
const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const NOTE = "text-sm text-zinc-600 dark:text-zinc-400";

type Picked = {
  name: string;
  classChoice: string;
  full: boolean;
  chapterIds: string[];
  counts: Record<string, string>;
};

/** The test paper creator (M15, J-01): pattern, subjects, chapters, difficulty, preview, save. */
export default function PaperPage() {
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
    <AppShell me={me} current="test-paper" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Make a test paper</h1>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      <p className={`mt-2 max-w-3xl ${NOTE}`}>
        Choose the exam pattern, the subjects and chapters, and how hard it should be. Preview the
        questions, swap or remove any, then save and download the paper, the answer key and the
        solutions.{" "}
        <Link href="/tests" className="underline">
          Back to Tests
        </Link>
      </p>
      <Creator />
    </AppShell>
  );
}

function Creator() {
  const [preset, setPreset] = useState(PRESETS[0]!.key);
  const [rows, setRows] = useState<RowForm[]>(PRESETS[0]!.rows);
  const [all, setAll] = useState<SubjectByName[] | null>(null);
  const [picked, setPicked] = useState<Picked[]>([]);
  const [chapters, setChapters] = useState<Record<string, Chapter[]>>({});
  const [level, setLevel] = useState("MEDIUM");
  const [mix, setMix] = useState<[string, string, string]>(["30", "50", "20"]);
  const [sources, setSources] = useState<{ name: string; questions: number }[] | null>(null);
  const [chosenSources, setChosenSources] = useState<string[]>([]);
  const [leaveOutUsed, setLeaveOutUsed] = useState(true);
  const [otherChapters, setOtherChapters] = useState(false);
  const [nearDifficulty, setNearDifficulty] = useState(false);
  const [seed, setSeed] = useState("");
  const [name, setName] = useState("");
  const [draw, setDraw] = useState<PatternDraw | null>(null);
  const [paper, setPaper] = useState<PatternPick[]>([]);
  const [avoid, setAvoid] = useState<string[]>([]);
  const texts = usePaperTexts();
  const [previewKey, setPreviewKey] = useState("");
  const [savedId, setSavedId] = useState<string | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    void (async () => {
      try {
        const [subjects, found] = await Promise.all([
          loadSubjectsByName(),
          api().GET("/api/v1/quick-tests/sources"),
        ]);
        if (!live) return;
        setAll(subjects);
        if (found.data) setSources(found.data);
        else
          setProblem(
            paperProblem(found.error, found.response.status) ??
              errorMessage(found.error, found.response.status),
          );
      } catch {
        if (live) setProblem(NETWORK);
      }
    })();
    return () => {
      live = false;
    };
  }, []);

  const current = PRESETS.find((p) => p.key === preset);
  const chapterName = useMemo(() => {
    const names = new Map(
      Object.values(chapters)
        .flat()
        .map((c) => [c.id, c.name]),
    );
    return (id: string) => names.get(id) ?? "Another chapter";
  }, [chapters]);

  function subjectIdsOf(p: Picked): string[] {
    const subject = all?.find((s) => s.name === p.name);
    if (!subject) return [];
    return subject.classes
      .filter((c) => p.classChoice === "BOTH" || c.classId === p.classChoice)
      .map((c) => c.subjectId);
  }

  const choices: SubjectChoice[] = picked.map((p) => ({
    subjectIds: subjectIdsOf(p),
    chapterIds: p.full ? [] : p.chapterIds,
    counts: p.full ? {} : p.counts,
    full: p.full,
  }));

  const form: PaperForm = {
    name,
    rows,
    subjects: choices,
    mix: level === "ANY" ? null : mix,
    sources: chosenSources,
    leaveOutUsed,
    otherChapters,
    nearDifficulty,
    seed,
  };

  const stale = draw !== null && previewKey !== recipeKey(form);
  const allShown = paper.length > 0 && paper.every((p) => texts.shown.has(p.master_id));

  function changeRows(next: RowForm[]) {
    setRows(next);
    setPreset(CUSTOM);
  }

  async function toggleSubject(subject: SubjectByName, on: boolean) {
    if (!on) {
      setPicked(picked.filter((p) => p.name !== subject.name));
      return;
    }
    setPicked([
      ...picked,
      { name: subject.name, classChoice: "BOTH", full: true, chapterIds: [], counts: {} },
    ]);
    try {
      const found = await loadChapters(subject.classes.map((c) => c.subjectId));
      setChapters((old) => ({ ...old, [subject.name]: found }));
    } catch {
      setProblem(NETWORK);
    }
  }

  function updatePicked(name: string, change: Partial<Picked>) {
    setPicked(picked.map((p) => (p.name === name ? { ...p, ...change } : p)));
  }

  async function preview() {
    const body = patternBody(form);
    if (typeof body === "string") {
      setProblem(body);
      return;
    }
    setBusy(true);
    setProblem(null);
    setSavedId(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/quick-tests/pattern/draw", {
        body,
      });
      if (!data) {
        setProblem(paperProblem(error, response.status) ?? errorMessage(error, response.status));
        return;
      }
      setDraw(data);
      setPaper(data.picks);
      texts.reset();
      setAvoid([]);
      setSeed(String(data.seed));
      setPreviewKey(recipeKey({ ...form, seed: String(data.seed) }));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function swap(pick: PatternPick) {
    const body = patternBody(form);
    if (typeof body === "string") {
      setProblem(body);
      return;
    }
    setBusy(true);
    setProblem(null);
    try {
      const out = [...avoid, ...paper.map((p) => p.master_id)];
      const { data, error, response } = await api().POST("/api/v1/quick-tests/pattern/swap", {
        body: {
          ...body,
          group: pick.group,
          row: pick.row,
          chapter_id: pick.chapter_id,
          band: pick.band as "EASY" | "MIDDLE" | "HARD" | "ANY",
          avoid: [...new Set(out)],
        },
      });
      if (!data) {
        setProblem(paperProblem(error, response.status) ?? errorMessage(error, response.status));
        return;
      }
      setAvoid([...avoid, pick.master_id]);
      setSavedId(null); // the saved paper is not this one any more
      setPaper(
        paper.map((p) => (p.master_id === pick.master_id ? { ...data, position: p.position } : p)),
      );
      // An open question stays open when it is swapped, showing the new one.
      if (texts.shown.has(pick.master_id)) void texts.show([data.master_id]);
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    const body = patternBody(form);
    if (typeof body === "string") {
      setProblem(body);
      return;
    }
    if (!name.trim()) {
      setProblem("Give the paper a name.");
      return;
    }
    setBusy(true);
    setProblem(null);
    setSavedId(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/quick-tests/pattern", {
        body: {
          ...body,
          name: name.trim(),
          picks: paper.map((p) => ({ group: p.group, row: p.row, master_id: p.master_id })),
        },
      });
      if (!data) {
        setProblem(paperProblem(error, response.status) ?? errorMessage(error, response.status));
        return;
      }
      setSavedId(data.id);
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  const subjectName = (group: number) => picked[group]?.name ?? "Subject";

  return (
    <div className="mt-6 grid max-w-4xl gap-6">
      <section aria-label="Pattern" className="grid gap-2">
        <h2 className="text-lg font-medium">1. Pattern</h2>
        <label className="grid max-w-md gap-1 text-sm">
          Exam pattern
          <select
            className={FIELD}
            value={preset}
            onChange={(e) => {
              const chosen = PRESETS.find((p) => p.key === e.target.value);
              setPreset(e.target.value);
              if (chosen) setRows(chosen.rows);
            }}
          >
            {PRESETS.map((p) => (
              <option key={p.key} value={p.key}>
                {p.label}
              </option>
            ))}
            <option value={CUSTOM}>Custom</option>
          </select>
        </label>
        {current?.note && <p className={NOTE}>{current.note}</p>}
        <table className="text-sm">
          <caption className="sr-only">Question types for each subject</caption>
          <thead>
            <tr className="text-left">
              <th className="pr-2 font-normal">Section</th>
              <th className="pr-2 font-normal">Type</th>
              <th className="pr-2 font-normal">How many</th>
              <th className="pr-2 font-normal">Right</th>
              <th className="pr-2 font-normal">Wrong</th>
              <th className="pr-2 font-normal">Answer any</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={i}>
                <td className="pr-2">{i + 1}</td>
                <td className="pr-2">
                  <select
                    aria-label={`Section ${i + 1} type`}
                    className={FIELD}
                    value={r.type}
                    onChange={(e) =>
                      changeRows(rows.map((x, j) => (j === i ? { ...x, type: e.target.value } : x)))
                    }
                  >
                    {ROW_TYPES.map((t) => (
                      <option key={t.key} value={t.key}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </td>
                {(["count", "right", "wrong"] as const).map((field) => (
                  <td key={field} className="pr-2">
                    <input
                      aria-label={`Section ${i + 1} ${field === "count" ? "how many" : `marks ${field}`}`}
                      className={`${FIELD} w-16`}
                      inputMode="numeric"
                      value={r[field]}
                      onChange={(e) =>
                        changeRows(
                          rows.map((x, j) => (j === i ? { ...x, [field]: e.target.value } : x)),
                        )
                      }
                    />
                  </td>
                ))}
                <td className="pr-2">
                  <input
                    aria-label={`Section ${i + 1} answer any`}
                    className={`${FIELD} w-16`}
                    inputMode="numeric"
                    placeholder="all"
                    value={r.attempt}
                    onChange={(e) =>
                      changeRows(
                        rows.map((x, j) => (j === i ? { ...x, attempt: e.target.value } : x)),
                      )
                    }
                  />
                </td>
                <td>
                  <button
                    type="button"
                    className={BUTTON}
                    onClick={() => changeRows(rows.filter((_, j) => j !== i))}
                  >
                    Remove
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="flex items-center gap-3">
          <button
            type="button"
            className={BUTTON}
            disabled={rows.length >= 12}
            onClick={() =>
              changeRows([
                ...rows,
                { type: "SCQ", count: "5", right: "4", wrong: "-1", attempt: "" },
              ])
            }
          >
            Add a section
          </button>
          <span className={NOTE}>{perSubject(rows)} questions in each subject.</span>
        </div>
      </section>

      <section aria-label="Subjects and chapters" className="grid gap-3">
        <h2 className="text-lg font-medium">2. Subjects and chapters</h2>
        {all === null ? (
          <p className="text-sm">Loading the syllabus…</p>
        ) : all.length === 0 ? (
          <p className={NOTE}>The syllabus has no subjects yet.</p>
        ) : (
          <div className="flex flex-wrap gap-4">
            {all.map((s) => (
              <label key={s.name} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={picked.some((p) => p.name === s.name)}
                  disabled={!picked.some((p) => p.name === s.name) && picked.length >= 4}
                  onChange={(e) => void toggleSubject(s, e.target.checked)}
                />
                {s.name}
              </label>
            ))}
          </div>
        )}
        {picked.map((p) => {
          const subject = all?.find((s) => s.name === p.name);
          const list = (chapters[p.name] ?? []).filter((c) =>
            subjectIdsOf(p).includes(c.subjectId),
          );
          const left = stillToPlace(rows, {
            subjectIds: [],
            chapterIds: p.chapterIds,
            counts: p.counts,
          });
          return (
            <fieldset
              key={p.name}
              className="grid gap-2 rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
            >
              <legend className="px-1 text-sm font-medium">{p.name}</legend>
              <label className="grid max-w-xs gap-1 text-sm">
                Class
                <select
                  className={FIELD}
                  value={p.classChoice}
                  onChange={(e) =>
                    updatePicked(p.name, {
                      classChoice: e.target.value,
                      chapterIds: [],
                      counts: {},
                    })
                  }
                >
                  {(subject?.classes.length ?? 0) > 1 && <option value="BOTH">Both</option>}
                  {subject?.classes.map((c) => (
                    <option key={c.classId} value={c.classId}>
                      {c.className}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={p.full}
                  onChange={(e) => updatePicked(p.name, { full: e.target.checked })}
                />
                Full syllabus (questions shared equally over every chapter)
              </label>
              {!p.full && (
                <div className="grid gap-1">
                  {list.length === 0 && <p className={NOTE}>No chapters under this subject yet.</p>}
                  {list.map((c) => {
                    const on = p.chapterIds.includes(c.id);
                    return (
                      <div key={c.id} className="flex items-center gap-2 text-sm">
                        <label className="flex min-w-64 items-center gap-2">
                          <input
                            type="checkbox"
                            checked={on}
                            onChange={(e) =>
                              updatePicked(p.name, {
                                chapterIds: e.target.checked
                                  ? [...p.chapterIds, c.id]
                                  : p.chapterIds.filter((x) => x !== c.id),
                              })
                            }
                          />
                          {c.name}
                        </label>
                        {on && (
                          <input
                            aria-label={`Questions from ${c.name}`}
                            placeholder="Equal share"
                            className={`${FIELD} w-28`}
                            inputMode="numeric"
                            value={p.counts[c.id] ?? ""}
                            onChange={(e) =>
                              updatePicked(p.name, {
                                counts: { ...p.counts, [c.id]: e.target.value },
                              })
                            }
                          />
                        )}
                      </div>
                    );
                  })}
                  {p.chapterIds.length > 0 && (
                    <p className={left < 0 ? "text-sm text-red-700 dark:text-red-300" : NOTE}>
                      {left >= 0
                        ? `${left} questions still to be placed; the chapters with no number share them.`
                        : `The numbers are ${-left} more than the subject's ${perSubject(rows)}.`}
                    </p>
                  )}
                </div>
              )}
            </fieldset>
          );
        })}
      </section>

      <section aria-label="Difficulty and sources" className="grid gap-3">
        <h2 className="text-lg font-medium">3. Difficulty and sources</h2>
        <div className="flex flex-wrap items-end gap-3">
          <label className="grid gap-1 text-sm">
            Difficulty
            <select
              className={FIELD}
              value={level}
              onChange={(e) => {
                setLevel(e.target.value);
                const shares = LEVELS[e.target.value];
                if (shares) setMix(shares.map(String) as [string, string, string]);
              }}
            >
              <option value="EASY">Easy</option>
              <option value="MEDIUM">Medium</option>
              <option value="HARD">Hard</option>
              <option value="ANY">Any difficulty</option>
            </select>
          </label>
          {level !== "ANY" &&
            (["Easy (1-3) %", "Middle (4-6) %", "Hard (7-10) %"] as const).map((label, i) => (
              <label key={label} className="grid gap-1 text-sm">
                {label}
                <input
                  className={`${FIELD} w-20`}
                  inputMode="numeric"
                  value={mix[i]}
                  onChange={(e) =>
                    setMix(
                      mix.map((m, j) => (j === i ? e.target.value : m)) as [string, string, string],
                    )
                  }
                />
              </label>
            ))}
        </div>
        <p className={NOTE}>
          Difficulty and chapter tags were made by AI and are not reviewed yet: the preview shows
          each question&apos;s difficulty, so you can swap one that looks wrong.
        </p>
        <fieldset className="grid gap-1">
          <legend className="text-sm">Sources (none ticked: any source)</legend>
          {sources === null ? (
            <p className="text-sm">Loading…</p>
          ) : sources.length === 0 ? (
            <p className={NOTE}>No question has a source name yet.</p>
          ) : (
            <div className="flex max-h-48 flex-wrap gap-x-4 gap-y-1 overflow-y-auto">
              {sources.map((s) => (
                <label key={s.name} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    checked={chosenSources.includes(s.name)}
                    onChange={(e) =>
                      setChosenSources(
                        e.target.checked
                          ? [...chosenSources, s.name]
                          : chosenSources.filter((x) => x !== s.name),
                      )
                    }
                  />
                  {s.name} <span className="text-zinc-500">({s.questions})</span>
                </label>
              ))}
            </div>
          )}
        </fieldset>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={leaveOutUsed}
            onChange={(e) => setLeaveOutUsed(e.target.checked)}
          />
          Leave out questions already in saved papers
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={otherChapters}
            onChange={(e) => setOtherChapters(e.target.checked)}
          />
          If a chapter runs short, take from the other chosen chapters
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={nearDifficulty}
            onChange={(e) => setNearDifficulty(e.target.checked)}
          />
          If a difficulty runs short, take a nearby difficulty
        </label>
        <label className="grid max-w-xs gap-1 text-sm">
          Seed (empty for a new paper)
          <input
            className={FIELD}
            inputMode="numeric"
            value={seed}
            onChange={(e) => setSeed(e.target.value)}
          />
        </label>
        <div>
          <button type="button" className={PRIMARY} disabled={busy} onClick={() => void preview()}>
            Preview
          </button>
        </div>
      </section>

      {problem && (
        <p role="alert" className={ALERT}>
          {problem}
        </p>
      )}

      {draw && (
        <section aria-label="Preview" className="grid gap-3">
          <h2 className="text-lg font-medium">4. Preview (seed {draw.seed})</h2>
          {draw.shortages.length > 0 && (
            <div
              role="status"
              className="rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-200"
            >
              <p>The bank could not fill every place:</p>
              <ul className="list-disc pl-5">
                {draw.shortages.map((s, i) => (
                  <li key={i}>{shortageText(s, rows, subjectName, chapterName)}</li>
                ))}
              </ul>
              <p>
                Tick a way to borrow above and preview again, or save the paper with fewer
                questions.
              </p>
            </div>
          )}
          {stale && (
            <p role="status" className={NOTE}>
              You changed the choices after this preview. Press Preview again to swap or save.
            </p>
          )}
          {paper.length > 0 && (
            <button
              type="button"
              className={`${BUTTON} justify-self-start`}
              aria-expanded={allShown}
              onClick={() => {
                const ids = paper.map((p) => p.master_id);
                if (allShown) texts.hide(ids);
                else void texts.show(ids);
              }}
            >
              {allShown ? "Hide all questions" : "Show all questions"}
            </button>
          )}
          <ol className="grid gap-1 text-sm">
            {paper.map((p, i) => {
              const startsSection =
                i === 0 || paper[i - 1]!.group !== p.group || paper[i - 1]!.row !== p.row;
              const why = borrowedText(p, chapterName);
              return (
                <li key={p.master_id} className="grid gap-1">
                  {startsSection && (
                    <p className="mt-2 font-medium">
                      {subjectName(p.group)}, section {p.row + 1}: {typeLabel(p.question_type)} (+
                      {p.marks_correct}, {p.marks_wrong})
                    </p>
                  )}
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="w-8 text-right">{i + 1}.</span>
                    <Link
                      href={`/questions/${p.master_id}`}
                      className="font-mono underline"
                      target="_blank"
                    >
                      {p.code}
                    </Link>
                    <span className="text-zinc-600 dark:text-zinc-400">
                      {chapterName(p.chapter_id)} · difficulty {p.difficulty ?? "not set"}
                    </span>
                    {why && <span className="text-amber-800 dark:text-amber-300">{why}</span>}
                    <button
                      type="button"
                      className={BUTTON}
                      aria-expanded={texts.shown.has(p.master_id)}
                      aria-label={`${texts.shown.has(p.master_id) ? "Hide" : "Show"} question ${i + 1}`}
                      onClick={() => {
                        if (texts.shown.has(p.master_id)) texts.hide([p.master_id]);
                        else void texts.show([p.master_id]);
                      }}
                    >
                      {texts.shown.has(p.master_id) ? "Hide" : "Show"}
                    </button>
                    <button
                      type="button"
                      className={BUTTON}
                      disabled={busy || stale}
                      onClick={() => void swap(p)}
                    >
                      Swap
                    </button>
                    <button
                      type="button"
                      className={BUTTON}
                      disabled={busy}
                      onClick={() => {
                        setSavedId(null);
                        setPaper(paper.filter((x) => x.master_id !== p.master_id));
                      }}
                    >
                      Remove
                    </button>
                  </div>
                  {texts.shown.has(p.master_id) && (
                    <PaperQuestion text={texts.texts[p.master_id]} />
                  )}
                </li>
              );
            })}
          </ol>
          <div className="flex flex-wrap items-end gap-2">
            <label className="grid gap-1 text-sm">
              Paper name
              <input
                className={FIELD}
                value={name}
                maxLength={120}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <button
              type="button"
              className={PRIMARY}
              disabled={busy || stale || paper.length === 0}
              onClick={() => void save()}
            >
              Save paper ({paper.length} questions)
            </button>
          </div>
          {savedId && (
            <div role="status" className="grid gap-1 text-sm">
              <p>
                Saved. Print opens the page to print or save as PDF; Word downloads a file you can
                edit.
              </p>
              <ul className="grid gap-1">
                {(
                  [
                    ["paper", "Paper and answer key"],
                    ["booklet", "Solutions booklet"],
                    ["solutions", "Paper, key and solutions"],
                  ] as const
                ).map(([kind, label]) => (
                  <li key={kind} className="flex flex-wrap gap-3">
                    <span>{label}:</span>
                    <a
                      className="underline"
                      href={printLink(savedId, kind)}
                      target="_blank"
                      rel="noreferrer"
                    >
                      Print or PDF
                    </a>
                    <a className="underline" href={printLink(savedId, kind, "word")} download>
                      Word
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
