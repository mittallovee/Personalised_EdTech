# Handoff: where the project stands (updated 2026-12-01, Phase 1 signed off) and how to continue on another PC

A "handoff" is a note that lets a new worker continue without the old worker's memory. A new Claude Code session, started in a
fresh clone, should read `CLAUDE.md`, `AGENTS.md` and `docs/product/02-phase-plan.md` first; this note adds what they do not say.

## Standing instructions from the owner
- **Phase 1 is M1 to M7. Do not start Phase 2 automatically.** The owner tests Phase 1 and approves Phase 2.
- The owner is learning industry practice: explain each new technical term in one short phrase, and end every task with what
  changed, requirement IDs covered, checks actually run (with results) and what remains.
- Never push to `main`; one requirement per pull request (under about 400 changed lines); never claim a check passed that was not run.
- Do not create or merge a pull request unless the owner asks.
- Cost matters: the owner chose a small AWS set-up (about US$22 a month with the night stop) and uses it for **development and
  testing, not real users**.

## Start here: the sign-off page
**Phase 1 was signed off by the owner on 2026-12-01.** The AWS server now deploys `main` (the owner switched it the same day). The items below under "Things the owner still has to confirm or do" and "Next work" are **open items accepted at sign-off**, not finished work; the sign-off page lists them. **Do not start Phase 2 until the owner says so.**

**[phase-1-signoff.md](./phase-1-signoff.md)** lists every milestone against its exit criterion (proven, half-proven, or not yet), and the owner's ordered checklist to finish Phase 1. K-06 (error tracking), K-07 (migration linter), K-12 (feature flags) and K-15 (privacy draft) were found missing by an audit and are now built.

