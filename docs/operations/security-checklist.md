# Security checklist (M7)

> Written 2026-11-30 for the M7 security pass. **Every line says how I know**: *code* (read in the repository), *test* (a test or CI job checks it on every change),
> *built* (in the Terraform/compose files, **not yet confirmed on the live account**), *owner* (only you can do or confirm it) or *gap* (not done).
> I do not claim something is secure because it should be. A line marked *built* becomes *confirmed* only when you or I have looked at the live account (an AWS read-only look is possible once the AWS connection has a sign-in).
> Security rules for the code itself: [standards.md section 5](../engineering/standards.md); threat models: [uploads](../architecture/threat-model-uploads.md); decisions: ADR-0005, 0014, 0023, 0024, 0025.

## 1. The app

| Control | State | How I know |
|---|---|---|
| Passwords hashed with a slow, salted method (argon2) | done | code: `core/security.py` |
| Session cookie is `HttpOnly`, `SameSite=Lax`, and `Secure` (the app refuses to start in staging/production without it) | done | code + test: `identity/api.py`, `core/config.py` validator |
| Requests that change data need a matching CSRF token | done | code + test (`CSRF_TOKEN_INVALID`; seen working in the deploy tests) |
| Sign-in attempts limited per address and per email | done | code + test; the limit is per client address, read from the header Caddy sets (ADR-0014) |
| **Tenant isolation**: every coaching's rows are protected by forced row-level security; a test fails if a new table lacks it | done | test: `test_every_tenant_table_is_isolated`, role and policy tests |
| Roles and grants resolved on the server, never taken from the client | done | code (AGENTS.md rule; permission checks on every route) |
| AI provider keys stored encrypted; the master key is not in the database or its backups | done | code + test (ADR-0023); the master key lives in Parameter Store (SecureString). *If AWS were lost, stored AI keys could not be opened: re-enter them.* |
| Uploaded documents opened only in the locked-down worker (no internet, read-only, no privileges, own database role) | done | test: `test_ingest_sandbox_service`, `test_aws_compose` fail if the rules loosen |
| Downloads are `attachment`, `nosniff`, with `default-src 'none'; sandbox` | done | code + test |
| Question content is never rendered as raw HTML | done | rule + code (renderer) |
| **Browser protections on every page**: no framing (`X-Frame-Options`, CSP `frame-ancestors`), `nosniff`, referrer policy, permissions policy | **added today** | test: `security-headers.test.ts`; seen on a production build |
| Always-https (HSTS) | **added today**, one week at first | built: `infra/aws/Caddyfile`; raise `max-age` once all is well; no `includeSubDomains` because the domain has other sites |
| A strict script policy (full CSP with nonces) | **gap** | needs its own piece of work (Next.js nonces); the app has no known script injection path, but this is the standard second line of defence |
| **Platform admins** sign in with a second factor (authenticator app), on every sign-in path; only the database can mark a session verified | **built in M8 (8a to 8c); not yet deployed. Read [the M8 demo notes](./m8-demo.md#0-before-you-deploy-anything-read-this-once) first** | code + tests `test_second_factor*`, ADR-0027. If the phone *and* the recovery codes are lost: `qbank reset-platform-2fa --email ...` on the server |
| **Old Word files (`.doc`)** are opened only by LibreOffice inside the sandbox, with macros and link updates off, a fresh profile, a time limit and a kill of the whole process | **built in M9 (9b); flag `ingest_legacy_doc` is off; image never built, nothing measured on the server, hostile-sample tests not written** | ADR-0028, [threat model §6](../architecture/threat-model-uploads.md), `test_ingest_legacy.py`. **Do not turn the flag on until the server measurement and hostile samples are done** |
| **Pasted MathML and Word equations** are read without entities, bounded in size and depth, and written as LaTeX only from our own commands | **built in M9 (9c/9d)** | ADR-0029, [threat model §7](../architecture/threat-model-uploads.md), `test_mathconv.py`, `test_equation_api.py` |
| **Concept names sent to the AI are data, not instructions**: one name per line between markers, the closing marker escaped, a fixed instruction that says so; the answer is read against a locked format and every id, self-link, duplicate, loop and over-long reason is dropped and counted; the AI can only **propose** (a person approves each link) | **built in M10 (10d); never tried against a real model** | [M10 design note §9](../architecture/m10-design-note.md), `test_link_suggestions.py`, `test_concept_link_runs.py` (hostile names). A real model may still be nudged by a name: the effect is bounded to a wasted proposal that a person rejects |
| **Concept links and runs are tenant-isolated and cannot be forged**: forced row-level security, composite foreign keys, a database trigger for loops, discipline and limits; the coaching comes from the session, never from the request | **built in M10 (10a, 10d)** | ADR-0030, `test_concept_edges.py`, `test_every_tenant_table_is_isolated.py` |
| Sign-in for coaching users with a second step (OTP/MFA) | gap | planned for Phase 2 (B-03, M13) |
| Audit log of significant actions | done | code + test |

## 2. The code and the pipeline

| Control | State | How I know |
|---|---|---|
| Dependency updates proposed weekly (Dependabot) | done | K-01 |
| Code scanning on every PR: Semgrep (our rules and public packs) and CodeQL | done | CI (it found a real issue on this PR, now fixed) |
| Known-vulnerable dependencies: `pip-audit`, `pnpm audit` | done | CI |
| Secret scan on every PR | done | CI |
| `main` protected, checks required, no force-push | owner confirmed 1 Nov | K-05 |
| Infrastructure code checked (`terraform fmt`/`validate`, Semgrep's Terraform rules) | done | CI |
| Container images run the app as a non-root user | yes: api, worker and sandbox (`USER app`), web (`USER node`), the gate (`nobody`); Caddy runs with its image's default | code: the Dockerfiles |

## 3. The AWS set-up (all *built*, to confirm live)

| Control | State | How I know |
|---|---|---|
| Only ports 80 and 443 are open; **no SSH** (browser shell through Session Manager) | built | `network.tf` |
| The database is private (no public address, reachable only from the server), encrypted at rest, TLS required | built | `rds.tf`, `network.tf`; the deploy connected with `sslmode=require` |
| The files bucket: all public access blocked, encrypted, versioned, HTTPS-only | built | `s3.tf` |
| The server's disk is encrypted; metadata service needs a token (IMDSv2) | built | `ec2.tf` |
| The server's role is narrow: its bucket, `/qbank/*` secrets, its logs | built | `iam.tf` |
| The sandbox has its own tiny key (read originals, write page pictures only) and no way out except the gate | built | `iam.tf`, gate tests |
| Secrets never in the repository or the Terraform state; generated on the server, kept in Parameter Store | built | `deploy.sh` |
| Logs and database logs in CloudWatch (14 days) | built | `ec2.tf`, `rds.tf` (the database log export is **pending an apply**) |
| Cost and health alerts by email | built | `monitoring.tf`; **you must click the confirmation links** |
| The server patches its own operating system (security updates) | built | `user-data.sh.tftpl` |
| **Gaps, accepted for development use** | gap | no web firewall (WAF); Cloudflare proxy is off, so the server's address answers directly; one server (no redundancy); single zone database; the sandbox's key is a static key (rotate it with `create-ingest-key.sh` or the console every few months); containers get base-image fixes only when you run `deploy.sh`; no AWS threat detection (GuardDuty) or audit trail beyond CloudTrail's default 90-day history; the instance role is reachable from every container except the sandbox (hop limit 2) |

## 4. What only you can do

| Item | Why |
|---|---|
| **MFA on the AWS root user**, and use a non-root daily user | The root user can do everything, including close the account |
| Confirm the two AWS alert emails | No confirmation, no alerts |
| Keep the restic password, R2 keys and any recovery codes in a password manager | A lost restic password means unreadable backups |
| Delete any GitHub tokens made during setup | Not needed while the repository is public |
| Decide before real users: legal review of data location (servers are in the USA) and deletion/export (K-15) | India's DPDP Act; a lawyer must confirm, I only draft |

## 5. Before real users (the production list, not for now)
Cloudflare proxy or a WAF in front; a strict script policy (CSP with nonces); two servers behind a load balancer and database failover; CloudTrail and GuardDuty; a second AWS account for staging; separate break-glass access; a penetration test.

## 6. K-19: rehearse a migration on a copy of real-shaped data (the procedure)

Before a deploy that includes a new migration, try it on a copy of the live data so nothing surprises production. On the server:

1. Restore the latest backup beside the live data (the drill does this, then deletes it; to keep the copy, restore by hand with `restore-offsite.sh latest <folder>` and `restore-db.sh <folder>/stage/qbank.dump qbank_rehearsal`).
2. Point the migration at the copy and run it, timed (the new code's `migrate` image, with `MIGRATION_DATABASE_URL` ending in `/qbank_rehearsal`): `docker compose -f compose.yaml -f compose.aws.yaml run --rm -e MIGRATION_DATABASE_URL=... migrate alembic upgrade head`.
3. Check it ended with no error, note how long it took, and drop the copy (`DROP DATABASE qbank_rehearsal`).
4. Only then run the real deploy. Record the date and result in the pull request.
