import { describe, expect, it } from "vitest";

import { securityHeaders } from "../src/lib/security-headers";

const value = (key: string) => securityHeaders.find((h) => h.key === key)?.value;

describe("security headers", () => {
  it("forbid framing by another site, in old and new browsers", () => {
    expect(value("X-Frame-Options")).toBe("DENY");
    expect(value("Content-Security-Policy")).toBe("frame-ancestors 'none'");
  });

  it("stop type guessing and keep full addresses from leaving the site", () => {
    expect(value("X-Content-Type-Options")).toBe("nosniff");
    expect(value("Referrer-Policy")).toBe("strict-origin-when-cross-origin");
  });

  it("turn off browser features the app never uses", () => {
    expect(value("Permissions-Policy")).toContain("camera=()");
    expect(value("Permissions-Policy")).toContain("microphone=()");
  });

  it("leave the always-https rule to the https proxy (it must not be sent over plain http)", () => {
    expect(value("Strict-Transport-Security")).toBeUndefined();
  });

  it("has each header once", () => {
    const keys = securityHeaders.map((h) => h.key);
    expect(new Set(keys).size).toBe(keys.length);
  });
});
