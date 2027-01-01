"use client";

import { useState } from "react";

import { api } from "@/lib/api";
import { missingTexts, withTexts, type PaperText, type PaperTexts } from "@/lib/paper";

/** Which previewed questions are open, and their text, read once and in one request. */
export function usePaperTexts() {
  const [shown, setShown] = useState<ReadonlySet<string>>(new Set());
  const [texts, setTexts] = useState<PaperTexts>({});

  async function show(ids: string[]) {
    setShown((current) => new Set([...current, ...ids]));
    const asked = missingTexts(texts, ids);
    if (asked.length === 0) return;
    setTexts((current) => withTexts(current, asked, undefined)); // loading again, not failed
    let found: PaperText[];
    try {
      const { data } = await api().POST("/api/v1/quick-tests/pattern/questions", {
        body: { master_ids: asked },
      });
      found = data ?? [];
    } catch {
      found = [];
    }
    setTexts((current) => withTexts(current, asked, found));
  }

  function hide(ids: string[]) {
    setShown((current) => new Set([...current].filter((id) => !ids.includes(id))));
  }

  function reset() {
    setShown(new Set());
    setTexts({});
  }

  return { shown, texts, show, hide, reset };
}
