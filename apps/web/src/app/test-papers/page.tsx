"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import type { components } from "@qbank/api-client";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage, ifMatch } from "@/lib/api";
import { useMe } from "@/lib/use-me";
import { pickForPaper } from "@/lib/test-paper-pick";
import { FORMATS } from "@/lib/question-content";
import { useAll } from "@/lib/use-all";

type Draft = components["schemas"]["DraftOut"];
type FillFilters = components["schemas"]["FillFilters"];
type Section = components["schemas"]["SectionInput"];
type BankItem = components["schemas"]["BankItem"];
type Versions = components["schemas"]["PaperVersionSummary"][];

const FIELD = "rounded border px-2 py-1 dark:bg-zinc-900";
const BUTTON = "rounded border px-3 py-1.5 text-sm disabled:opacity-45";
const PANEL = "rounded-lg border p-4 dark:border-zinc-700";
const emptySection = (title: string): Section => ({
  format_policy: "ANY",
  selection_seed: "",
  title,
  instructions: "",
  target_count: null,
  correct_marks: 4,
  incorrect_marks: -1,
  question_ids: [],
});

export default function TestPapersPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();
  if (loadError)
    return (
      <main className="p-8">
        <p role="alert">{loadError}</p>
        <button onClick={retry}>Try again</button>
      </main>
    );
  if (!me) return <main className="p-8">Loading…</main>;
  const role = me.organization?.role;
  const canPublish =
    role === "OWNER" ||
    role === "ADMIN" ||
    !!me.acting_organization_id ||
    !!me.organization?.grants?.includes("PUBLISH");
  return (
    <AppShell me={me} current="test-papers" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Test Builder</h1>
      <p className="mb-4 text-sm">
        Build from published bank questions. Publishing freezes a copy for printing.
      </p>
      {shellError && <p role="alert">{shellError}</p>}
      {me.organization || me.acting_organization_id ? (
        <Builder canPublish={canPublish} />
      ) : (
        <p>Select a coaching to build a test.</p>
      )}
    </AppShell>
  );
}

