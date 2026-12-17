# Phase 1 sign-off: what is proven, what is left, in order

> Written 2026-11-30. **Signed off by the owner on 2026-12-01** (see section 5; the owner stated it in the working session). Before that, Phase 1 was "built" but not "signed off". Everything that can be built and tested without you is done. What remains needs **your accounts, your files, your decisions or your signature**: this page lists each one, in the order I would do it, with where the instructions are.
> I mark a criterion **proven** only where a test, CI job or a demo you ran shows it. Where something has only been written, it says so.

## 1. The seven milestones against their exit criteria ([phase plan](../product/02-phase-plan.md))

| Milestone | Exit criterion (from the plan) | State | Evidence |
|---|---|---|---|
| **M1** Foundation | CI green; two-coaching isolation tests pass; restart keeps data | **Proven** | CI (14 checks) on PR #164; `test_tenant_isolation.py`, `test_every_tenant_table_is_isolated.py` (a test fails if any new table lacks row-level security); `infra/scripts/restart-check.sh`; your M1 demo |
| **M2** Identity and coaching admin | Role and grant tests; a removed user loses access at once | **Proven** | `test_roles_and_grants.py`, `test_member_changes.py`, `test_members.py`, `test_auth.py`; your M2 demo |
| **M3** Question authoring | All 9 formats: valid saves, invalid answers rejected | **Proven** | question validator and property tests (`test_question_content_properties.py` and the questions API tests); your M3 demo |
| **M4** Review and bank | Published versions immutable; stale-approval tests; search p95 measured on a one-lakh bank | **Proven on your PC; not yet on the server** | `test_question_publish.py`, `test_question_review_steps.py`, `test_question_revisions.py`, `test_bank_search.py`; p95 numbers in [load-tests.md](./load-tests.md) (list 131 ms, filter 119 ms, code 81 ms, search 235 ms, all under target). **The server run is still to do** (item 6 below) |
| **M5** AI assist and prompt library | Every run traced to model and prompt version; a budget stops a run; no cross-coaching key use | **Proven with a fake provider and the demo provider** | `test_ai_orchestrator.py`, `test_ai_budget.py`, `test_ai_keys.py`, `test_ai_economy.py`. **Not proven against the real providers**: run `qbank ai-smoke` once per provider (item 7) |
| **M6** Document ingestion | **Extraction quality measured on your sample pages**; cancel and retry never lose or duplicate work | **Half: the second part is proven, the first is not** | cancel, retry and crash repair: `test_ingest_extract.py`, `test_ingest_render.py` and the sandbox tests. **Quality on real papers has never been measured**: it needs your 3 to 5 papers (item 7) |
| **M7** Hardening and cloud | Restore tested; security checklist done; **owner sign-off** | **Built and written; restore not yet run for real; sign-off is yours** | AWS deployment is live; backup scripts and drill tested on a local database and in CI; [security checklist](./security-checklist.md); [service targets](./service-targets.md). The real restore (item 4) and the sign-off (item 10) are yours |

Also done in this stretch because the plan required them earlier and they had been missed: migration safety linter (K-07), feature flags (K-12), privacy review draft (K-15), error-tracking hook (K-06), security headers.

## 2. Your list, in order

Each item says where the instructions are. Items marked **(blocks)** stop the sign-off.

