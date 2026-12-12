# Browser tests (Playwright)

A real Chromium browser opens the app and clicks through it the way a person would: sign in, see
Home, sign out, activate a new coaching's Owner account. The tests talk to the **running stack**, so
they also check that the web app, API and database work together.

CI runs them on every pull request (job "Browser tests (e2e)"). If one fails, the job keeps a report
with screenshots and a trace (a step-by-step recording); download `playwright-report` from the run's
Summary page and open `index.html`.

## Run them on your PC

```bash
docker compose up --build -d                                  # the app on http://localhost:3000
pnpm install                                                  # once
pnpm --filter @qbank/e2e exec playwright install chromium     # once: downloads the browser
E2E_ADMIN_EMAIL=you@example.com E2E_ADMIN_PASSWORD='your admin password' \
  pnpm --filter @qbank/e2e e2e
```

- `E2E_ADMIN_EMAIL` / `E2E_ADMIN_PASSWORD`: a platform admin (README, "Create your platform admin
  account"). The tests create a new coaching each run, with a unique name, in that database.
  Use a local or test database, never a real one.
- **Platform admins and the second factor (M8):** the tests set up the test admin's authenticator app
  through the API the first time and keep its recovery codes in `apps/e2e/.second-factor.json` (not
  committed); each later sign-in uses one up and a new set is made when few are left. If a run says the
  admin has a second factor but no saved codes (a new checkout, or the file was deleted), remove it with
  `docker compose run --rm migrate qbank reset-platform-2fa --email you@example.com`.
- `E2E_2FA_ADMIN_EMAIL` / `E2E_2FA_ADMIN_PASSWORD`: **a second** platform admin, never used by other tests, for the
  test that sets the authenticator app up on the screen (`second-factor.spec.ts`). Create it like the first.
  Running that test again needs `qbank reset-platform-2fa` for this second admin first.
- `E2E_BASE_URL`: another address (default `http://localhost:3000`).
- **"HTTP 429" errors:** the API limits sign-in and link attempts per address (20 per 5 minutes).
  The tests make many from one address, so start the stack for them with higher limits:
  `LOGIN_ATTEMPTS_PER_IP=1000 LOGIN_ATTEMPTS_PER_EMAIL=1000 docker compose up --build -d`
  (CI does this), or wait 5 minutes.
- To watch the browser: add `--headed`; to step through one test: `--debug`;
  to open a failure report: `pnpm --filter @qbank/e2e exec playwright show-report`.

## Writing a test

- One file per journey in `tests/`, named after what the person does (`activation.spec.ts`).
- Find elements the way a person does: by role and visible text (`getByRole("heading", …)`).
- Set up data through the API (`tests/helpers.ts`), not by clicking through unrelated screens.
- Use synthetic data only; never real coaching content.
