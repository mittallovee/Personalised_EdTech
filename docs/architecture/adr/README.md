# Architecture Decision Records (ADRs)

One file per significant decision: **context → decision → consequences → alternatives**.
An accepted ADR is never edited to change its meaning. A new ADR **supersedes** it.
Status values: `Proposed` → `Accepted` (owner approved) → `Superseded by ADR-xxxx`.

| ADR | Decision | Status |
|---|---|---|
| [0001](./0001-record-decisions.md) | Record architecture decisions as ADRs | Proposed |
| [0002](./0002-modular-monolith.md) | Modular monolith with a separate worker process | Proposed |
| [0003](./0003-tech-stack.md) | Python/FastAPI backend, Next.js/TypeScript web, monorepo | Proposed |
| [0004](./0004-postgresql.md) | PostgreSQL as system of record; SQLAlchemy 2 + Alembic | Proposed |
| [0005](./0005-tenant-isolation.md) | Tenant isolation: RLS + service checks + composite keys | Proposed |
| [0006](./0006-api-first-multi-client.md) | API-first REST, OpenAPI contract, pluggable auth for many clients | Proposed |
| [0007](./0007-background-jobs.md) | PostgreSQL-backed job queue behind our own interface | **Accepted** |
| [0008](./0008-search-in-postgres.md) | Search and duplicate detection inside PostgreSQL | Proposed |
| [0009](./0009-ai-platform.md) | AI provider adapters, live model catalogue, prompt library | Proposed |
| [0010](./0010-observability.md) | Structured logs + OpenTelemetry + Sentry | Proposed |
| [0011](./0011-identifiers.md) | UUIDv7 internal IDs + 8-character question codes (length replaced by 0037) | **Accepted** |
| [0012](./0012-file-storage.md) | Storage interface: local disk → S3/GCS | Accepted |
| [0013](./0013-cloud-neutral-deployment.md) | Containers, cloud-neutral; cloud choice at M7 | Proposed |
| [0014](./0014-web-reaches-api-through-same-origin-proxy.md) | Web app reaches the API through a same-origin proxy; trusted client-IP header | Proposed |
| [0015](./0015-account-links-and-login-methods.md) | One-time activation/reset links; Google linked only by verified account holders | Proposed |
| [0016](./0016-question-content-format-and-renderer.md) | Question content as typed blocks, LaTeX equations, one shared renderer | Proposed |
| [0017](./0017-backups-and-restore.md) | Backups: logical dumps with a tested restore now; managed point-in-time recovery from M7 | Proposed |
| [0018](./0018-syllabus-import-parsing-stays-in-process.md) | The syllabus import is parsed inside the API request, with added limits; untrusted documents go to a worker | **Accepted** |
| [0019](./0019-monitoring-stack-and-logging-rules.md) | Monitoring in practice: one log shape, never-log list, traces, metrics, opt-in local stack (extends 0010) | Proposed |
| [0020](./0020-review-workflow-bound-to-a-frozen-revision.md) | The review workflow acts on one frozen revision; a published version never changes | **Accepted** |
| [0021](./0021-offsite-backups-restic-to-cloudflare-r2.md) | Off-machine backups: restic (encrypted) to a Cloudflare R2 bucket, daily, including the pictures volume | **Accepted** |
| [0022](./0022-built-in-starter-syllabus.md) | A built-in starter syllabus (JEE Physics, Chemistry, Mathematics) ships with the app and is loaded through the import preview | Proposed |
| [0023](./0023-ai-keys-encryption-and-provider-access.md) | Coaching AI keys: AES-256-GCM with an outside master key, write-only; providers reached over plain HTTPS (refines 0009) | Proposed |
| [0024](./0024-untrusted-documents-parsed-only-in-a-sandboxed-worker.md) | Untrusted documents are parsed only in a sandboxed worker with a restricted database role (K-17) | **Accepted** |
| [0025](./0025-aws-single-host-with-rds.md) | Host on AWS, cost first: one small server for the containers, RDS for the database, S3 for files | Proposed |
| [0026](./0026-migration-rehearsal-on-a-template-copy.md) | New migrations are rehearsed on a template copy of the live database inside each deploy (K-19) | Proposed |
| [0027](./0027-platform-admin-two-factor.md) | Platform admins sign in with a second factor (TOTP), recovered by one-time codes or an operator command (B-12) | **Accepted** |
| [0028](./0028-legacy-word-files-converted-in-the-sandbox.md) | Old Word files (`.doc`) are converted to PDF by LibreOffice, only inside the sandbox, behind a flag (G-02) | **Accepted** |
| [0029](./0029-equations-converted-by-our-own-small-converter.md) | Equations from Word and the web are converted to LaTeX by our own small converter, after a 43-equation evaluation (D-06) | **Accepted** |
| [0030](./0030-concept-graph-edges-cycle-rule-merge-by-redirect.md) | Concept graph: prerequisite links, a loop-free rule kept by the database, and merge by redirect (C-07, C-08, C-09) | **Accepted** |
| [0031](./0031-embeddings-with-pgvector.md) | Embeddings: pgvector in the same database, the coaching's own key, and embedding models kept apart from the ones that answer (F-04, H-11) | **Accepted** |
| [0034](./0034-one-time-dataset-copy.md) | A one-time copy of a coaching's published dataset is read and written in two separate transactions, with no link left behind (A-08) | **Accepted** |
| [0035](./0035-question-extras-and-labels.md) | Labels, flags and working notes are "extras" kept outside the question's text (L-02, L-03) | **Accepted** |
| [0036](./0036-dataset-staging-and-nightly-deploys.md) | Temporary dataset access and optional nightly deployments (L-07, K-16, K-19) | **Proposed** |
| [0037](./0037-six-character-question-codes.md) | Question codes are 6 characters; existing questions are renumbered (D-11) | **Accepted** |
| [0038](./0038-word-papers-with-pandoc.md) | Word copies of a test paper are made by pandoc from the print page, with no file or network access (J-01) | **Accepted** |
