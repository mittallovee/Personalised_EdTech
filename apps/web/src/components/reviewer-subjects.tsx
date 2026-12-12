"use client";

import type { components, ErrorResponse } from "@qbank/api-client";
import { useCallback, useEffect, useState } from "react";

import { api, errorMessage } from "@/lib/api";
import { canReview, speedText, type Reviewer } from "@/lib/reviewers";
import { useAll } from "@/lib/use-all";
import { NETWORK } from "@/lib/use-catalogue";

type Member = components["schemas"]["MemberOut"];

const BUTTON =
  "rounded-md border border-zinc-300 px-3 py-1 text-sm disabled:opacity-60 dark:border-zinc-700";

function fetchMembers(cursor: string | null) {
  return api().GET("/api/v1/members", { params: { query: cursor ? { cursor } : {} } });
}

function fetchSubjects(cursor: string | null) {
  return api().GET("/api/v1/taxonomy/nodes", {
    params: { query: { kind: "SUBJECT", limit: 100, ...(cursor ? { cursor } : {}) } },
  });
}

/** Which subjects go to which reviewer, and how fast each decides (Q-07). Admins only. */
export function ReviewerSubjects() {
  const members = useAll<Member>("members", fetchMembers);
  const subjects = useAll("subjects", fetchSubjects);
  const [reviewers, setReviewers] = useState<Reviewer[]>([]);
  const [problem, setProblem] = useState<string | null>(null);
  const [saved, setSaved] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const { data, error, response } = await api().GET("/api/v1/review/reviewers");
      if (data) setReviewers(data.data);
      else setProblem(errorMessage(error as ErrorResponse | undefined, response.status));
    } catch {
      setProblem(NETWORK);
    }
  }, []);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function save(member: Member, chosen: string[]) {
    setProblem(null);
    setSaved(null);
    try {
      const { error, response } = await api().PUT("/api/v1/review/reviewers/{user_id}/subjects", {
        params: { path: { user_id: member.user_id } },
        body: { subject_ids: chosen },
      });
      if (!response.ok) {
        setProblem(errorMessage(error as ErrorResponse | undefined, response.status));
        return;
      }
      setSaved(`Saved for ${member.display_name}.`);
      await load();
    } catch {
      setProblem(NETWORK);
    }
  }

  const found = new Map(reviewers.map((r) => [r.user_id, r]));
  return (
    <section aria-labelledby="reviewers" className="mt-10 grid max-w-2xl gap-3">
      <h2 id="reviewers" className="text-lg font-semibold">
        Reviewers and their subjects
      </h2>
      <p className="text-sm text-zinc-600 dark:text-zinc-400">
        A reviewer can narrow the queue to these subjects. It gives no permission and hides nothing.
      </p>
      {(members.failed || subjects.failed) && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          The members or subjects could not be loaded. Reload the page to try again.
        </p>
      )}
      {problem && (
        <p role="alert" className="text-sm text-red-700 dark:text-red-300">
          {problem}
        </p>
      )}
      {saved && (
        <p role="status" className="text-sm">
          {saved}
        </p>
      )}
      <ul className="grid gap-3">
        {members.items.filter(canReview).map((member) => (
          <li
            key={member.user_id}
            className="rounded-md border border-zinc-200 p-3 dark:border-zinc-800"
          >
            <form
              className="grid gap-2"
              onSubmit={(event) => {
                event.preventDefault();
                const chosen = new FormData(event.currentTarget).getAll("subject").map(String);
                void save(member, chosen);
              }}
            >
              <fieldset className="flex flex-wrap gap-x-4 gap-y-1">
                <legend className="text-sm font-medium">{member.display_name}</legend>
                {subjects.items.map((subject) => (
                  <label key={subject.id} className="flex items-center gap-1 text-sm">
                    <input
                      // Drawn again when the stored choice arrives or changes.
                      key={`${found.get(member.user_id)?.subject_ids.includes(subject.id)}`}
                      type="checkbox"
                      name="subject"
                      value={subject.id}
                      defaultChecked={found.get(member.user_id)?.subject_ids.includes(subject.id)}
                    />
                    {subject.name}
                  </label>
                ))}
              </fieldset>
              <p className="text-xs text-zinc-600 dark:text-zinc-400">
                {speedText(found.get(member.user_id))}
              </p>
              <button type="submit" className={`${BUTTON} justify-self-start`}>
                Save subjects
              </button>
            </form>
          </li>
        ))}
      </ul>
    </section>
  );
}
