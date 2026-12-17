"use client";

import type { ErrorResponse } from "@qbank/api-client";
import { useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { refusalText } from "@/lib/export";
import { canManageCatalogues } from "@/lib/syllabus";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

/** Download one published question as HTML with MathML (Q-06). Shown to admins; the API decides. */
export function ExportButton({ questionId }: { questionId: string }) {
  const { me } = useMe();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);

  async function download() {
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/questions/export/qbg", {
        body: { question_ids: [questionId] },
        parseAs: "blob",
      });
      if (!data) {
        const found = error as ErrorResponse | undefined;
        setProblem(refusalText(found) ?? errorMessage(found, response.status));
        return;
      }
      const url = URL.createObjectURL(data as unknown as Blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "questions.html";
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  if (!me || !canManageCatalogues(me)) return null;
  return (
    <>
      <button type="button" className={BUTTON} disabled={busy} onClick={() => void download()}>
        Export HTML
      </button>
      {problem && (
        <p role="alert" className="w-full text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
    </>
  );
}
