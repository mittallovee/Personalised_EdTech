"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import { roleText, summaryText, type Group } from "@/lib/ingest-groups";

/** The papers and the files that belong to each, on the Uploads page (M9, G-07). Read only here:
 * a file is moved on its own page. Nothing is shown until there is a group. */
export function GroupsList({ version }: { version: number }) {
  const [groups, setGroups] = useState<Group[]>([]);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const { data } = await api().GET("/api/v1/ingest/groups");
        if (!cancelled && data) setGroups(data.data);
      } catch {
        // The list is a convenience; the documents below still work without it.
      }
    }
    const first = setTimeout(() => void load(), 0);
    return () => {
      cancelled = true;
      clearTimeout(first);
    };
  }, [version]);

  if (groups.length === 0) return null;
  return (
    <section aria-label="Papers and their answer keys" className="grid gap-2">
      <h2 className="text-lg font-semibold">Papers and their answer keys</h2>
      <ul className="grid gap-2">
        {groups.map((group) => (
          <li
            key={group.id}
            className="rounded-md border border-zinc-200 p-3 text-sm dark:border-zinc-800"
          >
            <p className="font-medium">{group.label}</p>
            <ul className="mt-1 grid gap-1">
              {group.files.map((file) => (
                <li key={file.file_id}>
                  <span className="text-zinc-600 dark:text-zinc-400">{roleText(file.role)}: </span>
                  <Link href={`/uploads/${file.file_id}`} className="underline">
                    {file.file_name}
                  </Link>
                </li>
              ))}
            </ul>
            <p className="mt-1 text-zinc-600 dark:text-zinc-400">{summaryText(group.pairing)}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
