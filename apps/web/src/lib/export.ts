import type { ErrorResponse } from "@qbank/api-client";

/** Why an export wrote nothing: the reasons the API listed, or null if it gave none. */
export function refusalText(error: ErrorResponse | undefined): string | null {
  const problems = error?.error.details?.problems;
  if (!Array.isArray(problems)) return null;
  return problems
    .map((p) => p as { code?: string; reason?: string })
    .map((p) => `${p.code}: ${p.reason}`)
    .join(" ");
}
