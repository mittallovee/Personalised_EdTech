# ADR-0027: Platform admins sign in with a second factor (TOTP), recovered by one-time codes or an operator command
- Status: **Accepted** (owner approved the M8 design note, 2026-12-01) · Date: 2026-12-01 · Requirement B-12 · Extends [ADR-0015](./0015-account-links-and-login-methods.md)

## Context
A platform admin can act inside any coaching (A-06), so a stolen password or a hijacked Google account would expose every
coaching's question bank. Today they sign in with a password, Google, or a one-time link, and nothing more. Platform
admins are few (today probably one person, the owner), there is no SMS vendor yet (B-03 is M13), and a second person to
reset a lost factor may not exist.

## Decision
- **Second factor: TOTP**, the 6-digit code from an authenticator app (RFC 6238: HMAC-SHA1, 30-second steps, 6 digits, one step of
  clock drift accepted either side). It needs no vendor, no cost and no phone number. The code is written with the Python
  standard library (about 30 lines) and tested against the RFC's published vectors, so a person can read and own it.
- **Who:** platform admins only. Coaching users keep password or Google. (The tables are not limited to platform admins by design, but the
  database functions refuse a user without a platform role until a later decision widens it.)
- **Every path:** the check sits at the one place all sign-in paths pass (`start_session`: password, Google, activation or reset link). A
  platform admin's new session starts **unverified** (`sessions.second_factor_at` is NULL) and the normal `require_principal` refuses it;
  only the enrolment, verification and sign-out endpoints accept it (default deny: a new endpoint is closed to a half-signed-in admin unless deliberately opened).
- **The secret** is sealed with the existing `secretbox` (AES-256-GCM, the master key from the environment, bound to the user id) and kept in
  `user_second_factors`. **Recovery codes** (10, 16 characters each, about 79 bits) are shown once and kept only as SHA-256 hashes. Both tables follow
  `password_credentials`: row-level security on, **no privileges for the runtime role**; the application reaches them only through narrow
  `auth_second_factor_*` functions owned by the migration role.
- **Replay:** each accepted 30-second step is stored and a step at or before it is refused, so a code observed once cannot be used again.
- **Only the database marks a session verified.** The runtime role's INSERT and UPDATE rights on `sessions` become column-by-column and leave out
  `second_factor_at`; it is set only inside `auth_second_factor_confirm`, `auth_second_factor_accept` and `auth_recovery_code_use`, after the code was checked.
- **Lockout:** five wrong codes lock the verification for that account for 15 minutes (counted in the database, committed before the error is returned,
  as for passwords).
- **Recovery, in this order:** (1) a recovery code, once each; (2) the **operator command** `qbank reset-platform-2fa --email ...`, run as the table owner like
  `create-platform-admin`, which removes the factor and the recovery codes, ends all of that person's sessions, writes an audit event, and forces enrolment at the next
  sign-in. Another platform admin resetting it from the app is **not** built until a second platform admin exists.
- **First sign-in forces enrolment**, so deploying this does not lock the owner out as long as an authenticator app is at hand.
- **No "remember this device".** Sessions already idle out after 12 hours and end after 7 days (B-11).

## Consequences
- A leaked password, a hijacked Google account or a stolen activation link is no longer enough to act as a platform admin.
- The owner needs an authenticator app, and must keep the recovery codes outside the app (a password manager or paper). Losing both phone and codes
  means running the operator command on the server, which needs the owner's access to the server (Session Manager), as for the other server commands.
- The master key (`AI_KEYS_MASTER_KEY`) now protects one more kind of secret. If it is not set, **enrolment is refused with a clear message** and, because a
  platform admin cannot then complete sign-in, the deployment must have it set before this release (the demo notes say so). Rotating it works as for AI keys
  (previous keys stay readable).
- **Until a platform admin enrols, their account is exactly as protected as before** (whoever signs in first with the password can enrol). That is why the owner enrols in the same minute the release is deployed, and why a newly created platform admin should sign in and enrol at once.
- Time: the server's clock must be right (it is on AWS and in Docker); the one-step window absorbs small drift.

## Alternatives considered
- **SMS or e-mail codes:** need a vendor or a mail channel that does not exist yet (B-03 is M13, and the spec forbids notification e-mails); SMS is the weaker factor.
- **WebAuthn passkeys / hardware keys:** stronger and phishing-resistant, but a much larger build and a browser-compatibility surface for one or two users. A good
  later addition on top of this; it would add a second kind of factor to the same session flag.
- **A third-party library for TOTP (for example `pyotp`):** one more dependency for 30 lines of standard-library code that the RFC vectors fully test.
- **Enforcing in the web app only:** the web is not a security boundary; the API must refuse.
- **Letting the application set `second_factor_at` directly:** simpler, but a bug or injection in any route could then mark a session verified. Doing it
  inside the database functions that have just checked a code makes that impossible from the runtime role.
