import Link from "next/link";
import type { ReactNode } from "react";

import type { Me } from "@qbank/api-client";

import { NotificationBell } from "@/components/notification-bell";
import { showsNotifications, showsReview } from "@/lib/review";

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

/**
 * Whether to show the Dataset copies link (A-08): a coaching's Owner decides on a copy, and a
 * platform admin outside any coaching asks for one. A hint, like the above.
 */
function showsCopies(me: Me): boolean {
  if (me.acting_organization_id !== null) return false;
  return me.is_platform_admin || me.organization?.role === "OWNER";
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
  | "test-paper"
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
  | "dataset-copies"
  | "prompts"
  | "uploads"
  | "usage"
  | "profile";

type Entry = { page: Page; href: string; label: string; show: boolean };
type Group = { title: string; open: boolean; entries: Entry[] };

/** The side bar. Who sees which link is only a hint: the API checks every request itself. */
function menu(me: Me): Group[] {
  const coaching = showsSyllabus(me);
  const managers = showsUsers(me);
  const link = (page: Page, href: string, label: string, show = true): Entry => ({
    page,
    href,
    label,
    show,
  });
  return [
    {
      title: "Tests",
      open: true,
      entries: [
        link("test-paper", "/tests/paper", "Test paper", coaching),
        link("tests", "/tests", "Quick test", coaching),
      ],
    },
    {
      title: "Questions",
      open: true,
      entries: [
        link("questions", "/questions", "Question bank", coaching),
        link("review", "/review", "Review", showsReview(me)),
        link("passages", "/passages", "Passages", coaching),
        link("uploads", "/uploads", "Uploads", coaching),
        link("trends", "/trends", "Past papers", coaching),
        link("coverage", "/coverage", "Coverage", coaching),
      ],
    },
    {
      title: "Syllabus",
      open: false,
      entries: [
        link("syllabus", "/admin/syllabus", "Syllabus", coaching),
        link("concepts", "/admin/concepts", "Concepts", coaching),
        link("concept-links", "/admin/concept-links", "Concept links", coaching),
        link("exams-sources", "/admin/exams-sources", "Exams & sources", coaching),
        link("import", "/admin/syllabus-import", "Bulk import", managers),
      ],
    },
    {
      title: "AI",
      open: false,
      entries: [
        link("ai", "/admin/ai", "AI", managers),
        link("ai-quality", "/admin/ai-quality", "AI quality", managers),
        link("usage", "/usage", "AI usage"),
        link("prompts", "/prompts", "Prompt library"),
      ],
    },
    {
      title: "Admin",
      open: false,
      entries: [
        link("coachings", "/platform/coachings", "Coachings", showsCoachings(me)),
        link("users", "/admin/users", "Users & grants", managers),
        link("audit", "/admin/audit", "Audit log", showsAudit(me)),
        link("answer-limits", "/admin/answer-limits", "Answer limits", managers),
        link("review-rules", "/admin/review-rules", "Review rules", managers),
        link("storage", "/admin/storage", "Storage", managers),
        link("dataset-copies", "/admin/dataset-copies", "Dataset copies", showsCopies(me)),
      ],
    },
  ];
}

const ITEM = "block rounded-md px-3 py-1.5";
const IDLE = "text-slate-300 hover:bg-slate-800 hover:text-white";
const CURRENT = "bg-teal-700 font-medium text-white";

function NavLink({ entry, current }: { entry: Omit<Entry, "show">; current: Page }) {
  const here = current === entry.page;
  return (
    <li>
      <Link
        href={entry.href}
        aria-current={here ? "page" : undefined}
        className={`${ITEM} ${here ? CURRENT : IDLE}`}
      >
        {entry.label}
      </Link>
    </li>
  );
}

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
      <header className="flex items-center justify-between border-b border-zinc-200 bg-white px-6 py-3 dark:border-zinc-800 dark:bg-zinc-950">
        <span className="text-lg font-semibold text-teal-800 dark:text-teal-300">
          {me.organization?.display_name ?? "Question Bank"}
        </span>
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
        <nav aria-label="Modules" className="w-56 shrink-0 bg-slate-900 p-3 text-sm">
          <ul className="space-y-0.5">
            <NavLink entry={{ page: "home", href: "/", label: "Home" }} current={current} />
          </ul>
          {menu(me).map((group) => {
            const entries = group.entries.filter((entry) => entry.show);
            if (entries.length === 0) return null;
            const inside = entries.some((entry) => entry.page === current);
            return (
              <details key={group.title} open={group.open || inside} className="group mt-3">
                <summary className="flex cursor-pointer list-none items-center justify-between rounded-md px-3 py-1 text-xs font-semibold tracking-wider text-slate-400 uppercase hover:text-white">
                  {group.title}
                  <span aria-hidden="true" className="transition-transform group-open:rotate-90">
                    ›
                  </span>
                </summary>
                <ul className="mt-1 space-y-0.5">
                  {entries.map((entry) => (
                    <NavLink key={entry.page} entry={entry} current={current} />
                  ))}
                </ul>
              </details>
            );
          })}
          <ul className="mt-4 space-y-0.5 border-t border-slate-700 pt-3">
            <NavLink
              entry={{ page: "profile", href: "/profile", label: "Profile" }}
              current={current}
            />
          </ul>
        </nav>
        <main className="min-w-0 flex-1 bg-zinc-50 p-8 dark:bg-zinc-950">{children}</main>
      </div>
    </div>
  );
}
