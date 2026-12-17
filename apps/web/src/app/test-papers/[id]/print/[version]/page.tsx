"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import type { components } from "@qbank/api-client";
import { QuestionPreview } from "@qbank/content-renderer";
import { api, errorMessage } from "@/lib/api";

type Paper = components["schemas"]["PaperVersionOut"];
type Layout = "student" | "key" | "worked";

export default function PrintPaper() {
  return (
    <Suspense fallback={<main className="p-8">Loading…</main>}>
      <PaperPreview />
    </Suspense>
  );
}

function PaperPreview() {
  const params = useParams<{ id: string; version: string }>();
  const [paper, setPaper] = useState<Paper | null>(null);
  const [layout, setLayout] = useState<Layout>("student");
  const [error, setError] = useState("");
  const [isExporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");
  useEffect(() => {
    let live = true;
    async function load() {
      try {
        const r = await api().GET("/api/v1/test-papers/{paper_id}/versions/{number}", {
          params: { path: { paper_id: params.id, number: Number(params.version) } },
        });
        if (!live) return;
        setPaper(r.data ?? null);
        setError(r.data ? "" : errorMessage(r.error as never, r.response.status));
      } catch {
        if (live) setError("Could not load the published paper.");
      }
    }
    void load();
    return () => {
      live = false;
    };
  }, [params.id, params.version]);

  async function downloadWord() {
    setExporting(true);
    setExportError("");
    try {
      const { data, error, response } = await api().GET(
        "/api/v1/test-papers/{paper_id}/versions/{number}/word",
        {
          params: {
            path: { paper_id: params.id, number: Number(params.version) },
            query: { layout },
          },
          parseAs: "blob",
        },
      );
      if (!data) throw new Error(errorMessage(error as never, response.status));
      const url = URL.createObjectURL(data as unknown as Blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `paper-v${params.version}-${layout}.docx`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Could not export the Word document.");
    } finally {
      setExporting(false);
    }
  }

  if (!paper)
    return <main className="p-8">{error ? <p role="alert">{error}</p> : "Loading…"}</main>;
  return (
    <main className="mx-auto max-w-4xl space-y-5 p-6 print:max-w-none print:p-0 print:text-black">
      <div className="flex flex-wrap items-center gap-3 print:hidden">
        <Link href="/test-papers" className="underline">
          Back to Test Builder
        </Link>
        <label>
          Print layout{" "}
          <select
            value={layout}
            onChange={(e) => setLayout(e.target.value as Layout)}
            className="rounded border px-2 py-1"
          >
            <option value="student">Student paper</option>
            <option value="key">Answer key with question context</option>
            <option value="worked">Paper with worked solutions</option>
          </select>
        </label>
        <button className="rounded border px-3 py-1" onClick={() => window.print()}>
          Print / Save as PDF
        </button>
        <button
          className="rounded border px-3 py-1 disabled:opacity-50"
          disabled={isExporting}
          onClick={() => void downloadWord()}
        >
          {isExporting ? "Preparing Word…" : "Download Word (.docx)"}
        </button>
        {exportError && <p role="alert">{exportError}</p>}
      </div>
      <header>
        <h1 className="text-2xl font-bold">{paper.snapshot.title}</h1>
        <p>
          Version {paper.number} · Maximum marks: {paper.snapshot.max_marks}
        </p>
        {layout !== "student" && <p>{layout === "key" ? "Answer key" : "Worked solutions"}</p>}
      </header>
      {paper.snapshot.sections.map((section, i) => {
        const start = paper.snapshot.sections
          .slice(0, i)
          .reduce((sum, s) => sum + s.questions.length, 0);
        return (
          <section key={i} className="space-y-4">
            <h2 className="text-lg font-semibold">{section.title}</h2>
            <p>
              Correct: +{section.correct_marks} · Incorrect: {section.incorrect_marks} · Unanswered:
              0
            </p>
            {section.instructions && <p className="whitespace-pre-wrap">{section.instructions}</p>}
            {section.questions.map((q, j) => {
              const previous = section.questions[j - 1];
              const passage =
                q.passage_revision_id && previous?.passage_revision_id === q.passage_revision_id
                  ? null
                  : q.passage;
              return (
                <article key={q.master_id} className="break-inside-avoid">
                  <h3 className="font-semibold">Question {start + j + 1}</h3>
                  <QuestionPreview
                    content={
                      layout === "key"
                        ? { ...q.content, solution: [], video_solution_url: null }
                        : q.content
                    }
                    passage={passage}
                    reveal={layout !== "student"}
                  />
                </article>
              );
            })}
          </section>
        );
      })}
    </main>
  );
}
