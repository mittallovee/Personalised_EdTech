"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import { stateText } from "@/lib/ingest";
import {
  FLAG,
  cannotDeleteText,
  keptText,
  nameMatches,
  purgeProblem,
  removedLines,
  type PurgePreview,
} from "@/lib/purge";
import {
  bytesText,
  filesText,
  kindText,
  listCutText,
  notCountedText,
  pagesText,
  picturesText,
  questionsMadeText,
  type StorageFile,
  type StorageReport,
} from "@/lib/storage";
import { canManageCatalogues } from "@/lib/syllabus";
import { useMe } from "@/lib/use-me";

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const NETWORK = "Cannot reach the server. Check your connection and try again.";

/**
 * Admin, Storage (M13, G-10): how much room this coaching's files take, and which original files
 * take the most. Read-only. This page only asks and shows; the server counts and decides who may see.
 */
export default function StoragePage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();
  const [report, setReport] = useState<StorageReport | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [canPurge, setCanPurge] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const allowed = me !== null && canManageCatalogues(me);

  const load = useCallback(async () => {
    setBusy(true);
    setProblem(null);
    try {
      const [{ data, error, response }, features] = await Promise.all([
        api().GET("/api/v1/storage"),
        api().GET("/api/v1/features"),
      ]);
      setCanPurge(features.data?.enabled.includes(FLAG) ?? false);
      if (data) {
        setReport(data);
        return;
      }
      setProblem(errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (!allowed) return;
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [allowed, load]);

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
    <AppShell me={me} current="storage" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Storage</h1>
      <p className="mt-1 max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">
        How much room this coaching&apos;s files take, and which uploaded documents take the most.
        Nothing here changes anything: it is only a count.
      </p>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}

      {!allowed ? (
        <p role="alert" className={`mt-6 max-w-2xl ${ALERT}`}>
          Only the Owner and admins may see storage.
        </p>
      ) : (
        <>
          {problem && (
            <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
              {problem}
            </p>
          )}
          {!report && busy && <p className="mt-6 text-sm">Loading…</p>}
          {notice && (
            <p role="status" className="mt-4 max-w-2xl text-sm text-green-800 dark:text-green-300">
              {notice}
            </p>
          )}
          {report && (
            <Report
              report={report}
              canPurge={canPurge}
              onPurged={(name) => {
                setNotice(
                  `Deleting "${name}" has started. It runs in the background and leaves this list when it is done.`,
                );
                void load();
              }}
            />
          )}
        </>
      )}
    </AppShell>
  );
}

