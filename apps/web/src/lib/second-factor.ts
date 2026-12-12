// Small rules for the platform admin's second-factor screens (B-12). Whether a code is right is
// the server's decision; this file only words things and decides what to show next.

/** The secret in groups of four, easier to read aloud and type into an authenticator app. */
export function groupSecret(secret: string): string {
  return secret.replace(/\s+/g, "").replace(/(.{4})(?=.)/g, "$1 ");
}

/** When the screen asks for a new set of recovery codes: two or fewer are left. */
export const LOW_RECOVERY_CODES = 2;

export function recoveryCodesAreLow(remaining: number): boolean {
  return remaining <= LOW_RECOVERY_CODES;
}

export function recoveryLeftText(remaining: number): string {
  if (remaining <= 0) return "You have no recovery codes left.";
  return remaining === 1
    ? "You have 1 recovery code left."
    : `You have ${remaining} recovery codes left.`;
}

/** Recovery codes as one block of text, one per line, for copying or saving. */
export function codesAsText(codes: string[]): string {
  return codes.join("\n") + "\n";
}

/** Where the person goes once the second factor has been passed. */
export const AFTER_SIGN_IN = "/";

/** The page that asks for the second factor. */
export const SECOND_FACTOR_PAGE = "/second-factor";
