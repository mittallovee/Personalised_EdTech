"use client";

import { QuestionPreview } from "@qbank/content-renderer";

import type { PaperText } from "@/lib/paper";

/** One previewed question under its passage, with the right answer marked. */
export function PaperQuestion({ text }: { text: PaperText | "failed" | undefined }) {
  if (text === undefined) {
    return (
      <p role="status" className="text-sm text-zinc-600 dark:text-zinc-400">
        Loading the question…
      </p>
    );
  }
  if (text === "failed") {
    return (
      <p role="alert" className="text-sm text-red-700 dark:text-red-300">
        This question could not be loaded. Press Hide and then Show to try again.
      </p>
    );
  }
  return (
    <div className="ml-10 overflow-x-auto rounded-md border border-zinc-200 px-3 py-2 dark:border-zinc-800">
      <QuestionPreview
        content={text.content}
        passage={text.passage ? { body: text.passage } : undefined}
        reveal
      />
    </div>
  );
}