1. **Switch the server to `main`** (PR #164 is merged): on the server set `REPO_BRANCH=main` in `/etc/qbank/settings` and run `sudo nohup /opt/qbank/deploy.sh > /tmp/deploy.log 2>&1 &`; in CloudShell set `repo_branch = "main"` in `terraform.tfvars`. Also merge the small follow-up PR that fixes the one red browser test on `main`.
2. **AWS housekeeping, 10 minutes (blocks):** turn on **MFA** for the AWS root user; confirm the two alert emails (alarms and budget); re-enable the night-stop schedules if you disabled them ([aws-deploy.md](./aws-deploy.md), "Night stop").
3. **Apply the new infrastructure** in CloudShell (`terraform plan`, then `apply`): database logs, the uptime check, error alarms, the dashboard. Send me the plan summary first if you like. ([aws-deploy.md](./aws-deploy.md) step 4; CloudShell needs `TF_DATA_DIR=/tmp/tfdata` after every restart.)
4. **Backups and the restore drill (blocks):** set up the R2 bucket and the five Parameter Store values, then on the server run `--check`, `--init`, the first backup, and `restore-drill.sh`; then the RDS point-in-time drill in the console. **If `--check` says the database admin cannot bypass row-level security, tell me** (it needs a decision from you). All in [aws-backups.md](./aws-backups.md).
5. **Alerts (blocks):** run the two alert tests in [service-targets.md](./service-targets.md) and fill in the dates; agree or change the proposed targets there.
6. **Performance on the server:** run `load-test.sh` ([load-tests.md](./load-tests.md#on-the-aws-server-m7-performance-pass)); start with the default 20,000 questions; paste the numbers into the table. **The site is stopped while it runs.**
7. **Real AI and real papers (blocks M6):** (a) `qbank ai-smoke` once per provider you will use, with your own key, and `--batch` for Economy ([ai-keys.md](./ai-keys.md)); (b) upload **3 to 5 real papers** (printed, scanned, a phone photo, one handwritten), review them properly, collect the accepted questions into a golden set, and run `qbank ingest-measure` ([m6-demo.md](./m6-demo.md#measure)). Write the numbers in the table below. Real coaching content stays out of the repository.
8. **Error tracking (optional):** make a Sentry or GlitchTip project and save its address as `/qbank/sentry_dsn` ([error-tracking.md](./error-tracking.md)).
9. **Privacy (blocks real users, not Phase 1):** a lawyer reads the [draft privacy review](../product/privacy-review-dpdp.md) and the owner decides the data-location question (the server is in the USA). Nothing about deleting originals or exporting data ships before that.
10. **Sign here** when items 1 to 7 are done and you are satisfied.

## 3. Measured numbers to fill in

| What | Result | Date |
|---|---|---|
| Restore drill from R2 (total seconds) | | |
| RDS point-in-time restore (minutes to available) | | |
| Load test on the server: list / filter / code / search p95 | | |
| Alert test: email path / real outage | | |
| Extraction quality on your papers (found, entirely right, per field) | | |
| `ai-smoke` per provider | | |

## 4. After sign-off: what stays open on purpose
- Economy (half-price batch) for whole-file extraction, a golden-set screen, a per-file cost summary (deferred from M6).
- A strict script policy (CSP with nonces), a web firewall, two servers and a database standby (the production list in the [security checklist](./security-checklist.md)).
- Everything in Phase 2 and later: bulk ingestion at scale, deleting originals, exports, students. **Phase 2 does not start by itself; you decide.**

## 5. Sign-off

| | |
|---|---|
| I have done items 1 to 7 and accept Phase 1 as complete | **Phase 1 signed off by the owner on 2026-12-01**, in the working session ("I signoff phase 1"). Item 1 is confirmed: the owner reported the server running on `main` the same day |
| Name and date | Owner (GitHub account `mittallovee`), 2026-12-01. Recorded by Claude from the owner's message; the owner may add a signature line below |
| Notes and exceptions | **Claude has not seen evidence that items 2 to 9 were completed**, and the section 3 table is still empty. They are recorded here as **open items accepted at sign-off**, not as done: the real restore drills from R2 and RDS, the alert tests, the load test on the server, `ai-smoke` for the real AI providers, extraction quality measured on real papers (the M6 exit criterion), and the lawyer's review of the privacy draft (needed before real users or any deletion/export feature). Whenever one is done, fill in its row in section 3 |

### Open items carried past sign-off
| Item | Why it matters | Where |
|---|---|---|
| Real restore (R2 and RDS point-in-time) never run | until it is run, "backups work" is a hope, not a fact | [aws-backups.md](./aws-backups.md) |
| Alerts never tested live | an alert that never fired is unproven | [service-targets.md](./service-targets.md) |
| Load test never run on the server | the 2 GB server and small database sizes are unmeasured | [load-tests.md](./load-tests.md) |
| Real AI providers and real papers | M6's own exit criterion; quality is unmeasured | [m6-demo.md](./m6-demo.md#measure), [ai-keys.md](./ai-keys.md) |
| Privacy draft not yet reviewed by a lawyer; data is in the USA | required before real users and before Phase 2 deletion/export | [privacy-review-dpdp.md](../product/privacy-review-dpdp.md) |
| MFA on the AWS root user, alert emails confirmed, nightly stop re-enabled | basic account safety and cost control | [security-checklist.md](./security-checklist.md) |

**Phase 2 does not start by itself.** It needs the owner's decision.
