"""Runs of "Suggest links": one AI reading of one discipline's concepts (M10 10d, C-07, M10-D6).

Revision ID: 0058
Revises: 0057
Create Date: 2026-12-07

M10 design note §5 and §7. One press of "Suggest links" is a *run* for one discipline (all the
subject nodes of the same name, Physics of every class). Its concepts are cut into *batches* when
the run starts, in a fixed order, so a crashed or restarted worker carries on with the batches not
yet done and never asks for one twice (a batch's ledger id is its budget reservation, as for the
pages of an uploaded document). Not ``ai_runs``: those belong to one question.

- the run records who pressed the button (their budget pays), the model, the exact wording
  (version and hash), what it was estimated to cost at most, what it did cost, and how many links
  it proposed and dropped for each reason;
- only one run per discipline per coaching may be running at a time;
- ``concept_edges.run_id`` now points at the run that proposed the link.

Coaching-owned, so FORCE row-level security with the tenant policy (ADR-0005).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0058"
down_revision: str | None = "0057"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"
TABLES = ("concept_link_runs", "concept_link_batches")


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS concept_link_runs (
            id              uuid PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES organizations (id),
            discipline      text NOT NULL CHECK (char_length(discipline) BETWEEN 1 AND 400),
            subject_id      uuid NOT NULL,
            requested_by    uuid NOT NULL REFERENCES users (id),
            model_ref       uuid NOT NULL,
            prompt_version  text NOT NULL,
            prompt_hash     text NOT NULL,
            state           text NOT NULL DEFAULT 'RUNNING'
                CHECK (state IN ('RUNNING', 'DONE', 'PARTIAL', 'FAILED', 'CANCELLED')),
            concepts_total  integer NOT NULL CHECK (concepts_total >= 0),
            batches_total   integer NOT NULL CHECK (batches_total >= 0),
            batches_done    integer NOT NULL DEFAULT 0,
            batches_failed  integer NOT NULL DEFAULT 0,
            estimate_usd    numeric(12, 6),
            cost_usd        numeric(12, 6) NOT NULL DEFAULT 0,
            proposed        integer NOT NULL DEFAULT 0,
            dropped         jsonb NOT NULL DEFAULT '{}'::jsonb,
            error_code      text,
            started_at      timestamptz NOT NULL DEFAULT now(),
            finished_at     timestamptz,
            UNIQUE (organization_id, id),
            FOREIGN KEY (organization_id, subject_id)
                REFERENCES taxonomy_nodes (organization_id, id)
        );
        CREATE INDEX IF NOT EXISTS concept_link_runs_by_start
            ON concept_link_runs (organization_id, started_at DESC);
        -- One run at a time per discipline: two at once would propose the same links twice.
        CREATE UNIQUE INDEX IF NOT EXISTS concept_link_runs_one_running
            ON concept_link_runs (organization_id, discipline) WHERE state = 'RUNNING';

        CREATE TABLE IF NOT EXISTS concept_link_batches (
            id              uuid PRIMARY KEY,
            organization_id uuid NOT NULL,
            run_id          uuid NOT NULL,
            batch_no        integer NOT NULL CHECK (batch_no >= 1),
            concept_ids     uuid[] NOT NULL CHECK (cardinality(concept_ids) BETWEEN 1 AND 100),
            state           text NOT NULL DEFAULT 'PENDING'
                CHECK (state IN ('PENDING', 'RUNNING', 'DONE', 'FAILED')),
            ledger_id       uuid,
            error_code      text,
            proposed        integer NOT NULL DEFAULT 0,
            dropped         jsonb NOT NULL DEFAULT '{}'::jsonb,
            cost_usd        numeric(12, 6),
            started_at      timestamptz,
            finished_at     timestamptz,
            UNIQUE (run_id, batch_no),
            FOREIGN KEY (organization_id, run_id)
                REFERENCES concept_link_runs (organization_id, id)
        );
    """)
    for table in TABLES:
        op.execute(f"""
            -- squawk-ignore prefer-robust-stmts -- turning RLS on twice changes nothing
            ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
            -- squawk-ignore prefer-robust-stmts -- turning RLS on twice changes nothing
            ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
            DROP POLICY IF EXISTS {table}_tenant ON {table};
            CREATE POLICY {table}_tenant ON {table} FOR ALL
                USING (organization_id = app_current_org())
                WITH CHECK (organization_id = app_current_org());
        """)
    # Runs and batches are never deleted: a run is the record of what the AI was asked and paid for.
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON {', '.join(TABLES)} TO {APP_ROLE}")
    # The links a run proposed point at it. NOT VALID then VALIDATE: no long lock on the table.
    op.execute("""
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE concept_edges DROP CONSTRAINT IF EXISTS concept_edges_run_fk;
        ALTER TABLE concept_edges ADD CONSTRAINT concept_edges_run_fk
            FOREIGN KEY (organization_id, run_id)
            REFERENCES concept_link_runs (organization_id, id) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("ALTER TABLE concept_edges VALIDATE CONSTRAINT concept_edges_run_fk")


def downgrade() -> None:
    op.execute("""
        -- squawk-ignore ban-drop-constraint -- undoing this migration
        ALTER TABLE concept_edges DROP CONSTRAINT IF EXISTS concept_edges_run_fk;
        UPDATE concept_edges SET run_id = NULL WHERE run_id IS NOT NULL;
        DROP TABLE IF EXISTS concept_link_batches;
        DROP TABLE IF EXISTS concept_link_runs;
    """)
