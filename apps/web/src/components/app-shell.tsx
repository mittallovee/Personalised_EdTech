import Link from "next/link";
import type { ReactNode } from "react";

import type { Me } from "@qbank/api-client";

import { NotificationBell } from "@/components/notification-bell";
import { showsNotifications, showsReview } from "@/lib/review";

// Modules arrive in later milestones (M5 AI, more admin screens).
const UPCOMING: string[] = [];

/**
 * Whether to show the Users & grants link. Only a hint for the menu: the API refuses everyone
 * else (403) whatever the menu shows, and decides what each person may do on the page.
 */
function showsUsers(me: Me): boolean {
  const role = me.organization?.role;
  return role === "OWNER" || role === "ADMIN" || me.acting_organization_id !== null;
}

/**
 * Whether to show the Audit log link: the same people as Users & grants, and platform admins, who
 * read platform-level events when they are not acting in a coaching. A hint, like the above.
 */
function showsAudit(me: Me): boolean {
  return showsUsers(me) || me.is_platform_admin;
}

/**
 * Whether to show the Syllabus link: for people in a coaching, and a platform admin acting in one.
 * A platform admin outside any coaching has no syllabus to see. A hint, like the above.
 */
function showsSyllabus(me: Me): boolean {
  return me.organization !== null || me.acting_organization_id !== null;
}

/** Whether to show the Coachings link: the platform admin's own screen. A hint, like the above. */
function showsCoachings(me: Me): boolean {
  return me.is_platform_admin;
}

export type Page =
  | "home"
  | "users"
  | "coachings"
  | "audit"
  | "questions"
  | "trends"
  | "coverage"
  | "tests"
  | "review"
  | "notifications"
  | "passages"
  | "syllabus"
  | "concepts"
  | "concept-links"
  | "exams-sources"
  | "import"
  | "answer-limits"
  | "review-rules"
  | "ai"
  | "ai-quality"
  | "storage"
  | "prompts"
  | "uploads"
  | "usage"
  | "profile";

const ITEM = "block rounded-md px-3 py-2";
const CURRENT = "bg-zinc-100 font-medium dark:bg-zinc-800";

