"use client";

import Link from "next/link";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { api, errorMessage } from "@/lib/api";
import {
  ROLES,
  keyUseText,
  roleText,
  skippedText,
  summaryText,
  whoPlaced,
  type Group,
  type KeyUse,
  type Role,
} from "@/lib/ingest-groups";
import { NETWORK } from "@/lib/use-catalogue";

const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";
const PRIMARY =
  "rounded-md bg-zinc-900 px-3 py-1 text-sm text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD = "rounded-md border border-zinc-300 px-2 py-1 dark:border-zinc-700 dark:bg-zinc-950";
const NEW_GROUP = "__new__";

/**
 * Where this file sits among the papers, answer keys and solutions (M9, G-07): the AI proposes, a
 * person can move the file, and the answer key can be used for the whole paper after a preview.
 * The server decides every placement and match; nothing here is a rule.
 */
export function GroupSection({ fileId, onChanged }: { fileId: string; onChanged: () => void }) {
  const [groups, setGroups] = useState<Group[] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [moving, setMoving] = useState(false);
  const [preview, setPreview] = useState<KeyUse | null>(null);
  const [done, setDone] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const { data, error, response } = await api().GET("/api/v1/ingest/groups");
      if (data) setGroups(data.data);
      else setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    }
  }, []);

  useEffect(() => {
    const first = setTimeout(() => void load(), 0);
    return () => clearTimeout(first);
  }, [load]);

  const mine = groups?.find((group) => group.files.some((f) => f.file_id === fileId)) ?? null;
  const me = mine?.files.find((f) => f.file_id === fileId) ?? null;

  async function move(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const target = String(form.get("group"));
    const role = String(form.get("role")) as Role;
    const label = String(form.get("label") ?? "").trim();
    setBusy(true);
    setProblem(null);
    try {
      const { response, error } = await api().PUT("/api/v1/ingest/files/{file_id}/group", {
        params: { path: { file_id: fileId } },
        body:
          target === NEW_GROUP
            ? { new_group_label: label || "A group of its own", role }
            : { group_id: target, role },
      });
      if (!response.ok) {
        setProblem(errorMessage(error, response.status));
        return;
      }
      setMoving(false);
      setPreview(null);
      await load();
      onChanged();
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function applyKeys(dryRun: boolean) {
    setBusy(true);
    setProblem(null);
    setDone(null);
    try {
      const { data, error, response } = await api().POST(
        "/api/v1/ingest/files/{file_id}/use-keys",
        {
          params: { path: { file_id: fileId } },
          body: { dry_run: dryRun, include_solution: false },
        },
      );
      if (!data) {
        setProblem(errorMessage(error, response.status));
        return;
      }
      if (dryRun) {
        setPreview(data);
      } else {
        setPreview(null);
        setDone(keyUseText(data));
        await load();
        onChanged();
      }
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Paper, answer key and solutions" className="grid gap-2">
      <h2 className="text-lg font-semibold">Paper, answer key and solutions</h2>
      {groups === null && !problem && <p className="text-sm">Loading…</p>}
      {groups !== null && !mine && (
        <p className="text-sm text-zinc-600 dark:text-zinc-400">
          This file is in no group. Files are grouped once their questions have been read and a
          paper title was found on the pages, or you can put it in a group yourself.
        </p>
      )}
      {mine && (
        <div className="grid gap-2 rounded-md border border-zinc-200 p-3 text-sm dark:border-zinc-800">
          <p className="font-medium">{mine.label}</p>
          <ul aria-label="Files of this paper" className="grid gap-1">
            {mine.files.map((file) => (
              <li key={file.file_id}>
                <span className="font-medium">{roleText(file.role)}: </span>
                {file.file_id === fileId ? (
                  <span>{file.file_name} (this file)</span>
                ) : (
                  <Link href={`/uploads/${file.file_id}`} className="underline">
                    {file.file_name}
                  </Link>
                )}
                <span className="text-zinc-600 dark:text-zinc-400">
                  {" "}
                  · {whoPlaced(file.source)}
                  {file.evidence ? ` · ${file.evidence}` : ""}
                </span>
              </li>
            ))}
          </ul>
          {mine.hidden_files > 0 && (
            <p className="text-zinc-600 dark:text-zinc-400">
              {mine.hidden_files} more file{mine.hidden_files === 1 ? "" : "s"} in this group that
              you may not see.
            </p>
          )}
          <p>{summaryText(mine.pairing)}</p>
          {mine.pairing.unmatched_key_lines.length > 0 && (
            <details>
              <summary>
                {mine.pairing.unmatched_key_lines.length} key line
                {mine.pairing.unmatched_key_lines.length === 1 ? "" : "s"} that no question matched
              </summary>
              <ul className="mt-1 grid gap-1">
                {mine.pairing.unmatched_key_lines.map((line) => (
                  <li key={line.entry_id}>
                    Number {line.number}
                    {line.section ? ` (${line.section})` : ""}: {line.answer_text ?? "no answer"} ·{" "}
                    {line.file_name}, page {line.page_no}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}

      {mine && mine.pairing.questions > 0 && (
        <div className="grid gap-2 text-sm">
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              className={BUTTON}
              disabled={busy}
              onClick={() => void applyKeys(true)}
            >
              Preview: use the key&rsquo;s answers where clear
            </button>
          </div>
          {preview && (
            <div aria-label="What using the key would do" role="region" className="grid gap-2">
              <p role="status">{keyUseText(preview)}</p>
              {preview.skipped > 0 && (
                <details>
                  <summary>Why {preview.skipped} are left</summary>
                  <ul className="mt-1 grid gap-1">
                    {preview.data
                      .filter((r) => r.result === "SKIPPED")
                      .map((r) => (
                        <li key={r.candidate_id}>
                          Question {r.printed_number ?? `(page ${r.page_no})`}:{" "}
                          {skippedText(r.reason)}
                        </li>
                      ))}
                  </ul>
                </details>
              )}
              {preview.would_apply > 0 && (
                <button
                  type="button"
                  className={`${PRIMARY} justify-self-start`}
                  disabled={busy}
                  onClick={() => void applyKeys(false)}
                >
                  Fill in {preview.would_apply} answer{preview.would_apply === 1 ? "" : "s"}
                </button>
              )}
            </div>
          )}
          {done && <p role="status">{done}</p>}
        </div>
      )}

      {groups !== null && (
        <div className="grid gap-2 text-sm">
          {!moving ? (
            <button
              type="button"
              className={`${BUTTON} justify-self-start`}
              onClick={() => setMoving(true)}
            >
              Move this file…
            </button>
          ) : (
            <form
              onSubmit={move}
              aria-label="Move this file"
              className="grid max-w-md gap-2 rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
            >
              <label className="grid gap-1">
                <span className="font-medium">Group</span>
                <select name="group" defaultValue={mine?.id ?? NEW_GROUP} className={FIELD}>
                  {groups.map((group) => (
                    <option key={group.id} value={group.id}>
                      {group.label}
                    </option>
                  ))}
                  <option value={NEW_GROUP}>A new group for this file</option>
                </select>
              </label>
              <label className="grid gap-1">
                <span className="font-medium">Name of the new group (if new)</span>
                <input name="label" maxLength={200} className={FIELD} />
              </label>
              <label className="grid gap-1">
                <span className="font-medium">This file is</span>
                <select name="role" defaultValue={me?.role ?? "PAPER"} className={FIELD}>
                  {ROLES.map((role) => (
                    <option key={role} value={role}>
                      {roleText(role)}
                    </option>
                  ))}
                </select>
              </label>
              <div className="flex gap-2">
                <button type="submit" className={PRIMARY} disabled={busy}>
                  Move
                </button>
                <button type="button" className={BUTTON} onClick={() => setMoving(false)}>
                  Cancel
                </button>
              </div>
            </form>
          )}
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