## Where the code is
- **Everything is on `main`.** [PR #164](https://github.com/mittallovee/Personalised_EdTech/pull/164) (the rest of M5, all of M6, the M7 work, K-06/K-07/K-12/K-15) was **merged on 2026-11-30 as `234b77b`**, with all 14 CI checks green on the PR. The working branch `claude/nice-pascal-k23lo3` has been merged and now only mirrors `main` (it still exists; the AWS server deploys it until the owner switches `REPO_BRANCH` to `main`: see "The AWS deployment").
- Clone and continue:

```bash
git clone https://github.com/mittallovee/Personalised_EdTech.git
cd Personalised_EdTech        # you are on main
```

Tools needed on the new PC: Git, Docker Desktop, `uv` (Python), Node 22 with `pnpm`. Run it: README "Run it locally". Checks: AGENTS.md
section 4 (`uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run lint-imports && uv run pytest` in
`services/api`; `pnpm lint && pnpm typecheck && pnpm test && pnpm build` in `apps/web`; `make openapi-check`; e2e in `apps/e2e`).

## Status by milestone
| Milestone | State |
|---|---|
| M1 to M4 | Built, merged, owner-demoed ([demos](./m1-demo.md) M1 to M4). |
| M5 AI assist, prompt library, Economy runs | Built. AI actions on the question screen (5k), real batch adapters (5h-2: OpenAI and Google), demo provider and browser journey (5l) are merged. Real provider adapters are checked against the providers' documents only: run `qbank ai-smoke` once per provider with the owner's key. |
| **M6 Document ingestion** | **Built (6a to 6k)**: sandboxed upload rendering (PDF, Word, pictures), AI extraction to candidates, review screen with keyboard shortcuts, golden sets and `qbank ingest-measure`. Demo: [m6-demo.md](./m6-demo.md). **Exit criterion not yet met:** extraction quality has not been measured on the owner's real sample papers (needs the owner's files; see m6-demo section 6). Deferred: Economy for whole-file extraction, a golden-set screen, per-file cost summary. |
| **M7 Hardening and cloud** | **Built and live, sign-off pending.** Done: cloud choice (AWS, [comparison](../architecture/m7-cloud-comparison.md), [ADR-0025](../architecture/adr/0025-aws-single-host-with-rds.md)), S3 storage adapter, Terraform in `infra/aws/`, the compose override and "gate" for the sandbox, and a **first real deploy: the app runs at https://app.loveemittal.online**. Not done: the owner's own steps in [phase-1-signoff.md](./phase-1-signoff.md). |
| **Phase 2, M8 Trust & volume basics** | **In progress, two Claude sessions at once** (owner's split): the **cloud session** built 8a to 8c (platform-admin second factor, B-12, ADR-0027, migration 0049) and 8h to 8i (AI quality table, H-16, migration 0050) and the M8 demo notes ([m8-demo.md](./m8-demo.md)); the **local session** builds 8d to 8g (E-03, D-17, migration 0048). Plan: [phase-2-plan.md](../architecture/phase-2-plan.md), design: [m8-design-note.md](../architecture/m8-design-note.md). **Before deploying the second factor, read [m8-demo.md section 0](./m8-demo.md#0-before-you-deploy-anything-read-this-once)** (have an authenticator app ready; `qbank reset-platform-2fa` is the way back). When both halves are merged, the second migration's `down_revision` must be changed to the other (0049 to `"0048"`). Nothing of M8 is deployed yet. |
| **Phase 2, M9 Ingestion at scale** | **Built in the cloud session (9a to 9k), nothing run on real papers, a real model or the real server.** Answer keys and solutions grouped with the paper and matched to questions as suggestions (G-07, migrations 0052 to 0054, prompt `extract-v2`); old Word `.doc` files converted by LibreOffice in the sandbox behind the flag `ingest_legacy_doc`, **off** (G-02, ADR-0028, migration 0051); Word and pasted MathML equations converted to LaTeX by our own converter (D-06, ADR-0029); golden-set kinds and a per-kind measurement report (G-05, migration 0055). G-08 is **not built** and **undecided** (no measurements exist). **Not verified:** the sandbox image build, CI, LibreOffice memory/time on the server, hostile `.doc` samples, a real-model score for `extract-v2`. Demo and checks: [m9-demo.md](./m9-demo.md); measuring: [m9-measurements.md](./m9-measurements.md); design: [m9-design-note.md](../architecture/m9-design-note.md). Migration chain: 0049 and 0050 (M8) then 0051 to 0055 (M9); **if the local session's M8 migration `0048` merges, `0049`'s `down_revision` must become `"0048"`.** |
| **Phase 2, M10 Concept graph** | **Built in the cloud session (10a to 10g), never run on a real syllabus, a real model or the real server.** Prerequisite links between concepts with the loop rule, same-discipline rule and limits kept by the database (C-07, ADR-0030, migration 0056); merge by redirect with a preview, **no undo button** (C-09, migration 0057); the AI proposes links from concept names only, a person approves each one (C-08, prompt `links-v1`, migration 0058, job `taxonomy.suggest_links`). Web: concept **Links** panel with a neighbourhood picture and merge, **Concept links** review page with cost-first runs, bank filter by concept. **Not verified:** the browser journey `concept-graph.spec.ts` (never run), CI, a real model's proposals, speed on the server. Not built: a navigation count badge, C-05/C-06 (waiting for M10-D4). Demo and checks: [m10-demo.md](./m10-demo.md); design: [m10-design-note.md](../architecture/m10-design-note.md). Migration chain: 0056 to 0058; **if the local session's M8 migration `0048` merges, `0049`'s `down_revision` must become `"0048"`.** |

**Migration order since the two branches were joined (2026-12-12):** 0047, 0048, 0059, 0060, 0061, then 0049 to 0058. `0049`'s `down_revision` is `"0061"`; this replaces the `"0048"` mentioned in the table above.

**M11 has started (11a, ADR-0031).** The database image is now `pgvector/pgvector:0.8.6-pg17-trixie` (PostgreSQL 17 with pgvector): the next `docker compose up` downloads it once and keeps the data volume. Migration `0062` follows `0058`.

**M11 built (17 Dec 2026, cloud session; 11a to 11i, no real model or server run).** Find similar: embeddings stored per question in the background once an admin switches it on (migration `0064`, job `search.embed_question`), `GET /bank/similar`, preparing the whole bank and deleting it (migration `0065`, job `search.embed_backfill`), and the screens. Make variants: the AI proposes up to 10 variants, each checked alone, a person keeps them as drafts linked to the source (migration `0066`, job `ai.variants`, prompt `variants-v1`), and the screens. **Before deploying `0064`, check that RDS offers pgvector** ([m11-demo.md section 0](./m11-demo.md#0-before-the-first-deploy-that-carries-migration-0064)). Demo and what is not verified: [m11-demo.md](./m11-demo.md). Migration chain: 0062 to 0066.

## The AWS deployment (what exists now)
- **Account:** the owner's own AWS account on the **Paid plan** (the Free plan blocked S3), region **us-east-1**. Credits carry over.
- **What runs:** one `t4g.small` server (all containers via `compose.yaml` + `compose.aws.yaml`, HTTPS by Caddy), RDS PostgreSQL 17
  (`db.t4g.micro`, single zone, 7-day point-in-time backups), a private S3 files bucket, secrets in Systems Manager Parameter Store
  (`/qbank/*`), a monthly budget (US$30, alerts), health alarms by email, and four EventBridge schedules that stop the server and
  database at 23:00 and start them at 07:45 and 08:00 India time. DNS: `app.loveemittal.online` is an A record in Cloudflare, **DNS only
  (grey cloud)**, pointing at the server's fixed address.
- **How it was built and is operated:** [aws-deploy.md](./aws-deploy.md) (step by step, with "lessons from the first real deploy").
  Terraform state is in a private S3 bucket (`qbank-tfstate-<account id>-us-east-1`); the owner runs Terraform in AWS CloudShell
  (it needs `TF_DATA_DIR=/tmp/tfdata` and `TF_PLUGIN_CACHE_DIR=/tmp/tfcache` and an `init -backend-config=...` after every restart).
  Updating the app: in Session Manager on the server, `sudo nohup /opt/qbank/deploy.sh > /tmp/deploy.log 2>&1 &` (one at a time).
- **The server deploys the branch named in `/etc/qbank/settings` (`REPO_BRANCH`)**, still `claude/nice-pascal-k23lo3` (merged, so it equals `main` today).
  **Owner step, now due:** change it to `main` there and set `repo_branch = "main"` in `terraform.tfvars`, then deploy. Do not delete the old branch before that.
- The platform admin account was created on the server with `qbank create-platform-admin` (the owner knows the password; it is not
  recorded anywhere). Secrets are never in the repository, the Terraform state or these docs.

## Things the owner still has to confirm or do
1. **Re-enable the nightly stop** if the two `qbank-stop-*` schedules were disabled for the first deploy (EventBridge Scheduler, or
   `terraform apply`). Until then the stack costs about US$34 a month instead of US$22.
2. Click the confirmation links in the two AWS emails (health alarms, budget), or no alert is sent.
3. MFA on the AWS root user; delete any GitHub token made earlier (the deploy needs none while the repository is public).
4. Smoke-test on the real server: create a coaching, upload a picture, upload a small PDF to **Uploads** (reaches *Pages ready*: this proves
   the sandbox route through the gate and S3) and run **Read the questions**.
5. CloudShell was blocked at one point by "account verification in progress" (new accounts, up to two days). It should clear.
6. The **AWS Agent Toolkit plugin** is installed in Claude but has no credentials: it needs `aws login` on the owner's own computer with
   a **read-only** role (setup page: aws/agent-toolkit-for-aws). Optional. Do not add its rules to `CLAUDE.md` without the owner reading them.

## Next work, in order (M7 remainder)
1. **Daily off-site backup from the server to Cloudflare R2: code written (`infra/aws/backup-offsite.sh`, `restore-drill.sh`, systemd timer, [aws-backups.md](./aws-backups.md)); the owner still sets up the R2 bucket and the five Parameter Store values, then runs `--check`, `--init`, the first backup and the drill. Not yet run on the real server.** (restic; [ADR-0021](../architecture/adr/0021-offsite-backups-restic-to-cloudflare-r2.md),
   [offsite-backups.md](./offsite-backups.md)), plus RDS point-in-time recovery notes (K-16).
2. **A real restore drill** (script written and tested on a local database; run it on the server after the first backup, plus the RDS point-in-time console drill) into a fresh database from both copies, timed against [ADR-0017](../architecture/adr/0017-backups-and-restore.md).
   This also settles the open question of whether RDS's admin can bypass row-level security for `backup-db.sh` (the migrations ran fine; the
   backup script has not been tried against RDS).
3. **Monitoring and service targets (K-13): written** (`infra/aws/uptime.tf`, `app-alarms.tf` with alarms for errors, failed and slow requests and failed background jobs, `schedule.tf` silences the uptime alarm overnight; `terraform test` in CI; targets and the alert test in [service-targets.md](./service-targets.md)). **Needs `terraform apply` by the owner, then the alert test** (and the owner agrees the proposed targets).
4. **Performance pass: runner written** (`infra/aws/load-test.sh`, [load-tests.md](./load-tests.md#on-the-aws-server-m7-performance-pass); tested with a stand-in Docker only: it must be **run on the server by the owner**, and the results table filled in). **Security checklist: written** ([security-checklist.md](./security-checklist.md); also added security headers and HSTS). **K-19 migration rehearsal: automated**: `deploy.sh` rehearses new migrations on a copy of the live database ([migration-rehearsal.md](./migration-rehearsal.md)). Not yet proved on RDS: the first deploy that brings a migration shows it.
5. **Owner sign-off**, which closes Phase 1. Then the owner decides about Phase 2.

## Not yet proved (be honest about these)
- The sandbox's route through the gate to S3 as a whole (pieces were tested separately; the PDF upload on the real server is the proof).
- The CI browser job with the new compose storage settings: **proven** (all 14 checks green on PR #164's last commit).
- **`main`'s own CI on the merge commit had one red check, the AI settings browser test**, from a real UI bug (a "Saved." confirmation that vanished after a reload, fixed in the small PR that carries this note). Check `main`'s CI is green after that PR merges.
- Real AI providers (key and adapters), and extraction quality on real papers.
- `terraform plan` was clean at the first apply; infrastructure files changed only in docs/scripts afterwards (`deploy.sh` is re-installed on each deploy).
- The 2 GB server is tight: if builds or containers are killed, move to `t4g.medium` (about US$12 more a month).

## Last verified checks (30 Nov to 1 Dec 2026, in the cloud session)
- PR #164, last commit `654b0d5`: **14 of 14 CI checks green** (backend lint, types and full test suite, browser tests, web, API contract, Semgrep, CodeQL, Terraform, off-site backup drill, secret scan, pip-audit, pnpm audit).
- `main`, merge commit `234b77b`: 15 green, 1 skipped (the contract comparison only runs on PRs), **1 red: browser test `ai.spec.ts`**, root-caused and fixed (see above). The same test had passed on the PR's commit: it depended on catching a message for a split second.
- Locally, for the fix: web lint and typecheck clean; the stricter browser test **fails on the old screen with the CI error and passes on the fixed one**.
- Not run on the real server and so still unproven: backups to R2, the restore drills, the alert tests, the load test, the sandbox route through the gate to S3.

## Practical lessons from the cloud sessions
- Integration tests need PostgreSQL: `docker compose up -d postgres`, then `make check`. If the database user is a superuser it ignores
  row-level security, so tests that look at rows directly must filter by organization.
- The API contract check (oasdiff) treats adding a value to a response enum as a breaking change; add a new documented error response instead.
- FastAPI renames same-named schemas across modules, a breaking contract change: keep schema names unique (a unit test guards it).
- Prove each new test can fail: break the code on purpose, watch it fail, restore from a saved copy (not `git checkout -- <dir>`).
- Do not use `pkill -f` in a command that contains the pattern; it kills your own shell.
- `terraform validate` does not catch every plan-time error (for example a conditional between two differently shaped objects): test expressions
  offline in a tiny config before shipping.
- A managed database admin is not a superuser: `ALTER ROLE ... NOBYPASSRLS` fails even for "NO". See `ensure-app-role.sh` and its tests.
- Codex reviews each pull request: each finding gets a fix plus a test, or a short written reason.
- **Keying a component by `id-revision` rebuilds it after every save**, so any message it was showing is lost, and a browser test only sees it by luck (`ai-settings-section.tsx` did this; the same pattern is used in `ai-models-section.tsx`, `syllabus-item.tsx`, the exams/sources, concepts and prompts screens). Keep the component and re-read its fields from the new row instead.
- CI **cancels the run in progress when you push again**, so a "cancelled" check is not a failure; and the "check suite completed" event only covers outside checks, **not GitHub Actions**: always read the check runs of the PR's current head commit.
- Run the **exact** CI commands (`ruff check .` over the whole service, including `migrations/`) before pushing, not a subset.

