import { describe, expect, it } from "vitest";

import { canReview, speedText } from "../src/lib/reviewers";

const member = { status: "ACTIVE", role: "FACULTY", grants: [] as string[] };
const reviewer = { user_id: "u", subject_ids: [], decisions: 3, median_hours: 5.2 };

describe("reviewer routing", () => {
  it("lists admins and faculty with a review grant", () => {
    expect(canReview(member as never)).toBe(false);
    expect(canReview({ ...member, grants: ["QC"] } as never)).toBe(true);
    expect(canReview({ ...member, role: "ADMIN" } as never)).toBe(true);
    expect(canReview({ ...member, role: "ADMIN", status: "REMOVED" } as never)).toBe(false);
  });

  it("words the speed", () => {
    expect(speedText(undefined)).toBe("No reviews in the last 30 days");
    expect(speedText(reviewer)).toBe("3 reviews, typically 5 h after it starts waiting");
    expect(speedText({ ...reviewer, decisions: 1, median_hours: 0.2 })).toContain("under an hour");
  });
});