function Builder({ canPublish }: { canPublish: boolean }) {
  const [papers, setPapers] = useState<Draft[]>([]);
  const [cursor, setCursor] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [versions, setVersions] = useState<Versions>([]);
  const [active, setActive] = useState(0);
  const [title, setTitle] = useState("");
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [labels, setLabels] = useState<Record<string, string>>({});

  useEffect(() => {
    let live = true;
    async function load() {
      try {
        const r = await api().GET("/api/v1/test-papers");
        if (!live) return;
        if (!r.data) setError(errorMessage(r.error as never, r.response.status));
        else {
          setPapers(r.data.data);
          setCursor(r.data.page.next_cursor ?? null);
        }
      } catch {
        if (live) setError("Could not load your test papers.");
      }
    }
    void load();
    return () => {
      live = false;
    };
  }, []);

  async function action(fn: () => Promise<void>) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await fn();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach the server.");
    } finally {
      setBusy(false);
    }
  }
  function selectDraft(value: Draft) {
    setDraft(value);
    setPapers((all) => [value, ...all.filter((item) => item.id !== value.id)]);
    setDirty(false);
  }
  async function history(id: string) {
    const r = await api().GET("/api/v1/test-papers/{paper_id}/versions", {
      params: { path: { paper_id: id } },
    });
    if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
    setVersions(r.data);
  }
  function discardOkay() {
    return !dirty || window.confirm("Discard unsaved changes to this test?");
  }
  function change(section: Section) {
    if (!draft) return;
    setDraft({
      ...draft,
      sections: draft.sections.map((value, i) => (i === active ? section : value)),
    });
    setDirty(true);
    setMessage("");
  }
  const chosen = new Set(draft?.sections.flatMap((s) => s.question_ids ?? []) ?? []);
  const section = draft?.sections[active];
  return (
    <div className="space-y-4">
      <div className={PANEL}>
        <form
          className="flex flex-wrap items-end gap-2"
          onSubmit={(e) => {
            e.preventDefault();
            if (!discardOkay()) return;
            void action(async () => {
              const r = await api().POST("/api/v1/test-papers", { body: { title } });
              if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
              selectDraft(r.data);
              setTitle("");
              setActive(0);
              setVersions([]);
            });
          }}
        >
          <label className="grid">
            New paper title
            <input
              required
              maxLength={150}
              className={FIELD}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </label>
          <button className={BUTTON} disabled={busy}>
            Create paper
          </button>
        </form>
        {papers.length > 0 && (
          <label className="mt-3 grid max-w-md">
            Open saved paper
            <select
              className={FIELD}
              disabled={busy}
              value={draft?.id ?? ""}
              onChange={(e) => {
                const id = e.target.value;
                if (!id || !discardOkay()) return;
                void action(async () => {
                  const r = await api().GET("/api/v1/test-papers/{paper_id}", {
                    params: { path: { paper_id: id } },
                  });
                  if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
                  setVersions([]);
                  selectDraft(r.data);
                  setActive(0);
                  await history(id);
                });
              }}
            >
              <option value="">Choose…</option>
              {papers.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.title}
                </option>
              ))}
            </select>
          </label>
        )}
        {cursor && (
          <button
            type="button"
            className={BUTTON}
            disabled={busy}
            onClick={() =>
              void action(async () => {
                const r = await api().GET("/api/v1/test-papers", { params: { query: { cursor } } });
                if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
                const data = r.data.data;
                setPapers((all) => [
                  ...all,
                  ...data.filter((item) => !all.some((p) => p.id === item.id)),
                ]);
                setCursor(r.data.page.next_cursor ?? null);
              })
            }
          >
            Load older papers
          </button>
        )}
      </div>
      {error && (
        <p role="alert" className="text-red-700 dark:text-red-300">
          {error}
        </p>
      )}
      {message && <p role="status">{message}</p>}
      {draft && section && (
        <>
          <fieldset disabled={busy} className={PANEL}>
            <label className="grid max-w-md">
              Paper title
              <input
                className={FIELD}
                maxLength={150}
                value={draft.title}
                onChange={(e) => {
                  setDraft({ ...draft, title: e.target.value });
                  setDirty(true);
                }}
              />
            </label>
            <label className="mt-3 grid max-w-md">
              Question families
              <select
                className={FIELD}
                value={draft.variant_policy ?? "ONE_PER_MASTER"}
                onChange={(e) => {
                  setDraft({ ...draft, variant_policy: e.target.value as Draft["variant_policy"] });
                  setDirty(true);
                }}
              >
                <option value="ONE_PER_MASTER">One per question family</option>
                <option value="ALLOW_ALL">Allow related questions</option>
                <option value="ORIGINAL_ONLY">Originals only</option>
                <option value="VARIANTS_ONLY">Derived questions only</option>
              </select>
            </label>
            <button
              type="button"
              className={`${BUTTON} mt-2`}
              onClick={() => {
                if (
                  chosen.size &&
                  !window.confirm(
                    "Replace the current sections with the JEE Main Physics template?",
                  )
                )
                  return;
                setDraft({
                  ...draft,
                  sections: [
                    {
                      ...emptySection("Section A"),
                      target_count: 20,
                      format_policy: "SINGLE_CORRECT",
                      instructions: "Choose one correct option per question.",
                    },
                    {
                      ...emptySection("Section B"),
                      target_count: 5,
                      format_policy: "NUMERICAL",
                      instructions: "Enter the nearest integer.",
                    },
                  ],
                });
                setActive(0);
                setDirty(true);
              }}
            >
              Use JEE Main Physics template
            </button>
            <div className="my-3 flex flex-wrap gap-2">
              {draft.sections.map((s, i) => (
                <button
                  key={i}
                  className={BUTTON}
                  type="button"
                  aria-pressed={active === i}
                  onClick={() => setActive(i)}
                >
                  {s.title || `Section ${i + 1}`} ({s.question_ids?.length ?? 0})
                </button>
              ))}
              <button
                type="button"
                className={BUTTON}
                disabled={draft.sections.length >= 12}
                onClick={() => {
                  setActive(draft.sections.length);
                  setDraft({
                    ...draft,
                    sections: [
                      ...draft.sections,
                      emptySection(`Section ${draft.sections.length + 1}`),
                    ],
                  });
                  setDirty(true);
                }}
              >
                Add section
              </button>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              <label className="grid">
                Section name
                <input
                  className={FIELD}
                  maxLength={150}
                  value={section.title}
                  onChange={(e) => change({ ...section, title: e.target.value })}
                />
              </label>
              <label className="grid">
                Expected question count
                <input
                  type="number"
                  min={1}
                  max={100}
                  className={FIELD}
                  value={section.target_count ?? ""}
                  onChange={(e) =>
                    change({
                      ...section,
                      target_count: e.target.value ? e.target.valueAsNumber : null,
                    })
                  }
                />
              </label>
              <label className="grid">
                Marks for correct
                <input
                  type="number"
                  min={1}
                  max={100}
                  className={FIELD}
                  value={section.correct_marks ?? 4}
                  onChange={(e) => change({ ...section, correct_marks: e.target.valueAsNumber })}
                />
              </label>
              <label className="grid">
                Marks for incorrect
                <input
                  type="number"
                  min={-100}
                  max={0}
                  className={FIELD}
                  value={section.incorrect_marks ?? -1}
                  onChange={(e) => change({ ...section, incorrect_marks: e.target.valueAsNumber })}
                />
              </label>
            </div>
            <label className="mt-3 grid max-w-md">
              Required question format
              <select
                className={FIELD}
                value={section.format_policy ?? "ANY"}
                onChange={(e) =>
                  change({
                    ...section,
                    format_policy: e.target.value as Section["format_policy"],
                  })
                }
              >
                <option value="ANY">Any format</option>
                <option value="SINGLE_CORRECT">Single correct</option>
                <option value="NUMERICAL">Numerical</option>
              </select>
            </label>{" "}
            <details className="mt-3 rounded border p-3">
              <summary className="cursor-pointer">
                Difficulty quotas
                {section.difficulty_quotas?.length
                  ? ` (${section.difficulty_quotas.reduce((total, quota) => total + quota.count, 0)} planned)`
                  : " (optional)"}
              </summary>
              <p className="my-2 text-sm">
                Set exact counts for levels 1–10. Blank levels are excluded when quotas are used.
                The total must match the expected question count if one is set.
              </p>
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                {Array.from({ length: 10 }, (_, i) => {
                  const level = i + 1;
                  const quotas = section.difficulty_quotas ?? [];
                  return (
                    <label key={level} className="grid">
                      Level {level} count
                      <input
                        type="number"
                        min={0}
                        max={100}
                        className={FIELD}
                        value={quotas.find((quota) => quota.level === level)?.count ?? ""}
                        onChange={(event) => {
                          const count = event.target.valueAsNumber;
                          const remaining = quotas.filter((quota) => quota.level !== level);
                          const next = count > 0 ? [...remaining, { level, count }] : remaining;
                          change({
                            ...section,
                            difficulty_quotas: next.sort((a, b) => a.level - b.level),
                          });
                        }}
                      />
                    </label>
                  );
                })}
              </div>
            </details>
            <label className="mt-3 grid">
              Section instructions
              <textarea
                className={FIELD}
                maxLength={2000}
                value={section.instructions ?? ""}
                onChange={(e) => change({ ...section, instructions: e.target.value })}
              />
            </label>
            <ol className="my-3 list-decimal space-y-2 pl-6">
              {(section.question_ids ?? []).map((id, i, ids) => (
                <li key={id}>
                  <Link
                    href={`/questions/${id}`}
                    className="underline"
                    target="_blank"
                    rel="noreferrer"
                  >
                    {labels[id] ?? `Question ${i + 1} (open in bank)`}
                  </Link>{" "}
                  <button
                    type="button"
                    className={BUTTON}
                    disabled={!i}
                    aria-label={`Move question ${i + 1} up`}
                    onClick={() => {
                      const next = [...ids];
                      [next[i - 1], next[i]] = [id, next[i - 1]!];
                      change({ ...section, question_ids: next });
                    }}
                  >
                    ↑
                  </button>{" "}
                  <button
                    type="button"
                    className={BUTTON}
                    onClick={() =>
                      change({ ...section, question_ids: ids.filter((x) => x !== id) })
                    }
                  >
                    Remove
                  </button>
                </li>
              ))}
            </ol>
            <button
              type="button"
              className={BUTTON}
              disabled={draft.sections.length === 1}
              onClick={() => {
                if (
                  (section.question_ids?.length ?? 0) &&
                  !window.confirm("Remove this section and its selected questions?")
                )
                  return;
                setDraft({ ...draft, sections: draft.sections.filter((_, i) => active !== i) });
                setActive(0);
                setDirty(true);
              }}
            >
              Remove section
            </button>
          </fieldset>
          <BankPicker
            disabled={busy}
            chosen={chosen}
            key={`${draft.id}-${active}`}
            formatPolicy={section.format_policy}
            seed={section.selection_seed ?? ""}
            canFill={!!(section.target_count || section.difficulty_quotas?.length)}
            onFill={(filters, seed) => {
              void action(async () => {
                const updated = { ...section, selection_seed: seed };
                const r = await api().POST("/api/v1/test-papers/{paper_id}/auto-fill", {
                  params: { path: { paper_id: draft.id } },
                  body: {
                    draft: {
                      title: draft.title,
                      variant_policy: draft.variant_policy,
                      sections: draft.sections.map((s, i) => (i === active ? updated : s)),
                    },
                    section_index: active,
                    filters,
                  },
                });
                if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
                const result = r.data;
                if (result.missing) {
                  const deficits = result.deficits
                    .filter((d) => d.level !== null)
                    .map((d) => `level ${d.level}: ${d.missing}`)
                    .join(", ");
                  throw new Error(
                    `Auto-fill is short by ${result.missing} question(s)${deficits ? ` (${deficits})` : ""}. Checked ${result.considered} bank match(es). No picks changed.`,
                  );
                }
                if (!result.questions.length) {
                  setMessage("This section already meets its target.");
                  return;
                }
                setDraft((latest) =>
                  latest === draft
                    ? {
                        ...draft,
                        sections: draft.sections.map((s, i) =>
                          i === active
                            ? {
                                ...updated,
                                question_ids: [
                                  ...(s.question_ids ?? []),
                                  ...result.questions.map((q) => q.id),
                                ],
                              }
                            : s,
                        ),
                      }
                    : latest,
                );
                setLabels((all) => ({
                  ...all,
                  ...Object.fromEntries(result.questions.map((q) => [q.id, q.code])),
                }));
                setDirty(true);
                setMessage(
                  `Auto-fill found ${result.questions.length} question(s). Review and save the draft.`,
                );
              });
            }}
            onAdd={(items, seed) => {
              const ids = items.map((item) => item.question_id);
              setLabels((all) => ({
                ...all,
                ...Object.fromEntries(items.map((item) => [item.question_id, item.code])),
              }));
              change({
                ...section,
                selection_seed: seed ?? section.selection_seed,
                question_ids: [...(section.question_ids ?? []), ...ids],
              });
            }}
          />
          <div className="flex flex-wrap gap-2">
            <button
              className={BUTTON}
              disabled={busy}
              onClick={() =>
                void action(async () => {
                  for (const item of draft.sections) {
                    const quotas = item.difficulty_quotas ?? [];
                    if (!quotas.length) continue;
                    const total = quotas.reduce((sum, quota) => sum + quota.count, 0);
                    if (
                      quotas.some((quota) => !Number.isInteger(quota.count) || quota.count > 100)
                    ) {
                      throw new Error(
                        `Section "${item.title}": difficulty counts must be whole numbers from 0 to 100.`,
                      );
                    }
                    if (total > 100 || (item.target_count && total !== item.target_count)) {
                      throw new Error(
                        `Section "${item.title}": difficulty quotas must match the question target and total at most 100.`,
                      );
                    }
                  }
                  const r = await api().PUT("/api/v1/test-papers/{paper_id}", {
                    params: {
                      path: { paper_id: draft.id },
                      header: { "If-Match": ifMatch(draft.revision) },
                    },
                    body: {
                      title: draft.title,
                      sections: draft.sections,
                      variant_policy: draft.variant_policy,
                    },
                  });
                  if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
                  selectDraft(r.data);
                  setMessage("Draft saved.");
                })
              }
            >
              Save draft
            </button>
            {canPublish && (
              <button
                className={BUTTON}
                disabled={busy || dirty || draft.revision === draft.last_published_revision}
                onClick={() =>
                  void action(async () => {
                    const r = await api().POST("/api/v1/test-papers/{paper_id}/publish", {
                      params: {
                        path: { paper_id: draft.id },
                        header: { "If-Match": ifMatch(draft.revision) },
                      },
                    });
                    if (!r.data) throw new Error(errorMessage(r.error as never, r.response.status));
                    selectDraft({
                      ...draft,
                      last_published_revision: draft.revision,
                      latest_version: r.data.number,
                    });
                    setMessage(`Published version ${r.data.number}.`);
                    await history(draft.id);
                  })
                }
              >
                Publish saved draft
              </button>
            )}
            {dirty && <span className="self-center text-sm">Unsaved changes</span>}
          </div>
          {versions.length > 0 && (
            <div className={PANEL}>
              <h2 className="font-semibold">Published versions</h2>
              <ul>
                {versions.map((v) => (
                  <li key={v.number}>
                    <Link className="underline" href={`/test-papers/${draft.id}/print/${v.number}`}>
                      Open version {v.number} for printing
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function BankPicker({
  disabled,
  chosen,
  formatPolicy,
  seed,
  canFill,
  onFill,
  onAdd,
}: {
  disabled: boolean;
  chosen: Set<string>;
  formatPolicy: Section["format_policy"];
  seed: string;
  canFill: boolean;
  onFill: (filters: FillFilters, seed: string) => void;
  onAdd: (items: BankItem[], seed?: string) => void;
}) {
  const [seedInput, setSeedInput] = useState<string | null>(null);
  const [pickCount, setPickCount] = useState(5);
  const activeSeed = seedInput ?? seed;
  const [rows, setRows] = useState<BankItem[]>([]);
  const [count, setCount] = useState<number | null>(null);
  const [cursor, setCursor] = useState<string | null>(null);
  const [more, setMore] = useState(false);
  const nextPage = useRef<string | null>(null);
  const [error, setError] = useState("");
  const [words, setWords] = useState("");
  const [subject, setSubject] = useState("");
  const [chapter, setChapter] = useState("");
  const [topic, setTopic] = useState("");
  const [concept, setConcept] = useState("");
  const [exam, setExam] = useState("");
  const [year, setYear] = useState("");
  const [pyq, setPyq] = useState(false);
  const [difficulty, setDifficulty] = useState("");
  const [type, setType] = useState("");
  const [language, setLanguage] = useState("");
  const [solution, setSolution] = useState(false);
  const [video, setVideo] = useState(false);
  const [loading, setLoading] = useState(false);
  const subjects = useAll(
    "subjects",
    useMemo(
      () => (next: string | null) =>
        api().GET("/api/v1/taxonomy/nodes", {
          params: { query: { kind: "SUBJECT", limit: 100, ...(next ? { cursor: next } : {}) } },
        }),
      [],
    ),
  );
  const chapters = useAll(
    subject,
    useMemo(
      () => (next: string | null) =>
        api().GET("/api/v1/taxonomy/nodes", {
          params: {
            query: {
              kind: "CHAPTER",
              parent_id: subject || undefined,
              limit: 100,
              ...(next ? { cursor: next } : {}),
            },
          },
        }),
      [subject],
    ),
  );
  const topics = useAll(chapter || null, (next) =>
    api().GET("/api/v1/taxonomy/nodes", {
      params: {
        query: { kind: "TOPIC", parent_id: chapter, limit: 100, ...(next ? { cursor: next } : {}) },
      },
    }),
  );
  const concepts = useAll(subject || null, (next) =>
    api().GET("/api/v1/taxonomy/concepts", {
      params: {
        query: {
          subject_id: subject,
          state: "ACTIVE",
          limit: 100,
          ...(next ? { cursor: next } : {}),
        },
      },
    }),
  );
  const exams = useAll("exams", (next) =>
    api().GET("/api/v1/exams", {
      params: { query: { limit: 100, ...(next ? { cursor: next } : {}) } },
    }),
  );
  const validYear =
    year === "" || (/^\d{4}$/.test(year) && Number(year) >= 1950 && Number(year) <= 2100);
  useEffect(() => {
    let live = true;
    const timer = window.setTimeout(async () => {
      if (!validYear) {
        setLoading(false);
        setError("Enter an exam year from 1950 to 2100.");
        return;
      }
      setLoading(true);
      setError("");
      try {
        const r = await api().GET("/api/v1/bank/questions", {
          params: {
            query: {
              state: ["PUBLISHED"],
              limit: 50,
              ...(words.trim() ? { q: words.trim() } : cursor ? { cursor } : {}),
              ...(subject ? { subject_id: [subject] } : {}),
              ...(chapter ? { chapter_id: [chapter] } : {}),
              ...(topic ? { topic_id: [topic] } : {}),
              ...(concept ? { concept_id: [concept] } : {}),
              ...(exam ? { exam_id: [exam] } : {}),
              ...(year ? { exam_year: [Number(year)] } : {}),
              ...(pyq ? { is_pyq: true } : {}),
              ...(difficulty ? { difficulty: [Number(difficulty)] } : {}),
              ...(formatPolicy === "SINGLE_CORRECT"
                ? { question_type: ["SCQ"] }
                : formatPolicy === "NUMERICAL"
                  ? { question_type: ["NUMERICAL", "INTEGER"] }
                  : type
                    ? { question_type: [type] }
                    : {}),
              ...(language.trim() ? { language: [language.trim()] } : {}),
              ...(solution ? { has_solution: true } : {}),
              ...(video ? { has_video: true } : {}),
            },
          },
        });
        if (!live) return;
        if (!r.data) {
          setError(errorMessage(r.error as never, r.response.status));
          return;
        }
        setRows(r.data.data);
        setCount(r.data.total);
        setMore(!!r.data.truncated || r.data.page.has_more);
        nextPage.current = r.data.page.next_cursor ?? null;
      } catch {
        if (live) setError("Could not search the question bank.");
      } finally {
        if (live) setLoading(false);
      }
    }, 250);
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, [
    words,
    subject,
    chapter,
    topic,
    concept,
    exam,
    year,
    validYear,
    pyq,
    difficulty,
    type,
    language,
    solution,
    video,
    cursor,
    formatPolicy,
  ]);
  function filter(next: () => void) {
    setRows([]);
    setCount(null);
    setCursor(null);
    setMore(false);
    next();
  }
  const remaining = rows.filter((item) => !chosen.has(item.question_id));
  return (
    <div className={PANEL}>
      <h2 className="font-semibold">Find published questions</h2>
      <div className="my-2 grid gap-2 md:grid-cols-3">
        <label className="grid">
          Search
          <input
            maxLength={200}
            className={FIELD}
            value={words}
            onChange={(e) => filter(() => setWords(e.target.value))}
          />
        </label>
        <label className="grid">
          Subject
          <select
            value={subject}
            className={FIELD}
            onChange={(e) =>
              filter(() => {
                setSubject(e.target.value);
                setChapter("");
                setTopic("");
                setConcept("");
              })
            }
          >
            <option value="">All subjects</option>
            {subjects.items.map((n) => (
              <option key={n.id} value={n.id}>
                {n.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Chapter
          <select
            value={chapter}
            disabled={!subject}
            className={FIELD}
            onChange={(e) =>
              filter(() => {
                setChapter(e.target.value);
                setTopic("");
              })
            }
          >
            <option value="">All chapters</option>
            {chapters.items.map((n) => (
              <option key={n.id} value={n.id}>
                {n.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Topic
          <select
            value={topic}
            disabled={!chapter || topics.loading || topics.failed}
            className={FIELD}
            onChange={(e) => filter(() => setTopic(e.target.value))}
          >
            <option value="">All topics</option>
            {topics.items.map((n) => (
              <option key={n.id} value={n.id}>
                {n.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Concept
          <select
            value={concept}
            disabled={!subject || concepts.loading || concepts.failed}
            className={FIELD}
            onChange={(e) => filter(() => setConcept(e.target.value))}
          >
            <option value="">All concepts</option>
            {concepts.items.map((n) => (
              <option key={n.id} value={n.id}>
                {n.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Exam
          <select
            value={exam}
            disabled={exams.loading || exams.failed}
            className={FIELD}
            onChange={(e) => filter(() => setExam(e.target.value))}
          >
            <option value="">All exams</option>
            {exams.items.map((n) => (
              <option key={n.id} value={n.id}>
                {n.name}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Exam year
          <input
            inputMode="numeric"
            placeholder="e.g. 2024"
            maxLength={4}
            className={FIELD}
            value={year}
            onChange={(e) => filter(() => setYear(e.target.value))}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={pyq}
            onChange={(e) => filter(() => setPyq(e.target.checked))}
          />{" "}
          Previous-year questions only
        </label>
        <label className="grid">
          Difficulty
          <select
            value={difficulty}
            className={FIELD}
            onChange={(e) => filter(() => setDifficulty(e.target.value))}
          >
            <option value="">All levels</option>
            {Array.from({ length: 10 }, (_, i) => (
              <option key={i + 1}>{i + 1}</option>
            ))}
          </select>
        </label>
        <label className="grid">
          Format
          <select
            value={formatPolicy === "ANY" ? type : ""}
            disabled={formatPolicy !== "ANY"}
            className={FIELD}
            onChange={(e) => filter(() => setType(e.target.value))}
          >
            <option value="">{formatPolicy === "ANY" ? "All formats" : "Set by section"}</option>
            <option value="PASSAGE_CHILD">Passage-based</option>
            {FORMATS.map((t) => (
              <option key={t.value} value={t.value}>
                {t.label}
              </option>
            ))}
          </select>
        </label>
        <label className="grid">
          Language code
          <input
            maxLength={20}
            placeholder="e.g. en"
            className={FIELD}
            value={language}
            onChange={(e) => filter(() => setLanguage(e.target.value))}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={solution}
            onChange={(e) => filter(() => setSolution(e.target.checked))}
          />{" "}
          Text solution
        </label>
        <label>
          <input
            type="checkbox"
            checked={video}
            onChange={(e) => filter(() => setVideo(e.target.checked))}
          />{" "}
          Video solution
        </label>
      </div>
      {(topics.failed || concepts.failed || exams.failed) && (
        <p role="status">Some filter lists could not load. Other filters still work.</p>
      )}
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p>Searching…</p>
      ) : (
        count !== null && (
          <p role="status">
            {count}
            {words && more ? "+" : ""} matching questions
          </p>
        )
      )}
      <div className="mt-3 flex flex-wrap items-end gap-2">
        <label className="grid">
          Selection seed
          <input
            className={FIELD}
            value={activeSeed}
            maxLength={64}
            onChange={(e) => setSeedInput(e.target.value)}
          />
        </label>
        <label className="grid">
          Number to pick
          <input
            className={FIELD}
            type="number"
            min={1}
            max={100}
            value={Number.isFinite(pickCount) ? pickCount : ""}
            onChange={(e) => setPickCount(e.target.valueAsNumber)}
          />
        </label>
        <button
          type="button"
          className={BUTTON}
          disabled={
            disabled ||
            loading ||
            !activeSeed.trim() ||
            !Number.isInteger(pickCount) ||
            pickCount < 1 ||
            pickCount > Math.min(remaining.length, 100 - chosen.size)
          }
          onClick={() => onAdd(pickForPaper(remaining, activeSeed, pickCount), activeSeed)}
        >
          Pick from this page
        </button>
        <button
          type="button"
          className={BUTTON}
          disabled={disabled || loading || !canFill || !activeSeed.trim() || !validYear}
          onClick={() =>
            onFill(
              {
                words: words.trim(),
                subject_id: subject || null,
                chapter_id: chapter || null,
                topic_id: topic || null,
                concept_id: concept || null,
                exam_id: exam || null,
                exam_year: year ? Number(year) : null,
                is_pyq: pyq || null,
                difficulty: difficulty ? Number(difficulty) : null,
                question_type: type || null,
                language: language.trim() || null,
                has_solution: solution || null,
                has_video: video || null,
              },
              activeSeed.trim(),
            )
          }
        >
          Auto-fill from the bank
        </button>
        <p className="w-full text-sm">
          Set a section target (or difficulty quotas) and a seed. Auto-fill uses exact text search
          and keeps current picks.
        </p>
      </div>{" "}
      <ul className="my-3 divide-y">
        {rows.map((item) => (
          <li key={item.question_id} className="flex items-center gap-3 py-2 text-sm">
            <Link
              className="min-w-16 underline"
              href={`/questions/${item.question_id}`}
              target="_blank"
              rel="noreferrer"
            >
              {item.code}
            </Link>
            <span className="grow">{item.preview}</span>
            <button
              className={BUTTON}
              type="button"
              disabled={disabled || !remaining.includes(item) || chosen.size >= 100}
              onClick={() => onAdd([item])}
            >
              {chosen.has(item.question_id) ? "Added" : "Add to section"}
            </button>
          </li>
        ))}
      </ul>
      {more && !words && rows.length > 0 && (
        <button
          className={BUTTON}
          onClick={() => {
            const last = rows[rows.length - 1];
            // The API issues opaque cursors. This is set below from its response.
            if (last && nextPage.current) setCursor(nextPage.current);
          }}
        >
          Next page
        </button>
      )}
      {cursor && (
        <button className={BUTTON} onClick={() => setCursor(null)}>
          First page
        </button>
      )}
    </div>
  );
}
