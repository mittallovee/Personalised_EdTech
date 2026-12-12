"use client";

import type { components } from "@qbank/api-client";
import { useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { ReviewerSubjects } from "@/components/reviewer-subjects";
import { api, errorMessage, ifMatch } from "@/lib/api";
import { canManageCatalogues } from "@/lib/syllabus";
import { NETWORK } from "@/lib/use-catalogue";
import { useMe } from "@/lib/use-me";

type Rules = components["schemas"]["ReviewSettingsOut"];

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const OK =
  "rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200";
const WARN =
  "rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:bg-amber-950 dark:text-amber-200";
const FEWEST = 2; // the API refuses to turn the rule on below this (M8-D2)

/**
 * Review rules (E-03): whether the person who sent a question in may also pass QC on it and
 * approve it. The API decides who may change this and refuses to turn it on when too few people
 * could review; the page only shows what it says.
 */
export default function ReviewRulesPage() {
  const { me, loadError, shellError, retry, signOut, stopActing } = useMe();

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
    <AppShell me={me} current="review-rules" onSignOut={signOut} onStopActing={stopActing}>
      <h1 className="text-2xl font-semibold">Review rules</h1>
      <p className="mt-1 max-w-2xl text-sm text-zinc-600 dark:text-zinc-400">
        Who may check a question before it is published. A change applies to the next step anyone
        takes; nothing already reviewed is touched.
      </p>
      {shellError && (
        <p role="alert" className={`mt-4 max-w-2xl ${ALERT}`}>
          {shellError}
        </p>
      )}
      <div className="mt-6 max-w-2xl">
        {canManageCatalogues(me) ? (
          <RulesForm />
        ) : (
          <p role="alert" className={ALERT}>
            Only the Owner and admins may see or change the review rules.
          </p>
        )}
      </div>
      {canManageCatalogues(me) && <ReviewerSubjects />}
    </AppShell>
  );
}

function RulesForm() {
  const [rules, setRules] = useState<Rules | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const { data, response } = await api().GET("/api/v1/settings/review");
        if (cancelled) return;
        if (data) {
          setRules(data);
          setProblem(null);
        } else {
          setProblem(
            response.status === 403
              ? "Only the Owner and admins may see or change the review rules."
              : "The review rules could not be loaded.",
          );
        }
      } catch {
        if (!cancelled) setProblem(NETWORK);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  async function save(on: boolean) {
    if (!rules || busy) return;
    setBusy(true);
    setMessage(null);
    try {
      const { data, error, response } = await api().PUT("/api/v1/settings/review", {
        params: { header: { "If-Match": ifMatch(rules.revision) } },
        body: { reviewer_must_differ: on },
      });
      if (data) {
        setRules(data);
        setMessage({ ok: true, text: "Saved." });
      } else if (response.status === 412) {
        setMessage({ ok: false, text: "Someone else changed this. It has been reloaded." });
        setAttempt((n) => n + 1);
      } else {
        setMessage({ ok: false, text: errorMessage(error as never, response.status) });
      }
    } catch {
      setMessage({ ok: false, text: NETWORK });
    } finally {
      setBusy(false);
    }
  }

  if (problem) {
    return (
      <p role="alert" className={ALERT}>
        {problem}{" "}
        <button type="button" className="underline" onClick={() => setAttempt((n) => n + 1)}>
          Try again
        </button>
      </p>
    );
  }
  if (!rules) return <p>Loading…</p>;
  const tooFew = Math.min(rules.can_qc, rules.can_approve) < FEWEST;

  return (
    <section aria-label="Reviewer must differ" className="grid gap-3">
      <label className="flex items-start gap-2">
        <input
          type="checkbox"
          className="mt-1"
          checked={rules.reviewer_must_differ}
          disabled={busy}
          onChange={(event) => void save(event.target.checked)}
        />
        <span>
          Someone other than the person who sent a question in must pass QC on it and approve it
          <span className="block text-sm text-zinc-600 dark:text-zinc-400">
            The person who sent it in can still withdraw it, and publish it once others have
            reviewed it.
          </span>
        </span>
      </label>
      <p className="text-sm">
        People who can pass QC: {rules.can_qc}. People who can approve: {rules.can_approve}. The
        Owner and admins count; faculty need the right on Users &amp; grants.
      </p>
      {tooFew && (
        <p role={rules.reviewer_must_differ ? "alert" : undefined} className={WARN}>
          {rules.reviewer_must_differ
            ? "Fewer than two people can pass QC or approve now, so a question sent in by one of them may never be published. Give someone the right, or turn this off."
            : "At least two people must be able to pass QC, and two to approve, before this can be turned on."}
        </p>
      )}
      {message && (
        <p role={message.ok ? "status" : "alert"} className={message.ok ? OK : ALERT}>
          {message.text}
        </p>
      )}
    </section>
  );
}
