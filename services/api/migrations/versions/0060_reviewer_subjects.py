"""Which subjects' review items go to which reviewer (Q-07).

Revision ID: 0060
Revises: 0059
Create Date: 2026-12-12

One row per member and subject. Coaching-owned with FORCE row-level security. An assignment is
replaced by deleting and adding, so the runtime role may do both.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0060"
down_revision: str | None = "0059"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE reviewer_subjects (
            organization_id uuid NOT NULL REFERENCES organizations (id),
            user_id         uuid NOT NULL REFERENCES users (id),
            subject_id      uuid NOT NULL,
            PRIMARY KEY (organization_id, user_id, subject_id),
            FOREIGN KEY (organization_id, subject_id)
                REFERENCES taxonomy_nodes (organization_id, id)
        );
        ALTER TABLE reviewer_subjects ENABLE ROW LEVEL SECURITY;
        ALTER TABLE reviewer_subjects FORCE ROW LEVEL SECURITY;
        CREATE POLICY reviewer_subjects_tenant ON reviewer_subjects FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, DELETE ON reviewer_subjects TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE reviewer_subjects;")
