"""Value ranges and answer formula of a template question (Q-08).

Revision ID: 0061
Revises: 0060
Create Date: 2026-12-12

One row per template question. Coaching-owned with FORCE row-level security; the runtime role can
read, add and change, never delete.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0061"
down_revision: str | None = "0060"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE question_templates (
            organization_id uuid NOT NULL REFERENCES organizations (id),
            question_id     uuid NOT NULL,
            variables       jsonb NOT NULL,
            formula         text NOT NULL CHECK (length(formula) <= 200),
            updated_by      uuid NOT NULL REFERENCES users (id),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (organization_id, question_id),
            FOREIGN KEY (organization_id, question_id)
                REFERENCES question_masters (organization_id, id)
        );
        ALTER TABLE question_templates ENABLE ROW LEVEL SECURITY;
        ALTER TABLE question_templates FORCE ROW LEVEL SECURITY;
        CREATE POLICY question_templates_tenant ON question_templates FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON question_templates TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE question_templates;")
