"""Two-model answer checks (Q-01).

Revision ID: 0059
Revises: 0048
Create Date: 2026-12-12

Numbered 0059 because 0049 to 0058 are taken by another branch still to be merged; whichever
merges second points its first ``down_revision`` at the other's last revision.

One row per check: the two SOLVE runs, the key at that time, what each answered, and whether a
reviewer has closed it. Coaching-owned with FORCE row-level security; the runtime role can add and
update (to close), never delete.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0059"
down_revision: str | None = "0048"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE answer_checks (
            id                   uuid PRIMARY KEY,
            organization_id      uuid NOT NULL REFERENCES organizations (id),
            question_id          uuid NOT NULL,
            question_revision_id uuid NOT NULL,
            question_revision    integer NOT NULL,
            requested_by         uuid NOT NULL REFERENCES users (id),
            run_a_id             uuid NOT NULL,
            run_b_id             uuid NOT NULL,
            outcome              text NOT NULL CHECK (outcome IN
                ('AGREES', 'DISAGREES', 'UNFINISHED')),
            detail               jsonb NOT NULL,
            resolved_by          uuid REFERENCES users (id),
            resolved_at          timestamptz,
            resolution_note      text CHECK (length(resolution_note) <= 1000),
            created_at           timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, id),
            FOREIGN KEY (organization_id, question_id)
                REFERENCES question_masters (organization_id, id),
            FOREIGN KEY (organization_id, run_a_id) REFERENCES ai_runs (organization_id, id),
            FOREIGN KEY (organization_id, run_b_id) REFERENCES ai_runs (organization_id, id)
        );
        CREATE INDEX answer_checks_open ON answer_checks (organization_id, created_at DESC)
            WHERE outcome = 'DISAGREES' AND resolved_at IS NULL;

        ALTER TABLE answer_checks ENABLE ROW LEVEL SECURITY;
        ALTER TABLE answer_checks FORCE ROW LEVEL SECURITY;
        CREATE POLICY answer_checks_tenant ON answer_checks FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON answer_checks TO {APP_ROLE};")


def downgrade() -> None:
    op.execute("DROP TABLE answer_checks;")
