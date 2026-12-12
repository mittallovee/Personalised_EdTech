# M8 Design Note: Trust & volume basics

> Status: **Approved by the owner on 2026-12-01, with all the recommendations (M8-D1 to M8-D6). 8a is built (cloud session); the rest is not yet.** First milestone of Phase 2
> ([Phase 2 plan](./phase-2-plan.md), decisions D1 to D10 accepted by the owner on 2026-12-01).
> **Two Claude sessions build M8 at the same time (owner's split, 2026-12-01):** the local session builds **8d to 8g**
> (E-03 and D-17, migration 0048); the cloud session builds **8a to 8c** (B-12, ADR-0027, migration 0049) and **8h to 8i**
> (H-16, migration 0050), then 8j. Each keeps to its own migration number and files; check the other's open PRs before
> touching shared files (`questions` workflow, `ai`, `auth`).
> Requirements: **E-03** (reviewer must differ from author), **D-17** (bulk edit, bulk submit, bulk
> grant-respecting actions), **B-12** (two-factor sign-in for platform admins), **H-16** (AI quality dashboard)
> · ADRs 0005, 0006, 0009, 0015, 0019, 0020, 0023 · **new ADR-0027 (to be written in 8a): platform-admin
> two-factor sign-in and recovery**
> Not in M8: bulk QC, approve or publish (decision M8-D3); a second platform admin resetting the first's two-factor
> from the app; two-factor for coaching users; OTP by phone (M13, B-03); dashboards for extraction beyond what
> candidates already record (M8-D6).
>
> Terms: **TOTP** is the 6-digit code an authenticator app (Google Authenticator, Authy, 1Password) shows and changes
> every 30 seconds (standard RFC 6238). A **recovery code** is a one-time code you keep offline for the day the phone is lost.
> A **dry run** shows what an action would do without doing it. **Idempotency key**: a unique string sent with a request so
> a retry cannot do the action twice. Numbers marked "my proposal" are choices you may change.

## 1. Goal

Four small, independent improvements that need no outside vendor and make the platform safer and quicker to use with
a large bank:

1. A coaching can require that **the person who sent a question for review is not the person who passes or approves it**.
2. Faculty and admins can **act on many questions at once**: set labels, send for review, archive, restore.
3. Platform admins (the most powerful accounts: they can act inside any coaching) **cannot sign in with a password alone**.
4. Admins can see **whether the AI is actually helping**: how often its output is used, kept, or corrected, by operation,
   model and prompt version.

## 2. What you will be able to do at the end of M8

1. **Admin → Review settings:** switch on "Reviewer must differ from author" (off by default). From then on the server
   refuses QC and approval by the person who submitted that version. The review queue and the question screen say why a button is missing.
2. **Questions list:** tick up to 100 questions; choose **Set labels**, **Send for review**, **Archive** or **Restore**.
   You first see a preview ("78 will change, 22 skipped because ...") and then the result per question.
3. **Platform admins:** the first sign-in after M8 asks to set up an authenticator app and shows 10 recovery codes once;
   every later sign-in (password, Google or activation link) also asks for the 6-digit code before anything else works.
   An operator command resets it if the phone and the codes are lost.
4. **Admin → AI quality:** a table for the last 30, 90 days or a chosen range: runs, success rate, "applied" rate,
   "kept as is" rate, typical cost and time, per operation, model and prompt version, with a warning when there are too few runs to mean anything.

## 3. Decisions for you (change them by editing this note)

| # | Question | Recommendation | Why it matters |
|---|---|---|---|
| **M8-D1** | **E-03: who is "the author", and which steps are barred?** | The author is **the person who submitted that version** (the same person we already notify when a question is returned). With the setting on, that person cannot take **QC** or **approve** on that version. They may still withdraw it, and may publish only if someone else did QC and approval | The question's creator and the submitter can differ (a correction, an upload accepted by someone else). "Submitted" is the person whose work is being checked |
| **M8-D2** | **E-03: a small coaching can lock itself.** With the setting on and one person holding QC and approve rights, nothing could ever be published | **Refuse to switch it on** unless at least two active people can QC and at least two can approve (Owner and admins count); if people are removed later, the review queue shows a plain warning and the Owner can switch it off | A setting that silently stops all publishing is worse than no setting |
| **M8-D3** | **D-17: which bulk actions?** | **Set labels, submit, archive, restore.** **Not** QC, approve or publish in bulk | Review exists so a person looks at each question; bulk approval invites rubber-stamping. We can add it later if you ask |
| **M8-D4** | **D-17: published questions.** Labels are part of a version, and a published version never changes (ADR-0020) | Bulk label edit applies only to questions whose **working copy is editable** (drafts and returned ones); a published question is **skipped with the reason** "start a correction first". Bulk "start correction" is not in M8 | Keeps the immutability rule; bulk correction is a later, separate decision |
| **M8-D5** | **B-12: how strict?** | Every platform-admin sign-in needs the second factor, **on every path** (password, Google, activation link); no "remember this device"; **first sign-in forces enrolment**; recovery by 10 one-time codes; if everything is lost, an **operator command** on the server resets it (you run it, as you do the other server commands). Another admin resetting it from the app comes only when there is a second platform admin | You are probably the only platform admin today, so recovery must not depend on a second person. Be ready with an authenticator app **before** the first sign-in after M8 is deployed |
| **M8-D6** | **H-16: what counts as "accepted" and "corrected"?** | Two different measures, because AI actions differ: **applied** (a person clicked *apply*: solve, verify correction, translate) and **kept as is** (for the fields AI wrote, the share still unchanged in the revision that was first sent for review). Tagging writes its fields at once, so only "kept as is" means anything for it. Extraction (candidates accepted, edited, rejected) is added **only if** the candidate records already tell edited from unedited; otherwise it is a follow-up. Visible to Owner and admins only; shows counts, never other people's text; a row with fewer than 20 runs is labelled "too few to judge" | A "100% accepted" figure for tagging would be meaningless; the honest signal is what survives human editing |

## 4. Modules and where the risk sits

| Piece | Where | Risk |
|---|---|---|
| E-03 rule | `modules/questions/domain/workflow_access.py` (the one place step rights live) plus a small settings table in `organizations` or `review` (I will put it where `public.py` rules allow) | A rule only in the web would be bypassable; it lives in the step check, so every path (single, bulk, future bulk) obeys it |
| Bulk | new `modules/questions/bulk.py` and routes under `/api/v1/questions/bulk/...` | Must call **the same service functions** as the single actions (grants, locks, findings, audit), never a shortcut. A test runs both paths and compares |
| 2FA | `modules/identity` (new `second_factor.py`) and `core/auth.py` | The funnel is `start_session`, which password login, Google sign-in and activation all use, so one change covers all three |
| H-16 | `modules/ai/quality.py`, routes under `/api/v1/ai/quality` | Reads only the coaching's own runs (RLS). The "kept as is" comparison reads question revisions, so the query is bounded (see §7) |

**Migration order since the two branches were joined (2026-12-12):** 0047, 0048, 0059, 0060, 0061, then 0049 to 0058. `0049`'s `down_revision` is `"0061"`; this replaces the `"0048"` mentioned elsewhere in this note.

## 5. Data (migrations 0048 to 0050; the safety linter (squawk) checks every one of them, since its baseline is 0047)

| Migration | Table or change | Holds | Security |
|---|---|---|---|
| 0048 | `review_settings` | One row per coaching: `reviewer_must_differ boolean`, `revision`, `updated_by`, `updated_at` | `organization_id`, forced RLS, composite tenant key, tenant-isolation test picks it up |
| 0049 | `user_second_factors`, `user_recovery_codes`; `sessions.second_factor_at timestamptz` (**built in 8a**) | The sealed TOTP secret (ciphertext, nonce, key id via the existing `secretbox`), when it was confirmed, the last time-step used (so a code cannot be used twice); recovery code **hashes** with used-at | Not coaching-owned, so like `password_credentials`: **the runtime role has no privileges**; access only through narrow `auth_*` SECURITY DEFINER functions (begin, confirm, check-and-burn a time-step, use a recovery code). A bug in the app cannot list secrets |
| 0050 | index on `ai_runs (organization_id, operation, started_at)` | Makes the dashboard query cheap | squawk: concurrent index creation, as in earlier migrations |

No bulk table: a bulk action is many ordinary single actions in one request, each with its own audit event, plus one summary event.

## 6. How each piece works

### 6.1 E-03 reviewer must differ

- `GET/PUT /api/v1/review/settings` (Owner and admins; `If-Match` like the answer-rules settings; audit event
  `REVIEW_SETTINGS_CHANGED`). Turning it on is refused (409 `REVIEW_SETTING_WOULD_BLOCK`) under M8-D2.
- In the step check: if the setting is on, the step is QC or approve, and the actor is the submitter of that version
  (read from the append-only `review_decisions` row of the latest SUBMIT), refuse with `403 REVIEWER_IS_AUTHOR`.
  The answer to the web is a code, not a sentence the web invents.
- The queue rows and the workflow bar show "You sent this in, so someone else must review it." The counts of "waiting for you" leave out
  your own submissions; nothing disappears from the queue for others.
- A platform admin acting in a coaching is subject to the same rule (they hold every right but are not exempt).

### 6.2 D-17 bulk

- `POST /api/v1/questions/bulk/{labels|submit|archive|restore}` with `{"items": [...]}` (1 to 100; more is 422), an
  `Idempotency-Key`, and `?dry_run=true`. Retried with the same key and body returns the first result.
- **Labels** take a *patch* (only the fields you set: class, subject, chapter, topic, subtopic, primary concept, difficulty,
  Bloom level, exam and source fields; secondary concepts as "add" or "replace") applied to each working copy **under a row lock**,
  so two people editing cannot lose each other's change. Each result is checked by the normal findings, because a chapter that does not belong
  to the subject is as wrong in bulk as one by one. Submit needs each item's `If-Match` (working-copy ETag) exactly like a single submit.
- **Each item runs in its own savepoint** (a sub-transaction): one failure never undoes the others. The answer lists per question:
  `OK`, `SKIPPED` (reason code, for example `PUBLISHED_START_CORRECTION`, `IN_REVIEW`, `HAS_ERRORS`) or `FAILED`
  (permission, changed since you looked). The preview and the real run use the same code path, the preview just rolls back.
- Permissions are those of the single action, resolved on the server per item (my own drafts, edit-others grant, admin role). Nothing
  trusts the client about who may do what (AGENTS.md).
- Audit: one event per item (same as single) plus one `BULK_ACTION` summary (who, action, counts, key).

### 6.3 B-12 two-factor for platform admins

- **Enrolment:** `POST /auth/2fa/enrol` creates a secret and returns the `otpauth://` link and a QR picture (drawn on the server with a small
  pure-Python QR library, `segno`, returned as an image rather than markup) and the secret in text for manual entry. `POST /auth/2fa/confirm` takes the first code, switches it on, and
  returns the 10 recovery codes **once**; only their hashes are stored.
- **Sign-in:** the code is the standard RFC 6238 (30 s step, 6 digits, accepting one step either side). It is written with Python's standard
  library in about 30 lines and **tested against the RFC's published vectors**, so a person can read and own it.
  Each accepted time-step is burned in the database, so the same code cannot be replayed.
- **The gate (default deny):** `start_session` creates a session for a platform admin with `second_factor_at = NULL`. The normal
  `require_principal` **refuses** such a session (`403 SECOND_FACTOR_REQUIRED`); only three endpoints (`/me`, `/auth/2fa/*`, `/auth/logout`) use a
  separate dependency that accepts it. A new endpoint is therefore closed to a half-signed-in admin unless someone deliberately opens it.
  Acting-as-coaching, and anything else a platform admin can do, needs the verified session.
- **Abuse:** 5 wrong codes in a row lock the verify step for that account for 15 minutes (counted in the database like the password lockout, and committed before the error is returned), logged as a
  security event with the client address as `login_failed` does (ADR-0019); failures and successes are metrics.
- **Recovery code** works once, in place of the 6-digit code, is audited, and shows how many remain; when 2 or fewer remain the screen asks to make new ones.
- **Operator reset:** `qbank reset-platform-2fa --email ...`, run as the table owner like `create-platform-admin`; audited
  (`PLATFORM_2FA_RESET`), ends all that person's sessions, and enrolment is forced again at next sign-in.
- Not changed: coaching users (faculty, admins, owners) keep password or Google; their 2FA is not in Phase 2.

### 6.4 H-16 AI quality dashboard

`GET /api/v1/ai/quality?from=&to=&operation=` (Owner and admins) returns rows grouped by **operation × model × prompt (version)**:

| Column | Meaning |
|---|---|
| Runs | Real runs only: test runs, cancelled runs and runs that never finished are excluded and counted separately |
| Success rate | Succeeded ÷ (succeeded + failed) |
| Applied rate | For operations where a person must click apply: applied ÷ runs that offered a change |
| Kept as is | Of the fields the AI wrote, the share unchanged in the revision first sent for review (read from the run's stored `output` and `before`, compared with the frozen revision) |
| Cost and time | Median cost (from the ledger, in rupees as elsewhere) and median time (from the attempts) |
| Too few | Shown instead of a rate when a row has fewer than 20 runs |

- Computed on read, **bounded** (a date range of at most 180 days and at most 5,000 runs per request, with a "narrow the range" message), so
  there is no new background job. If the load test on the server says it is slow, the fix is a nightly summary table, not a bigger request.
- Back-fills for free: the runs and revisions already exist, so the first view shows history from M5 onward.
- The dashboard shows counts and ratios, never question text.

## 7. Who may do what

| Action | Faculty | Admin / Owner | Platform admin |
|---|---|---|---|
| Change review settings (E-03) | No | Yes | Acting, with verified 2FA |
| QC or approve (with E-03 on) | Yes if granted **and** not the submitter | Same | Same |
| Bulk labels, submit, archive, restore | On what they may do singly | On what they may do singly | Acting, with verified 2FA |
| AI quality dashboard | No | Yes | Acting, with verified 2FA |
| Enrol, verify, use recovery codes | n/a | n/a | Yes (own account) |

Everything is resolved on the server on every request; a removed member loses access at once (B-10).

## 8. Web

- **Admin → Review settings** (one switch, the M8-D2 warning, history of changes).
- **Questions list:** row checkboxes (new: the bank list has only filter checkboxes today, so selection state is built here), a bar with the four actions and the count,
  a confirm panel (`confirm-panel.tsx`) showing the dry-run result, then the per-question result with links; keyboard operable.
- **Login:** after the password (or Google) step, a code screen for platform admins; **Enrol** screen with QR, text secret, and the
  recovery codes with "I saved them" required before continuing.
- **Admin → AI quality:** one table, range picker, operation filter, plain-language column help, "too few to judge" labels; no charts needed
  for M8 (a table is accessible and enough).
- No rules live in the web; it shows what the API returns (AGENTS.md).

## 9. Tests that prove M8 (continuing the T-numbers: M6 ended at T64)

| # | Test | Type |
|---|---|---|
| T65 | **TOTP code:** the RFC 6238 test vectors, ±1 step window, a code cannot be used twice, secret never in logs or responses after enrolment | unit |
| T66 | **Gate:** a platform admin signed in by password, by Google and by activation link gets `SECOND_FACTOR_REQUIRED` on **every** route except the three allowed (the test walks the whole OpenAPI route list); coaching users are unaffected | integration |
| T67 | **2FA lifecycle:** enrol, confirm, sign in, wrong codes lock, recovery code works once, operator reset forces re-enrolment and ends sessions; the runtime role cannot read the secret tables | integration |
| T68 | **E-03:** with the setting on, submitter cannot QC or approve (single path), another person can; off by default; switching it on is refused when fewer than two can review; a platform admin acting is also bound | integration |
| T69 | **Tenant isolation** covers `review_settings`; 2FA tables are checked by the "runtime role has no privileges" test like the password tables | integration |
| T70 | **Bulk equivalence:** each bulk action gives the same result and the same audit events as the same action done one by one, for permitted, forbidden, published, in-review, stale and erroring questions | integration |
| T71 | **Bulk behaviour:** over 100 items refused; dry run changes nothing; one failure leaves others done; idempotent retry; two people editing the same question lose neither change; a chapter outside the subject is rejected | integration |
| T72 | **H-16 numbers:** a fixed set of runs and revisions gives exactly the expected applied and kept rates, excludes test and cancelled runs, hides rows under 20 runs, and never leaks another coaching's runs | integration |
| T73 | **Web units:** bulk confirm and result panel, code screen, enrol screen with codes, dashboard table | unit |
| T74 | **Browser journey:** (a) admin turns on the setting, a second person reviews a question the first submitted and the first is refused; (b) select 5 questions, preview, bulk submit; (c) platform admin enrols with a test authenticator code, signs out, signs in with code | e2e |

**What cannot be tested in CI:** that your phone's authenticator app accepts the QR code (you will check once on the real
site), and whether the AI quality numbers look useful on your real data (they read your actual runs after M5).

## 10. Hardening items due with M8

- Security checklist gains a platform-admin 2FA item (it has none today); the operator reset command is documented in the runbook.
- Metrics: 2FA success and failure, lockouts, bulk action counts and durations, dashboard query time.
- Docs: README feature list, API docs generated, demo notes `docs/operations/m8-demo.md`, handoff note.
- The deploy order is written in the demo notes: have the authenticator app ready, deploy, sign in, enrol, store recovery codes offline.

## 11. Work plan (pull requests, each under about 400 changed lines of code)

| PR | What | Tests |
|---|---|---|
| 8a ✅ | ADR-0027; TOTP code with RFC vectors; migration 0049 and the `auth_*` functions; secrets sealed with `secretbox` | T65, part of T69 |
| 8b ✅ | The gate: pending sessions, `SECOND_FACTOR_REQUIRED`, enrol, confirm, verify, recovery codes, lockout, operator reset command | T66, T67 |
| 8c ✅ | Web: code screen, enrol screen with QR and recovery codes | T73 (part) |
| 8d | E-03: migration 0048, settings API, step rule, queue and workflow-bar messages, web switch | T68, T69 |
| 8e | Bulk core: routes, per-item savepoints, dry run, idempotency; submit, archive, restore | T70, T71 |
| 8f | Bulk labels (patch under row lock, findings per item) | T70, T71 |
| 8g | Web: selection, bulk bar, preview and result panel | T73 (part) |
| 8h ✅ | H-16 backend: migration 0050, query, endpoint | T72 |
| 8i ✅ | Web: AI quality page | T73 (part) |
| 8j (part) | M8 demo notes ([m8-demo.md](../operations/m8-demo.md)), the browser journey T74c; the E-03 and D-17 parts of the demo and T74a, T74b follow with 8d to 8g | T74 |

Order: 8a to 8c (2FA) first because it protects the most powerful accounts and has the only deploy-time step; then 8d, 8e to 8g, 8h to 8i. They are independent, so any can be reordered.

### Where the build differs from the plan above (cloud session, 8a to 8c and 8h to 8i)

- **Migration numbers:** 2FA is **0049**, the AI-quality index **0050** (0048 is the local session's review settings). Until 0048
  is merged the 0049 migration's parent is 0047; whoever merges second changes its `down_revision`.
- **`Me.second_factor`** (`NOT_REQUIRED`, `PENDING`, `VERIFIED`) tells the web which step to show; `GET /auth/2fa` gives the rest.
- **The QR code** is returned as a PNG in base64 (`qr_png_base64`), drawn by the `segno` library (pure Python), and shown as an image.
- **The account name in the app** is the person's display name: the runtime role cannot read e-mail addresses.
- **Locks and limits:** the 5-wrong-codes lock is counted in the database (committed before the error, like passwords), and a per-address
  and per-account limit sits on top. A wrong recovery code also counts toward that lock, but a recovery code itself is never refused for it.
- **Key rotation:** `qbank rotate-ai-keys` reseals the second-factor secrets too; a secret that cannot be opened (the master key was
  changed) answers a clear 503 and the operator command fixes it.
- **Merging the two halves (tried in a throwaway merge on 2026-12-02, nothing pushed):** `feat/m8d2-review-barred` (8d to 8g so far) merges into this
  branch **without a text conflict** (`app-shell.tsx`, `openapi.json` and the generated client merge by themselves). The only thing to do by
  hand is the second migration's parent: Alembic reports two heads (0048 and 0050) until `0049_second_factor.py` has `down_revision = "0048"`.
  With that one line: a single head (0050), `make openapi-check` and the migration linter pass, and 173 backend tests (migrations, second factor,
  AI quality, tenant isolation, review queue, reviewer-must-differ, review steps, sign-in) and the web lint, typecheck and 231 unit tests pass.
- **Browser tests:** the shared test admin sets its authenticator up through the API and then uses recovery codes (kept in a file that is
  not committed); a second admin (`E2E_2FA_ADMIN_*`) is used by the test that sets it up on the screen.
- **AI quality:** the extraction rows are **not** included (candidate records do not tell edited from unedited, M8-D6); verify and translate
  have "applied" but no "kept as is".

## 12. What I need from you before 8a starts

1. **Approve this note** (or change it) and answer **M8-D1 to M8-D6**. "Accept the recommendations" is a valid answer.
2. **An authenticator app on your phone** before the 2FA release is deployed (any standard one works).
3. Nothing else: M8 needs no vendor, no account and no sample files.