function Report({
  report,
  canPurge,
  onPurged,
}: {
  report: StorageReport;
  canPurge: boolean;
  onPurged: (name: string) => void;
}) {
  const [chosen, setChosen] = useState<StorageFile | null>(null);
  const notCounted = notCountedText(report.page_pictures.pages_not_counted);
  const cut = listCutText(report);
  return (
    <>
      <section aria-label="Totals" className="mt-6">
        <dl className="grid max-w-4xl gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Total
            label="Total counted"
            value={bytesText(report.total_bytes)}
            detail="The three parts added up"
          />
          <Total
            label="Uploaded originals"
            value={bytesText(report.originals.bytes)}
            detail={filesText(report.originals.files)}
          />
          <Total
            label="Page pictures"
            value={bytesText(report.page_pictures.bytes)}
            detail={`${pagesText(report.page_pictures.pages)}, with thumbnails and figure crops`}
          />
          <Total
            label="Question pictures"
            value={bytesText(report.question_pictures.bytes)}
            detail={picturesText(report.question_pictures.pictures)}
          />
        </dl>
        {notCounted && (
          <p
            role="status"
            className="mt-4 max-w-3xl rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-200"
          >
            {notCounted}
          </p>
        )}
        <p className="mt-4 max-w-3xl text-sm text-zinc-600 dark:text-zinc-400">{report.note}</p>
      </section>

      <section aria-label="Uploaded originals" className="mt-8">
        <h2 className="text-lg font-semibold">Largest uploaded originals</h2>
        {report.files.length === 0 ? (
          <p className="mt-2 text-sm text-zinc-600 dark:text-zinc-400">
            No documents have been uploaded yet.
          </p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full min-w-[56rem] border-collapse text-left text-sm">
              <caption className="sr-only">
                Uploaded originals, the ones taking the most room first
              </caption>
              <thead>
                <tr className="border-b border-zinc-300 dark:border-zinc-700">
                  <th scope="col" className="py-2 pr-3">
                    File
                  </th>
                  <th scope="col" className="py-2 pr-3">
                    Original
                  </th>
                  <th scope="col" className="py-2 pr-3">
                    Page pictures
                  </th>
                  <th scope="col" className="py-2 pr-3">
                    Questions made
                  </th>
                  <th scope="col" className="py-2 pr-3">
                    Uploaded by
                  </th>
                  <th scope="col" className="py-2">
                    Uploaded
                  </th>
                  {canPurge && (
                    <th scope="col" className="py-2 pl-3">
                      <span className="sr-only">Delete</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {report.files.map((file) => (
                  <Line
                    key={file.id}
                    file={file}
                    onDelete={canPurge ? () => setChosen(file) : undefined}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
        {cut && <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">{cut}</p>}
      </section>
      {chosen && (
        <PurgeDialog
          key={chosen.id}
          file={chosen}
          onClose={() => setChosen(null)}
          onDone={() => {
            setChosen(null);
            onPurged(chosen.file_name);
          }}
        />
      )}
    </>
  );
}

function Total({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <div className="rounded-md border border-zinc-200 p-4 dark:border-zinc-800">
      <dt className="text-sm text-zinc-600 dark:text-zinc-400">{label}</dt>
      <dd className="mt-1 text-xl font-semibold">{value}</dd>
      <dd className="mt-1 text-xs text-zinc-500 dark:text-zinc-400">{detail}</dd>
    </div>
  );
}

function Line({ file, onDelete }: { file: StorageFile; onDelete?: () => void }) {
  return (
    <tr className="border-b border-zinc-200 align-top dark:border-zinc-800">
      <th scope="row" className="py-2 pr-3 font-medium">
        <span className="break-all">{file.file_name}</span>
        <span className="block text-xs font-normal text-zinc-500 dark:text-zinc-400">
          {kindText(file.kind)}, {stateText(file.state)}
        </span>
      </th>
      <td className="py-2 pr-3">{bytesText(file.byte_size)}</td>
      <td className="py-2 pr-3">
        {bytesText(file.page_bytes)}
        <span className="block text-xs text-zinc-500 dark:text-zinc-400">
          {pagesText(file.pages)}
          {file.pages_not_counted > 0 && `, ${file.pages_not_counted} not counted yet`}
        </span>
      </td>
      <td className="py-2 pr-3">{questionsMadeText(file.questions_made)}</td>
      <td className="py-2 pr-3">{file.uploaded_by_name ?? "Name not available"}</td>
      <td className="py-2">{new Date(file.created_at).toLocaleDateString()}</td>
      {onDelete && (
        <td className="py-2 pl-3">
          <button
            type="button"
            onClick={onDelete}
            className="rounded-md border border-red-300 px-2 py-1 text-xs text-red-700 dark:border-red-800 dark:text-red-300"
          >
            Delete…
          </button>
        </td>
      )}
    </tr>
  );
}

/**
 * M13 13d (M13-D4): the warning before deleting an original for good. It shows what goes and what
 * stays, says that backups keep the file, and asks for the file's name typed out. The server
 * checks the name again and does the work in the background.
 */
function PurgeDialog({
  file,
  onClose,
  onDone,
}: {
  file: StorageFile;
  onClose: () => void;
  onDone: () => void;
}) {
  const [preview, setPreview] = useState<PurgePreview | null>(null);
  const [typed, setTyped] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let live = true;
    void (async () => {
      try {
        const { data, error, response } = await api().GET(
          "/api/v1/ingest/files/{file_id}/purge-preview",
          { params: { path: { file_id: file.id } } },
        );
        if (!live) return;
        if (data) setPreview(data);
        else
          setProblem(purgeProblem(error, response.status) ?? errorMessage(error, response.status));
      } catch {
        if (live) setProblem(NETWORK);
      }
    })();
    return () => {
      live = false;
    };
  }, [file.id]);

  async function remove() {
    if (!preview) return;
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().POST("/api/v1/ingest/files/{file_id}/purge", {
        params: { path: { file_id: file.id } },
        body: { confirm_name: typed },
      });
      if (data) onDone();
      else setProblem(purgeProblem(error, response.status) ?? errorMessage(error, response.status));
    } catch {
      setProblem(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  const blocked = preview ? cannotDeleteText(preview) : null;
  return (
    <section
      role="dialog"
      aria-modal="false"
      aria-labelledby="purge-title"
      className="mt-6 max-w-2xl rounded-md border border-red-300 p-4 dark:border-red-800"
    >
      <h2 id="purge-title" className="text-lg font-semibold">
        Delete &quot;<span className="break-all">{file.file_name}</span>&quot; for good?
      </h2>
      {!preview && !problem && <p className="mt-2 text-sm">Counting what would go…</p>}
      {preview && (
        <>
          <p className="mt-2 text-sm">This removes, and it cannot be undone:</p>
          <ul className="mt-1 list-disc pl-5 text-sm">
            {removedLines(preview).map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
          <p className="mt-2 text-sm">{keptText(preview)}</p>
          <p className="mt-2 text-sm font-medium">{preview.backups_note}</p>
          {blocked ? (
            <p role="status" className="mt-3 text-sm text-amber-800 dark:text-amber-300">
              {blocked}
            </p>
          ) : (
            <label className="mt-3 grid gap-1 text-sm">
              Type the file&apos;s name to confirm
              <input
                className="rounded-md border border-zinc-300 bg-white px-2 py-1 font-mono text-sm dark:border-zinc-700 dark:bg-zinc-900"
                value={typed}
                autoComplete="off"
                spellCheck={false}
                onChange={(e) => setTyped(e.target.value)}
              />
            </label>
          )}
        </>
      )}
      {problem && (
        <p role="alert" className={`mt-3 ${ALERT}`}>
          {problem}
        </p>
      )}
      <div className="mt-4 flex gap-2">
        {preview && !blocked && (
          <button
            type="button"
            disabled={busy || !nameMatches(typed, preview.file_name)}
            onClick={() => void remove()}
            className="rounded-md bg-red-700 px-3 py-1 text-sm text-white disabled:opacity-50"
          >
            Delete for good
          </button>
        )}
        <button
          type="button"
          onClick={onClose}
          className="rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700"
        >
          Cancel
        </button>
      </div>
    </section>
  );
}
