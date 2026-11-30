# Handoff: where the project stands (updated 2026-11-30) and how to continue on another PC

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
**[phase-1-signoff.md](./phase-1-signoff.md)** lists every milestone against its exit criterion (proven, half-proven, or not yet), and the owner's ordered checklist to finish Phase 1. K-06 (error tracking), K-07 (migration linter), K-12 (feature flags) and K-15 (privacy draft) were found missing by an audit and are now built.

## Where the code is
- **Pull request: [#164](https://github.com/mittallovee/Personalised_EdTech/pull/164)** (branch `claude/nice-pascal-k23lo3` into `main`), CI green, mergeable, waiting for the owner's review and merge. It already contains a merge of `main` (the owner's OpenAI batch adapter, PR 156, was reconciled with this branch's fuller adapters).
- **Everything since M5 lives on one branch: `claude/nice-pascal-k23lo3`** (22 commits ahead of `main`, 0 behind, all pushed). It holds
  the rest of M5 (AI actions on the question screen, real batch adapters, demo provider), all of **M6** and the **M7** work so far.
  Nothing from it is merged to `main` yet. When the owner is ready: open one pull request from that branch (it is large, so expect
  to review it in parts, or split it by milestone), and after the merge set the server's `REPO_BRANCH` to `main` (see below).
- Clone and continue:

```bash
git clone https://github.com/mittallovee/Personalised_EdTech.git
cd Personalised_EdTech && git checkout claude/nice-pascal-k23lo3
```

Tools needed on the new PC: Git, Docker Desktop, `uv` (Python), Node 22 with `pnpm`. Run it: README "Run it locally". Checks: AGENTS.md
section 4 (`uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run lint-imports && uv run pytest` in
`services/api`; `pnpm lint && pnpm typecheck && pnpm test && pnpm build` in `apps/web`; `make openapi-check`; e2e in `apps/e2e`).

## Status by milestone
| Milestone | State |
|---|---|
| M1 to M4 | Built, merged, owner-demoed ([demos](./m1-demo.md) M1 to M4). |
| M5 AI assist, prompt library, Economy runs | Built. AI actions on the question screen (5k), real batch adapters (5h-2), demo provider and browser journey (5l) are on the branch. Real provider adapters are checked against the providers' documents only: run `qbank ai-smoke` once per provider with the owner's key. |
| **M6 Document ingestion** | **Built (6a to 6k)**: sandboxed upload rendering (PDF, Word, pictures), AI extraction to candidates, review screen with keyboard shortcuts, golden sets and `qbank ingest-measure`. Demo: [m6-demo.md](./m6-demo.md). **Exit criterion not yet met:** extraction quality has not been measured on the owner's real sample papers (needs the owner's files; see m6-demo section 6). Deferred: Economy for whole-file extraction, a golden-set screen, per-file cost summary. |
| **M7 Hardening and cloud** | **In progress.** Done: cloud choice (AWS, [comparison](../architecture/m7-cloud-comparison.md), [ADR-0025](../architecture/adr/0025-aws-single-host-with-rds.md)), S3 storage adapter, Terraform in `infra/aws/`, the compose override and "gate" for the sandbox, and a **first real deploy: the app runs at https://app.loveemittal.online**. Not done: see "Next work". |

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
- **The server deploys the branch named in `/etc/qbank/settings` (`REPO_BRANCH`)**, currently `claude/nice-pascal-k23lo3`; change it to
  `main` after the merge (and `repo_branch` in `terraform.tfvars`).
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
3. **Monitoring and service targets (K-13): written** (`infra/aws/uptime.tf`, `app-alarms.tf`, `schedule.tf` silences the uptime alarm overnight; targets and the alert test in [service-targets.md](./service-targets.md)). **Needs `terraform apply` by the owner, then the alert test** (and the owner agrees the proposed targets).
4. **Performance pass: runner written** (`infra/aws/load-test.sh`, [load-tests.md](./load-tests.md#on-the-aws-server-m7-performance-pass); tested with a stand-in Docker only: it must be **run on the server by the owner**, and the results table filled in). **Security checklist: written** ([security-checklist.md](./security-checklist.md); also added security headers and HSTS). **K-19 migration rehearsal: procedure written** (section 6 of that page), to be done at the next migration.
5. **Owner sign-off**, which closes Phase 1. Then the owner decides about Phase 2.

## Not yet proved (be honest about these)
- The sandbox's route through the gate to S3 as a whole (pieces were tested separately; the PDF upload on the real server is the proof).
- ~~The CI browser job with the new compose storage settings~~ **now proven: all 14 CI checks were green on the merge commit of PR #164** (backend, browser tests, Semgrep, CodeQL, Terraform, audits).
- Real AI providers (key and adapters), and extraction quality on real papers.
- `terraform plan` was clean at the first apply; infrastructure files changed only in docs/scripts afterwards (`deploy.sh` is re-installed on each deploy).
- The 2 GB server is tight: if builds or containers are killed, move to `t4g.medium` (about US$12 more a month).

## Last verified checks (28 to 30 Nov 2026, in the cloud session)
Backend unit tests 1,592 passed; ingestion, isolation, AI, role and golden-set integration tests passed; ruff, mypy, import-linter clean;
web 216 unit tests, lint, typecheck and build clean (before the golden-set work; not re-run since); browser suite 142 tests, all passing
(one syllabus-import test needed a longer wait on a slow machine; fixed); `terraform validate`/`fmt` clean; real AWS deploy working.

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
