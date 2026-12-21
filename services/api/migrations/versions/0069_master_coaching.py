"""The Master coaching: a mark on one coaching that the platform owner runs (M14 14a, L-01).

Revision ID: 0069
Revises: 0068
Create Date: 2026-12-21

M14 design note, M14-D1. The platform owner's own coaching, whose questions other coachings
copy from.

- ``organizations.is_master``: false for every coaching except at most one. A unique index allows
  only one true value, and a check says the Master is never suspended.
- The **app role can no longer write ``is_master``**: its table-wide insert and update right on
  ``organizations`` is replaced by rights on the listed columns only. The mark is made by the
  operator's command running as the table owner, never through the app.
- Existing rows are false (the default is a constant, so no table rewrite).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0069"
down_revision: str | None = "0068"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute(f"""
        ALTER TABLE organizations ADD COLUMN IF NOT EXISTS is_master boolean NOT NULL DEFAULT false;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE organizations DROP CONSTRAINT IF EXISTS organizations_master_active_ck;
        ALTER TABLE organizations
            ADD CONSTRAINT organizations_master_active_ck
                CHECK (NOT is_master OR status = 'ACTIVE') NOT VALID;
        REVOKE INSERT, UPDATE ON organizations FROM {APP_ROLE};
        GRANT INSERT (id, display_name, status, timezone, revision, created_at, updated_at)
            ON organizations TO {APP_ROLE};
        GRANT UPDATE (display_name, status, timezone, revision, updated_at)
            ON organizations TO {APP_ROLE};
    """)
    with op.get_context().autocommit_block():  # reads are not blocked while the check runs
        op.execute(
            "-- squawk-ignore prefer-robust-stmts -- a validate cannot be made repeatable\n"
            "ALTER TABLE organizations VALIDATE CONSTRAINT organizations_master_active_ck"
        )
        op.execute(
            "CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS organizations_one_master"
            " ON organizations (is_master) WHERE is_master"
        )


def downgrade() -> None:
    op.execute(f"""
        DROP INDEX IF EXISTS organizations_one_master;
        ALTER TABLE organizations DROP CONSTRAINT IF EXISTS organizations_master_active_ck;
        REVOKE INSERT, UPDATE ON organizations FROM {APP_ROLE};
        GRANT INSERT, UPDATE ON organizations TO {APP_ROLE};
        ALTER TABLE organizations DROP COLUMN IF EXISTS is_master;
    """)
