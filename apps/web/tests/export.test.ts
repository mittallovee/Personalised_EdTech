import { describe, expect, it } from "vitest";

import { refusalText } from "../src/lib/export";

describe("refusalText", () => {
  it("says which question and why", () => {
    const error = {
      error: {
        code: "EXPORT_REFUSED",
        message: "x",
        details: { problems: [{ code: "ABC", reason: "It is not published." }] },
      },
    };
    expect(refusalText(error as never)).toBe("ABC: It is not published.");
    expect(refusalText(undefined)).toBeNull();
  });
});
