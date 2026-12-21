"use client";

import { useCallback, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { api, errorMessage } from "@/lib/api";
import { stateText } from "@/lib/ingest";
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
  const allowed = me !== null && canManageCatalogues(me);

  const load = useCallback(async () => {
    setBusy(true);
    setProblem(null);
    try {
      const { data, error, response } = await api().GET("/api/v1/storage");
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
          {report && <Report report={report} />}
        </>
      )}
    </AppShell>
  );
}

function Report({ report }: { report: StorageReport }) {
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
                </tr>
              </thead>
              <tbody>
                {report.files.map((file) => (
                  <Line key={file.id} file={file} />
                ))}
              </tbody>
            </table>
          </div>
        )}
        {cut && <p className="mt-3 text-sm text-zinc-600 dark:text-zinc-400">{cut}</p>}
      </section>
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

function Line({ file }: { file: StorageFile }) {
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
    </tr>
  );
}
