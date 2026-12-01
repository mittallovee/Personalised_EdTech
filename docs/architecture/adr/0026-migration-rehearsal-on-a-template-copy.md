# ADR-0026: Rehearse new migrations on a template copy of the live database, inside each deploy (K-19)
- Status: **Proposed** (Claude, 2026-11-30; the owner accepts or changes it) · Date: 2026-11-30
- Implements K-19 for the AWS set-up of [ADR-0025](./0025-aws-single-host-with-rds.md); operations: [migration-rehearsal.md](../../operations/migration-rehearsal.md)

## Context
K-19 asks for "a staging rehearsal of database migrations on a copy of real-shaped data" before each production migration. On
the AWS server, `docker compose up` runs `alembic upgrade head` on the live database straight away. A migration that fails half-way,
takes too long or weakens row-level security (tenant isolation) would only be found on the live data.

There is no separate staging set-up: ADR-0025 chose one small server and one small database to keep the cost about US$22 a month.
The ways to get a copy:

| Option | Cost and time | Problem |
|---|---|---|
| A second RDS instance restored from a snapshot | A few cents and 10 to 20 minutes per rehearsal | Slow. The server would need the right to create and delete database instances, or the owner does it by hand in CloudShell each time |
| `pg_dump` the live database, restore the copy | Free | Every tenant table forces row-level security, so a dump needs a role that bypasses it. Whether the RDS admin can is still unknown (aws-backups.md) |
| `CREATE DATABASE copy TEMPLATE live` in the same RDS instance | Free; seconds for a small database | PostgreSQL copies only while nobody else is connected to the live database |

## Decision
- **Copy with `CREATE DATABASE ... TEMPLATE`.** It copies files, so every row comes along whatever row-level security says, and the
  data never leaves the database server. The admin role owns the `qbank` database, which is what PostgreSQL requires.
- **Inside every deploy, only when the code brings new migrations.** `deploy.sh` builds the new images, then runs
  `qbank rehearse-migrations --check`. If new migrations are waiting, it pauses the app (`api`, `worker`, `ingest-worker`; the web
  pages stay up and show errors for those seconds), and `qbank rehearse-migrations` does four things:
  1. copies the database;
  2. runs the new migrations on the copy, as the same admin role that will run them for real;
  3. checks that the copy is at the code's latest revision, that no table lost row-level security, and that every table with an
     `organization_id` is still isolated (the rule of `test_every_tenant_table_is_isolated.py`, which now shares its list of
     exceptions);
  4. drops the copy.

  On a pass the deploy continues and `up` migrates the live database. On a failure the old version is started again and the live
  database is unchanged.
- The rehearsal prints **how long the migrations took on the copy**: the live database will take about as long, which tells the
  owner how long the site is unavailable during the real migration.
- `deploy.sh --skip-rehearsal` skips it, **for an emergency fix only**.

## Consequences
+ Every production migration is first run on the real data, under the real role, on the real server: no staging environment to pay for or keep in step.
+ Problems that only show on real data (a constraint that old rows break, a slow backfill) are found before the live database is touched.
− Deploys that bring migrations pause the API for the copy (seconds now; it grows with the database). If that becomes too long, move to
  the snapshot option above.
− The copy needs free database storage about as large as the database. RDS storage autoscaling (up to three times, `rds.tf`) covers a small database.
− Row counts are not compared: without a role that bypasses row-level security, the admin cannot count a coaching's rows. The check is
  about structure and protections, not data.
− Not yet proved on RDS: that its admin may copy the database (it owns it, so it should). The first deploy that brings a migration
  shows it. If the copy is refused, the deploy stops with the reason, and nothing live is changed.
