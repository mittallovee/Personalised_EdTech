import { describe, expect, it } from "vitest";

import {
  AFTER_SIGN_IN,
  LOW_RECOVERY_CODES,
  SECOND_FACTOR_PAGE,
  codesAsText,
  groupSecret,
  recoveryCodesAreLow,
  recoveryLeftText,
} from "../src/lib/second-factor";

describe("the second-factor screens' small rules", () => {
  it("shows the secret in groups of four, whatever spacing it came with", () => {
    expect(groupSecret("ABCDEFGHIJKLMNOP")).toBe("ABCD EFGH IJKL MNOP");
    expect(groupSecret("ABCD EFGH IJ")).toBe("ABCD EFGH IJ");
    expect(groupSecret("ABCDEFG")).toBe("ABCD EFG");
    expect(groupSecret("")).toBe("");
  });

  it("asks for new recovery codes when two or fewer are left", () => {
    expect(LOW_RECOVERY_CODES).toBe(2);
    expect(recoveryCodesAreLow(10)).toBe(false);
    expect(recoveryCodesAreLow(3)).toBe(false);
    expect(recoveryCodesAreLow(2)).toBe(true);
    expect(recoveryCodesAreLow(0)).toBe(true);
  });

  it("says how many are left in plain words", () => {
    expect(recoveryLeftText(0)).toBe("You have no recovery codes left.");
    expect(recoveryLeftText(1)).toBe("You have 1 recovery code left.");
    expect(recoveryLeftText(9)).toBe("You have 9 recovery codes left.");
  });

  it("writes the codes one per line for copying", () => {
    expect(codesAsText(["aaaa-bbbb", "cccc-dddd"])).toBe("aaaa-bbbb\ncccc-dddd\n");
  });

  it("names the two places the flow moves between", () => {
    expect(SECOND_FACTOR_PAGE).toBe("/second-factor");
    expect(AFTER_SIGN_IN).toBe("/");
  });
});
