"""One-time dataset copies between two coachings (M13 13f, A-08, M13-D6 and D7, ADR-0034).

Revision ID: 0076
Revises: 0075
Create Date: 2026-12-26

One row per copy: a platform admin asks, the source's Owner approves, the target's Owner
accepts, and a background job copies. The row is the platform's record of the batch, so it
names both coachings. Row-level security lets each of the two coachings see and change only the
copies it takes part in, and only a platform admin can create one. Nothing is ever deleted.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0076"
down_revision: str | None = "0075"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS dataset_copies (
            id uuid PRIMARY KEY,
            source_organization_id uuid NOT NULL REFERENCES organizations (id),
            target_organization_id uuid NOT NULL REFERENCES organizations (id),
            source_name text NOT NULL,
            target_name text NOT NULL,
            state text NOT NULL DEFAULT 'REQUESTED' CHECK (state IN (
                'REQUESTED', 'APPROVED', 'ACCEPTED', 'RUNNING', 'DONE', 'FAILED', 'DECLINED'
            )),
            requested_by uuid NOT NULL REFERENCES users (id),
            approved_by uuid REFERENCES users (id),
            accepted_by uuid REFERENCES users (id),
            declined_by uuid REFERENCES users (id),
            counts jsonb NOT NULL DEFAULT '{}'::jsonb,
            result jsonb NOT NULL DEFAULT '{}'::jsonb,
            failure text,
            revision integer NOT NULL DEFAULT 1,
            created_at timestamptz NOT NULL DEFAULT now(),
            approved_at timestamptz,
            accepted_at timestamptz,
            finished_at timestamptz,
            CHECK (source_organization_id <> target_organization_id)
        );
        CREATE INDEX IF NOT EXISTS dataset_copies_source_idx
            ON dataset_copies (source_organization_id, created_at DESC);
        CREATE INDEX IF NOT EXISTS dataset_copies_target_idx
            ON dataset_copies (target_organization_id, created_at DESC);
        ALTER TABLE dataset_copies ENABLE ROW LEVEL SECURITY;
        ALTER TABLE dataset_copies FORCE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS dataset_copies_read ON dataset_copies;
        CREATE POLICY dataset_copies_read ON dataset_copies FOR SELECT USING (
            app_is_platform()
            OR source_organization_id = app_current_org()
            OR target_organization_id = app_current_org()
        );
        DROP POLICY IF EXISTS dataset_copies_create ON dataset_copies;
        CREATE POLICY dataset_copies_create ON dataset_copies FOR INSERT
            WITH CHECK (app_is_platform());
        DROP POLICY IF EXISTS dataset_copies_change ON dataset_copies;
        CREATE POLICY dataset_copies_change ON dataset_copies FOR UPDATE USING (
            app_is_platform()
            OR source_organization_id = app_current_org()
            OR target_organization_id = app_current_org()
        ) WITH CHECK (
            app_is_platform()
            OR source_organization_id = app_current_org()
            OR target_organization_id = app_current_org()
        );
        GRANT SELECT, INSERT, UPDATE ON dataset_copies TO qbank_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS dataset_copies;")
