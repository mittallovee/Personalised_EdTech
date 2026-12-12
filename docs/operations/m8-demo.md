# M8 demo: check the second factor and the AI quality table yourself

M8 ("Trust & volume basics") is built by two Claude sessions. **This page covers the part built so far in the cloud
session: sign-in for platform admins with a second factor (B-12) and the AI quality table (H-16).** The other half
(E-03 "reviewer must differ", D-17 bulk actions, 8d to 8g) gets its own sections when it lands. Design:
[M8 design note](../architecture/m8-design-note.md) and [ADR-0027](../architecture/adr/0027-platform-admin-two-factor.md).

Use made-up data and `@example.com` emails.

## 0. Before you deploy anything (read this once)

Platform admins can no longer sign in with the password alone. That is the point, and it has one trap:

1. **The server needs `AI_KEYS_MASTER_KEY`.** The authenticator secret is stored sealed with it. Without it, setting
   up the second factor answers *"Second-factor sign-in needs the server's master key"* and **a platform admin cannot
   finish signing in.** On your PC, set it in `.env` as in the [AI keys guide](./ai-keys.md). On AWS nothing to do:
   `deploy.sh` makes it in Parameter Store on the first deploy and writes it into the server's `.env` every time.
2. **Have an authenticator app on your phone first** (Google Authenticator, Authy, 1Password, Microsoft Authenticator: any
   of them).
3. **Do the set-up the moment the release is live**, and save the 10 recovery codes **outside** the browser (a password
   manager, or paper). Until a platform admin has set it up, the account is exactly as protected as before.
4. **If you lose the phone and the codes**, there is a way back that needs the server, not the app (section 4).

Order on AWS: deploy as usual (`deploy.sh`), then open the site and sign in as the platform admin.

## 1. Set up the authenticator app (platform admin, first sign-in)

| Step | Expected |
|---|---|
| Sign in with your email and password | You land on **Second step**, not the home page. Typing another address (for example `/questions`) brings you back to it |
| Press **Set up the authenticator app** | A QR picture, a **Secret** in groups of four, and a box for the 6-digit code |
| In your phone's app, add an account: scan the picture (or type the secret) | The app shows a 6-digit code that changes every 30 seconds, named **Qbank** |
| Type a wrong code | "That code is not right." Nothing is switched on |
| Type the right code, **Confirm and continue** | Ten **recovery codes**, shown **once**. **Continue** stays greyed until you tick "I have saved these codes somewhere safe" |
| **Continue** | You are on the home page, signed in |

## 2. Every later sign-in

| Step | Expected |
|---|---|
| Sign in with the password | **Second step** asks for the 6-digit code |
| Enter the code from the app | Home page. (The code that you used a moment ago is refused: each code works once. Wait for the next one.) |
| Enter five wrong codes in a row | The check locks for 15 minutes ("Too many wrong codes…"). A **recovery code** still works while it is locked |
| **Use a recovery code instead**, enter one | You are in. That code is spent. When two or fewer are left, the screen offers a new set |
| **Profile** → **Two-factor sign-in** | Shows that the app is set up, how many recovery codes are left, and **Make new recovery codes** (the old ones stop working at once) |
| Sign in with Google instead of a password | Same second step: Google alone is not enough for a platform admin |

Coaching users (Owner, admins, faculty) are **not** asked for a second factor; this is for platform admins only.

## 3. See that nothing gets around it

With only the password given (stop at **Second step**), try the API from another tab: for example open
`/api/v1/questions` in the same browser. It answers **403 `SECOND_FACTOR_REQUIRED`**. Only `/api/v1/me`,
`/api/v1/auth/2fa/…` and sign-out work at that stage. An automated test walks the whole API contract to make sure of it
for every endpoint (T66).

## 4. If the phone and the recovery codes are both lost

On the server (as for `create-platform-admin`):

```bash
docker compose run --rm migrate qbank reset-platform-2fa --email you@example.com
```

On AWS, in Session Manager: `cd /opt/qbank/app && sudo docker compose -f compose.yaml -f compose.aws.yaml run --rm migrate qbank reset-platform-2fa --email you@example.com`.

It removes the second factor and the recovery codes, ends all of that person's sessions, and records
`PLATFORM_2FA_RESET` in the audit log. At the next sign-in you set it up again (section 1). If the server's master key was
**changed**, the stored secret cannot be opened ("…ask whoever runs the server to reset your second factor"): the same command
fixes it. When you rotate the master key, `qbank rotate-ai-keys` also reseals these secrets.

## 5. AI quality (Owner and admins) (H-16)

Menu → **AI quality**. It reads runs that already exist, so it needs no set-up.

| Step | Expected |
|---|---|
| Open it in a coaching with no AI runs | "No finished runs in this range yet." |
| Make some runs first: **AI** (as in the [M5 demo](./m5-demo.md)), then on a question run **Tag** and **Solve** a few times | Back on **AI quality**, **Show**: rows by operation, model and prompt (a one-off prompt shows as "One-off instructions") |
| Read a row | **Runs**, **Worked** (finished with an answer), **Applied** (for solve, verify and translation: how many suggestions a person applied), **Kept as is** (of what the AI wrote, how much is unchanged in the version first sent for review), **typical cost** and **time** |
| A row with fewer than 20 runs | Marked "too few to judge" and greyed: a share of 3 runs means little |
| Send the question for review after editing a tagged label | **Kept as is** drops for that tagging row (for example 4 of 5 fields) |
| Choose dates | The range is in India time; at most 180 days; a backwards range shows the server's message |
| Faculty open `/admin/ai-quality` | "Only the Owner and admins may see the AI quality table." (and the API answers 403) |

**Tagging** applies its labels at once, so "Applied" is empty for it (a dash); "Kept as is" is the honest measure there.
Test runs, cancelled runs and runs still going are left out and counted under the table. The table never shows question text.

## 6. Checks (what was run)

| Where | What |
|---|---|
| Backend | `ruff`, `mypy`, `lint-imports`, `pytest` (T65 TOTP vectors, T66 gate walk, T67 lifecycle, T69 tables and functions, T72 quality numbers), squawk on migrations 0049 and 0050, `make openapi-check` |
| Web | `pnpm lint`, `typecheck`, `test` (including the second-factor and AI-quality words), `build`, `format:check` |
| Browser | `second-factor.spec.ts` (T74c: set up on screen, sign in with a code, a used code is refused, a recovery code works once), `ai-quality.spec.ts`, and the whole existing suite signing the test admin in through the second factor |

## 7. What M8 does not do (yet)

- A second platform admin resetting the first's second factor from the app (needs a second admin; the server command is the way).
- Two-factor for Owners, admins and faculty (B-03 phone login is M13).
- A "remember this device" option. Every sign-in asks.
- Extraction (candidates accepted or edited) in the AI quality table: the candidate records do not yet tell edited from unedited.
- The rest of M8 (E-03, D-17): see the design note; being built by the other session.
