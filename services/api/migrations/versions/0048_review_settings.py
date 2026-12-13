"""Review settings of a coaching: the reviewer must differ from the submitter (M8 PR 8d-1).

Revision ID: 0048
Revises: 0047
Create Date: 2026-12-01

M8 design note §5 and §6.1 (E-03, decisions M8-D1 and M8-D2).

- ``review_settings``: one row per coaching, made on the first save. ``reviewer_must_differ`` is
  off until an Owner or admin turns it on; with it on, the person who submitted a version may not
  pass QC on it or approve it. ``revision`` is the ETag, so a save from a stale screen is refused.
- Coaching-owned: FORCE row-level security with the tenant policy. The runtime role can read, add
  and change the row, never delete it (a coaching turns the setting off instead).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0048"
down_revision: str | None = "0047"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE review_settings (
            organization_id      uuid PRIMARY KEY REFERENCES organizations (id),
            reviewer_must_differ boolean NOT NULL DEFAULT false,
            revision             integer NOT NULL DEFAULT 1,
            updated_by           uuid NOT NULL REFERENCES users (id),
            updated_at           timestamptz NOT NULL DEFAULT now()
        );
        ALTER TABLE review_settings ENABLE ROW LEVEL SECURITY;
        ALTER TABLE review_settings FORCE ROW LEVEL SECURITY;
        CREATE POLICY review_settings_tenant ON review_settings FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON review_settings TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE review_settings;")
