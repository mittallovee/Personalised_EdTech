# ADR-0031: Embeddings are stored with pgvector, made with the coaching's own key, and kept inside the tenant rules
- Status: **Accepted** (owner approved the M11 design note with all recommendations, M11-D1 to D10, 2026-12-12) · Date: 2026-12-12 · Requirements F-04, H-11 · Builds on [ADR-0005](./0005-tenant-isolation.md), [ADR-0009](./0009-ai-provider-abstraction.md) and [ADR-0023](./0023-ai-keys-encryption-and-provider-access.md)

## Context
"Find similar" (F-04) needs to compare the meaning of questions, not their words. That takes an **embedding** (a list of numbers a model computes from a text; close lists mean similar texts) for every question, stored and searched inside one coaching.

## Decision
1. **pgvector in the same PostgreSQL**, not a separate search service: the vectors then live under the same row-level security, backups and transactions as the questions. The column type is `halfvec(768)` (half precision, about 1.5 KB a question), added by the migration that makes the table (M11 11c).
2. **Version.** Amazon RDS for PostgreSQL 17.1 and later offers pgvector 0.8 ([AWS announcement](https://aws.amazon.com/about-aws/whats-new/2024/11/amazon-rds-for-postgresql-pgvector-080)); `halfvec` needs 0.7. Local development and CI use `pgvector/pgvector:0.8.6-pg17-trixie`: PostgreSQL 17 on the same Debian release as the `postgres:17` image it replaces, so an existing data volume keeps working. **Not yet checked on the live instance.** Migration 0064 (M11 11c) creates the extension and the table, so before deploying it run `SELECT * FROM pg_available_extensions WHERE name = 'vector'` on RDS; the deploy's migration rehearsal (K-19) also stops the deploy if the extension cannot be created.
3. **Creating the extension needs the database owner** (pgvector is not a "trusted" extension): locally the owner is a superuser, on RDS the master user that runs the migrations.
4. **Exact search first.** No approximate index until a measurement says it is needed (M11-D3).
5. **A second interface, `Embedder`**, next to `AIProvider` (ADR-0009): `embed(texts, model, dimensions)`. Only OpenAI and Google offer it here. Every answer is checked (exactly the asked count and size, finite numbers, not all zeros) before it is stored.
6. **The model catalogue gets a kind**, `CHAT` or `EMBEDDING`, from the provider's list, which an admin can correct. An embedding model can never be chosen to tag, solve, verify, translate, read documents or suggest links (`AI_MODEL_NOT_CHAT`).
7. **The coaching's own key** (ADR-0023). Question text goes to the provider the coaching chose; the screen that switches the feature on says so. Vectors and texts are never logged.

## Consequences
- Every place that runs PostgreSQL for this app (compose, CI, the off-site restore drill) needs the pgvector image once the table exists.
- Changing the vector size later is a new column and a re-embedding, never a silent change.
- No provider's model list says which sizes an embedding model can return, so the catalogue does not store them (the design note's `ai_models.dimensions` is left out). Each stored vector keeps its own model and size, and only like is compared with like.
