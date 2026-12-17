"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import type { components } from "@qbank/api-client";

import { api, errorMessage } from "@/lib/api";
import { RecoveryCodes } from "@/components/recovery-codes";
import {
  AFTER_SIGN_IN,
  groupSecret,
  recoveryCodesAreLow,
  recoveryLeftText,
} from "@/lib/second-factor";

type Enrolment = components["schemas"]["EnrolmentStart"];

const ALERT =
  "rounded-md bg-red-50 px-3 py-2 text-sm text-red-700 dark:bg-red-950 dark:text-red-300";
const FIELD =
  "w-full rounded-md border border-zinc-300 px-3 py-2 font-normal dark:border-zinc-700 dark:bg-zinc-950";
const PRIMARY =
  "w-full rounded-md bg-zinc-900 px-3 py-2 text-sm font-medium text-white disabled:opacity-60 dark:bg-zinc-100 dark:text-zinc-900";
const LINK = "text-sm underline underline-offset-2";
const NETWORK = "Cannot reach the server. Check your connection and try again.";

type Step =
  | { kind: "loading" }
  | { kind: "failed"; message: string }
  | { kind: "start" } // not set up yet: explain, then make the secret
  | { kind: "scan"; enrolment: Enrolment } // QR code and the first code
  | { kind: "codes"; codes: string[]; title: string } // the recovery codes, shown once
  | { kind: "code" } // sign in with the 6 digits
  | { kind: "recovery" } // sign in with a recovery code
  | { kind: "low"; remaining: number }; // signed in, but few recovery codes are left

/**
 * The second step of signing in for a platform admin (B-12, ADR-0027): set up an authenticator
 * app the first time, then enter its 6-digit code every time. The server decides everything;
 * until it says the session is verified, no other page works (`useMe` sends people here).
 */
