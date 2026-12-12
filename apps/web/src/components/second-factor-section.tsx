"use client";

import { useCallback, useEffect, useState } from "react";

import type { components } from "@qbank/api-client";

import { ConfirmPanel } from "@/components/confirm-panel";
import { RecoveryCodes } from "@/components/recovery-codes";
import { api, errorMessage } from "@/lib/api";
import { recoveryLeftText } from "@/lib/second-factor";

type Status = components["schemas"]["SecondFactorStatus"];

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const BUTTON = "rounded-md border border-zinc-300 px-3 py-1 text-sm dark:border-zinc-700";

/**
 * A platform admin's second factor on the Profile page (B-12): that it is on, how many recovery
 * codes are left, and a way to make a new set. The server checks that this session has passed the
 * second factor; this only shows the result.
 */
export function SecondFactorSection() {
  const [status, setStatus] = useState<Status | null>(null);
  const [failed, setFailed] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [codes, setCodes] = useState<string[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data } = await api().GET("/api/v1/auth/2fa");
      if (data) {
        setStatus(data);
        setFailed(false);
        return;
      }
    } catch {
      // fall through
    }
    setFailed(true);
  }, []);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function makeNew() {
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: problem,
        response,
      } = await api().POST("/api/v1/auth/2fa/recovery-codes");
      if (data) {
        setCodes(data.recovery_codes);
        setConfirming(false);
        return;
      }
      setError(errorMessage(problem, response.status));
    } catch {
      setError("Cannot reach the server. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label="Two-factor sign-in" className="mt-8 max-w-2xl">
      <h2 className="mb-3 font-medium">Two-factor sign-in</h2>
      {failed && (
        <div className="space-y-3">
          <p role="alert" className={ALERT}>
            Could not load your two-factor status.
          </p>
          <button type="button" className={BUTTON} onClick={() => void load()}>
            Try again
          </button>
        </div>
      )}
      {!status && !failed && <p className="text-sm text-zinc-500">Loading…</p>}
      {status && (
        <div className="rounded-lg border border-zinc-200 p-4 dark:border-zinc-800">
          <span className="font-medium">Authenticator app</span>
          <p className="mt-1 text-sm text-zinc-600 dark:text-zinc-400">
            {status.enrolled ? "Set up." : "Not set up."}{" "}
            {recoveryLeftText(status.recovery_remaining)}
          </p>
          {codes ? (
            <RecoveryCodes
              title="Your new recovery codes"
              codes={codes}
              onDone={() => {
                setCodes(null);
                void load();
              }}
            />
          ) : confirming ? (
            <ConfirmPanel
              question="Make new recovery codes?"
              detail="The old codes stop working at once. The new ones are shown only once."
              confirmLabel="Make new codes"
              busy={busy}
              onConfirm={() => void makeNew()}
              onCancel={() => setConfirming(false)}
            />
          ) : (
            status.enrolled && (
              <button
                type="button"
                className={`mt-3 ${BUTTON}`}
                onClick={() => setConfirming(true)}
              >
                Make new recovery codes
              </button>
            )
          )}
          {error && (
            <p role="alert" className={`mt-3 ${ALERT}`}>
              {error}
            </p>
          )}
        </div>
      )}
    </section>
  );
}