export function AppShell({
  me,
  current,
  onSignOut,
  onStopActing,
  children,
}: {
  me: Me;
  current: Page;
  onSignOut: () => void;
  onStopActing: () => void;
  children: ReactNode;
}) {
  return (
    <div className="flex min-h-screen flex-col">
      {me.acting_organization_id && (
        <div
          role="region"
          aria-label="Acting in a coaching"
          className="flex flex-wrap items-center justify-between gap-2 bg-amber-200 px-6 py-2 text-sm text-amber-950"
        >
          <span>
            Acting in <strong>{me.acting_organization_name}</strong>. You have full authority here,
            and what you change is recorded as a platform change.
          </span>
          <button
            type="button"
            onClick={onStopActing}
            className="rounded-md border border-amber-900 px-3 py-1 font-medium hover:bg-amber-300"
          >
            Stop acting
          </button>
        </div>
      )}
      <header className="flex items-center justify-between border-b border-zinc-200 px-6 py-3 dark:border-zinc-800">
        <span className="font-semibold">{me.organization?.display_name ?? "Question Bank"}</span>
        <div className="flex items-center gap-4 text-sm">
          {showsNotifications(me) && <NotificationBell />}
          <span>{me.display_name}</span>
          <button
            type="button"
            onClick={onSignOut}
            className="rounded-md border border-zinc-300 px-3 py-1 hover:bg-zinc-100 dark:border-zinc-700 dark:hover:bg-zinc-800"
          >
            Sign out
          </button>
        </div>
      </header>
      <div className="flex flex-1">
        <nav
          aria-label="Modules"
          className="w-52 border-r border-zinc-200 p-4 dark:border-zinc-800"
        >
          <ul className="space-y-1 text-sm">
            <li>
              <Link
                href="/"
                aria-current={current === "home" ? "page" : undefined}
                className={`${ITEM} ${current === "home" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
              >
                Home
              </Link>
            </li>
            {showsCoachings(me) && (
              <li>
                <Link
                  href="/platform/coachings"
                  aria-current={current === "coachings" ? "page" : undefined}
                  className={`${ITEM} ${current === "coachings" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Coachings
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/questions"
                  aria-current={current === "questions" ? "page" : undefined}
                  className={`${ITEM} ${current === "questions" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Questions
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/trends"
                  aria-current={current === "trends" ? "page" : undefined}
                  className={`${ITEM} ${current === "trends" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Past papers
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/coverage"
                  aria-current={current === "coverage" ? "page" : undefined}
                  className={`${ITEM} ${current === "coverage" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Coverage
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/tests"
                  aria-current={current === "tests" ? "page" : undefined}
                  className={`${ITEM} ${current === "tests" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Tests
                </Link>
              </li>
            )}
            {showsReview(me) && (
              <li>
                <Link
                  href="/review"
                  aria-current={current === "review" ? "page" : undefined}
                  className={`${ITEM} ${current === "review" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Review
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/passages"
                  aria-current={current === "passages" ? "page" : undefined}
                  className={`${ITEM} ${current === "passages" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Passages
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/users"
                  aria-current={current === "users" ? "page" : undefined}
                  className={`${ITEM} ${current === "users" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Users &amp; grants
                </Link>
              </li>
            )}
            {showsAudit(me) && (
              <li>
                <Link
                  href="/admin/audit"
                  aria-current={current === "audit" ? "page" : undefined}
                  className={`${ITEM} ${current === "audit" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Audit log
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/admin/syllabus"
                  aria-current={current === "syllabus" ? "page" : undefined}
                  className={`${ITEM} ${current === "syllabus" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Syllabus
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/admin/concepts"
                  aria-current={current === "concepts" ? "page" : undefined}
                  className={`${ITEM} ${current === "concepts" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Concepts
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/admin/concept-links"
                  aria-current={current === "concept-links" ? "page" : undefined}
                  className={`${ITEM} ${current === "concept-links" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Concept links
                </Link>
              </li>
            )}
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/admin/exams-sources"
                  aria-current={current === "exams-sources" ? "page" : undefined}
                  className={`${ITEM} ${current === "exams-sources" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Exams &amp; sources
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/syllabus-import"
                  aria-current={current === "import" ? "page" : undefined}
                  className={`${ITEM} ${current === "import" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Bulk import
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/answer-limits"
                  aria-current={current === "answer-limits" ? "page" : undefined}
                  className={`${ITEM} ${current === "answer-limits" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Answer limits
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/review-rules"
                  aria-current={current === "review-rules" ? "page" : undefined}
                  className={`${ITEM} ${current === "review-rules" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Review rules
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/ai"
                  aria-current={current === "ai" ? "page" : undefined}
                  className={`${ITEM} ${current === "ai" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  AI
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/ai-quality"
                  aria-current={current === "ai-quality" ? "page" : undefined}
                  className={`${ITEM} ${current === "ai-quality" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  AI quality
                </Link>
              </li>
            )}
            {showsUsers(me) && (
              <li>
                <Link
                  href="/admin/storage"
                  aria-current={current === "storage" ? "page" : undefined}
                  className={`${ITEM} ${current === "storage" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Storage
                </Link>
              </li>
            )}
            <li>
              <Link
                href="/prompts"
                aria-current={current === "prompts" ? "page" : undefined}
                className={`${ITEM} ${current === "prompts" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
              >
                Prompt library
              </Link>
            </li>
            {showsSyllabus(me) && (
              <li>
                <Link
                  href="/uploads"
                  aria-current={current === "uploads" ? "page" : undefined}
                  className={`${ITEM} ${current === "uploads" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
                >
                  Uploads
                </Link>
              </li>
            )}
            <li>
              <Link
                href="/usage"
                aria-current={current === "usage" ? "page" : undefined}
                className={`${ITEM} ${current === "usage" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
              >
                AI usage
              </Link>
            </li>
            <li>
              <Link
                href="/profile"
                aria-current={current === "profile" ? "page" : undefined}
                className={`${ITEM} ${current === "profile" ? CURRENT : "hover:bg-zinc-50 dark:hover:bg-zinc-900"}`}
              >
                Profile
              </Link>
            </li>
            {UPCOMING.map((name) => (
              <li
                key={name}
                className="px-3 py-2 text-zinc-500 dark:text-zinc-400"
                title="Coming in a later milestone"
              >
                {name}
              </li>
            ))}
          </ul>
        </nav>
        <main className="flex-1 p-8">{children}</main>
      </div>
    </div>
  );
}
