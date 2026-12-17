"""Make variants: a person asks the AI for new questions that test the same idea (M11 11f, H-11).

Revision ID: 0066
Revises: 0065
Create Date: 2026-12-17

M11 design note §5 ("variant requests"), §8, M11-D9 and M11-D10.

- ``variant_requests``: one request of a person for up to 10 variants of one question, in groups
  of "how many, which format, which difficulty", with one instruction text; its state and totals.
  At most one request per question and person is going at a time (a partial unique index).
- ``variant_items``: one variant of a request (one model call each, M11-D9): its target, how it
  ended (proposed, dropped with a reason, failed), the proposed content and its cost, and later
  the draft created from it. Nothing here is the only copy of a question.

As built, variants are their own rows rather than ``ai_runs`` rows (the design note's sketch): a
variant has no question revision of its own to record, and the request is what the person sees.
Both tables are coaching-owned: FORCE row-level security with the tenant policy (ADR-0005).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0066"
down_revision: str | None = "0065"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS variant_requests (
            id                    uuid PRIMARY KEY,
            organization_id       uuid NOT NULL REFERENCES organizations (id),
            source_master_id      uuid NOT NULL,
            source_revision_id    uuid NOT NULL,
            source_revision       integer NOT NULL,
            source_version_number integer NOT NULL,
            requested_by          uuid NOT NULL REFERENCES users (id),
            model_ref             uuid NOT NULL,
            instruction           text NOT NULL DEFAULT '' CHECK (length(instruction) <= 500),
            groups                jsonb NOT NULL,
            prompt_version        text NOT NULL CHECK (length(prompt_version) <= 40),
            state                 text NOT NULL CHECK (state IN ('QUEUED', 'RUNNING', 'DONE',
                                      'PARTIAL', 'FAILED', 'CANCELLED')),
            proposed              integer NOT NULL DEFAULT 0,
            dropped               jsonb NOT NULL DEFAULT '{}'::jsonb,
            cost_usd              numeric(14, 6) NOT NULL DEFAULT 0,
            error_code            text CHECK (length(error_code) <= 60),
            created_at            timestamptz NOT NULL DEFAULT now(),
            finished_at           timestamptz,
            UNIQUE (organization_id, id),
            FOREIGN KEY (organization_id, source_master_id)
                REFERENCES question_masters (organization_id, id) ON DELETE CASCADE,
            FOREIGN KEY (organization_id, model_ref) REFERENCES ai_models (organization_id, id)
        );
        CREATE UNIQUE INDEX IF NOT EXISTS variant_requests_one_going
            ON variant_requests (organization_id, source_master_id, requested_by)
            WHERE state IN ('QUEUED', 'RUNNING');

        CREATE TABLE IF NOT EXISTS variant_items (
            organization_id     uuid NOT NULL REFERENCES organizations (id),
            request_id          uuid NOT NULL,
            item_no             integer NOT NULL CHECK (item_no BETWEEN 1 AND 10),
            question_type       text NOT NULL CHECK (length(question_type) <= 30),
            difficulty          integer CHECK (difficulty BETWEEN 1 AND 10),
            state               text NOT NULL CHECK (state IN
                                    ('PENDING', 'RUNNING', 'PROPOSED', 'DROPPED', 'FAILED',
                                     'APPLIED')),
            reason              text CHECK (length(reason) <= 60),
            content             jsonb,
            ledger_id           uuid,
            cost_usd            numeric(14, 6),
            created_question_id uuid,
            finished_at         timestamptz,
            PRIMARY KEY (organization_id, request_id, item_no),
            FOREIGN KEY (organization_id, request_id)
                REFERENCES variant_requests (organization_id, id) ON DELETE CASCADE
        );
    """)
    for table in ("variant_requests", "variant_items"):
        op.execute(f"""
            ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
            ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
            DROP POLICY IF EXISTS {table}_tenant ON {table};
            CREATE POLICY {table}_tenant ON {table} FOR ALL
                USING (organization_id = app_current_org())
                WITH CHECK (organization_id = app_current_org());
        """)
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON {table} TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS variant_items")
    op.execute("DROP TABLE IF EXISTS variant_requests")
