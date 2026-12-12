import type { components } from "@qbank/api-client";

/** Reviewer routing (Q-07). The API measures; this picks who to list and words the numbers. */

export type Reviewer = components["schemas"]["ReviewerOut"];
type Member = components["schemas"]["MemberOut"];

const REVIEW_GRANTS = ["QC", "APPROVE", "PUBLISH"];

/** Active members who can review: the Owner and admins, and faculty with a review grant. */
export function canReview(member: Member): boolean {
  if (member.status !== "ACTIVE") return false;
  return member.role !== "FACULTY" || member.grants.some((g) => REVIEW_GRANTS.includes(g));
}

export function speedText(reviewer: Reviewer | undefined): string {
  if (!reviewer || reviewer.decisions === 0) return "No reviews in the last 30 days";
  const count = `${reviewer.decisions} ${reviewer.decisions === 1 ? "review" : "reviews"}`;
  const hours = reviewer.median_hours;
  if (hours === null) return count;
  const wait =
    hours < 1
      ? "under an hour"
      : hours < 48
        ? `${Math.round(hours)} h`
        : `${Math.round(hours / 24)} days`;
  return `${count}, typically ${wait} after it starts waiting`;
}