export default function SecondFactorPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>({ kind: "loading" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const who = await api().GET("/api/v1/me");
      if (who.response.status === 401) return; // the client sends the person to sign in
      if (!who.data) {
        setStep({ kind: "failed", message: "The server could not load your account right now." });
        return;
      }
      if (who.data.second_factor !== "PENDING") {
        router.replace(AFTER_SIGN_IN);
        return;
      }
      const status = await api().GET("/api/v1/auth/2fa");
      if (!status.data) {
        setStep({ kind: "failed", message: "The server could not load your account right now." });
        return;
      }
      setStep(status.data.enrolled ? { kind: "code" } : { kind: "start" });
    } catch {
      setStep({ kind: "failed", message: NETWORK });
    }
  }, [router]);

  useEffect(() => {
    // `load` sets state only after the network call returns, never during this effect.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function signOut() {
    try {
      const { response } = await api().POST("/api/v1/auth/logout");
      if (response.ok || response.status === 401) {
        router.replace("/login");
        return;
      }
    } catch {
      // fall through
    }
    setError("Could not sign out. You are still signed in; please try again.");
  }

  async function startSetUp() {
    setBusy(true);
    setError(null);
    try {
      const { data, error: problem, response } = await api().POST("/api/v1/auth/2fa/enrol");
      if (data) {
        setStep({ kind: "scan", enrolment: data });
        return;
      }
      setError(errorMessage(problem, response.status));
    } catch {
      setError(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function confirm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const code = String(new FormData(event.currentTarget).get("code"));
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: problem,
        response,
      } = await api().POST("/api/v1/auth/2fa/confirm", {
        body: { code },
      });
      if (data) {
        setStep({ kind: "codes", codes: data.recovery_codes, title: "Save your recovery codes" });
        return;
      }
      setError(errorMessage(problem, response.status));
    } catch {
      setError(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function verify(event: FormEvent<HTMLFormElement>, recovery: boolean) {
    event.preventDefault();
    const value = String(new FormData(event.currentTarget).get("code"));
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: problem,
        response,
      } = await api().POST("/api/v1/auth/2fa/verify", {
        body: recovery ? { recovery_code: value } : { code: value },
      });
      if (data) {
        if (recovery && recoveryCodesAreLow(data.recovery_remaining)) {
          setStep({ kind: "low", remaining: data.recovery_remaining });
        } else {
          router.replace(AFTER_SIGN_IN);
        }
        return;
      }
      setError(errorMessage(problem, response.status));
    } catch {
      setError(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  async function makeNewCodes() {
    setBusy(true);
    setError(null);
    try {
      const {
        data,
        error: problem,
        response,
      } = await api().POST("/api/v1/auth/2fa/recovery-codes");
      if (data) {
        setStep({ kind: "codes", codes: data.recovery_codes, title: "Your new recovery codes" });
        return;
      }
      setError(errorMessage(problem, response.status));
    } catch {
      setError(NETWORK);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-zinc-50 px-4 py-8 dark:bg-zinc-950">
      <div className="w-full max-w-md space-y-5 rounded-xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
        <div>
          <h1 className="text-xl font-semibold">Second step</h1>
          <p className="text-sm text-zinc-500">
            Platform admins confirm their sign-in with a code.
          </p>
        </div>

        {step.kind === "loading" && <p role="status">Loading…</p>}

        {step.kind === "failed" && (
          <>
            <p role="alert" className={ALERT}>
              {step.message}
            </p>
            <button type="button" className={PRIMARY} onClick={() => void load()}>
              Try again
            </button>
          </>
        )}

        {step.kind === "start" && (
          <section aria-label="Set up the authenticator app" className="space-y-3 text-sm">
            <p>
              Set up an authenticator app on your phone (for example Google Authenticator, Authy or
              1Password). You will scan a picture once, then enter the 6-digit code the app shows.
            </p>
            <button
              type="button"
              className={PRIMARY}
              disabled={busy}
              onClick={() => void startSetUp()}
            >
              {busy ? "Preparing…" : "Set up the authenticator app"}
            </button>
          </section>
        )}

        {step.kind === "scan" && (
          <section aria-label="Scan the code" className="space-y-4 text-sm">
            <ol className="list-decimal space-y-1 pl-5">
              <li>Open your authenticator app and add an account.</li>
              <li>Scan this picture, or type the secret below into the app.</li>
              <li>Enter the 6-digit code the app shows.</li>
            </ol>
            {/* eslint-disable-next-line @next/next/no-img-element -- a small picture sent by our own API as data */}
            <img
              src={`data:image/png;base64,${step.enrolment.qr_png_base64}`}
              alt="QR code for the authenticator app"
              width={190}
              height={190}
              className="mx-auto rounded-md border border-zinc-200 bg-white p-1"
            />
            <p>
              <span className="block font-medium">Secret, if you cannot scan</span>
              <code aria-label="Secret" className="break-all text-base tracking-wide">
                {groupSecret(step.enrolment.secret)}
              </code>
            </p>
            <form onSubmit={confirm} className="space-y-3">
              <label className="block space-y-1 font-medium">
                <span>6-digit code</span>
                <input
                  name="code"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  pattern="[0-9 ]*"
                  required
                  className={FIELD}
                />
              </label>
              {error && (
                <p role="alert" className={ALERT}>
                  {error}
                </p>
              )}
              <button type="submit" className={PRIMARY} disabled={busy}>
                {busy ? "Checking…" : "Confirm and continue"}
              </button>
            </form>
          </section>
        )}

        {step.kind === "codes" && (
          <RecoveryCodes
            title={step.title}
            codes={step.codes}
            onDone={() => router.replace(AFTER_SIGN_IN)}
          />
        )}

        {step.kind === "code" && (
          <form onSubmit={(event) => void verify(event, false)} className="space-y-3 text-sm">
            <label className="block space-y-1 font-medium">
              <span>6-digit code from your authenticator app</span>
              <input
                name="code"
                inputMode="numeric"
                autoComplete="one-time-code"
                pattern="[0-9 ]*"
                required
                autoFocus
                className={FIELD}
              />
            </label>
            {error && (
              <p role="alert" className={ALERT}>
                {error}
              </p>
            )}
            <button type="submit" className={PRIMARY} disabled={busy}>
              {busy ? "Checking…" : "Continue"}
            </button>
            <button
              type="button"
              className={LINK}
              onClick={() => {
                setError(null);
                setStep({ kind: "recovery" });
              }}
            >
              Use a recovery code instead
            </button>
          </form>
        )}

        {step.kind === "recovery" && (
          <form onSubmit={(event) => void verify(event, true)} className="space-y-3 text-sm">
            <label className="block space-y-1 font-medium">
              <span>Recovery code</span>
              <input
                name="code"
                autoComplete="off"
                spellCheck={false}
                required
                autoFocus
                placeholder="abcd-efgh-jkmn-pqrs"
                className={FIELD}
              />
            </label>
            <p className="text-zinc-500">Each recovery code works once.</p>
            {error && (
              <p role="alert" className={ALERT}>
                {error}
              </p>
            )}
            <button type="submit" className={PRIMARY} disabled={busy}>
              {busy ? "Checking…" : "Continue"}
            </button>
            <button
              type="button"
              className={LINK}
              onClick={() => {
                setError(null);
                setStep({ kind: "code" });
              }}
            >
              Use the 6-digit code instead
            </button>
          </form>
        )}

        {step.kind === "low" && (
          <section aria-label="Few recovery codes left" className="space-y-3 text-sm">
            <p role="status">
              {recoveryLeftText(step.remaining)} Make a new set now, so you are never locked out.
            </p>
            {error && (
              <p role="alert" className={ALERT}>
                {error}
              </p>
            )}
            <button
              type="button"
              className={PRIMARY}
              disabled={busy}
              onClick={() => void makeNewCodes()}
            >
              {busy ? "Making…" : "Make new recovery codes"}
            </button>
            <button type="button" className={LINK} onClick={() => router.replace(AFTER_SIGN_IN)}>
              Not now
            </button>
          </section>
        )}

        {step.kind !== "loading" && error && step.kind === "start" && (
          <p role="alert" className={ALERT}>
            {error}
          </p>
        )}

        <div className="border-t border-zinc-200 pt-3 dark:border-zinc-800">
          <button type="button" className={LINK} onClick={() => void signOut()}>
            Sign out
          </button>
        </div>
      </div>
    </main>
  );
}
