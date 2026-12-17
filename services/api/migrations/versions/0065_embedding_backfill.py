"""Find similar: preparing the whole bank at once, and stopping it (M11 11e, F-04).

Revision ID: 0065
Revises: 0064
Create Date: 2026-12-17

M11 design note §6 ("Backfill"). The coaching's settings row says which preparation run is going
(``backfill_run``), when it started and ended, and why it stopped early (a cap, a budget, a
refused key), so the screen can show it and a cancel is one update. Nullable: no row changes.
The variant requests the design note gave 0065 therefore take 0066.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0065"
down_revision: str | None = "0064"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE ai_embedding_settings
            ADD COLUMN IF NOT EXISTS backfill_run uuid,
            ADD COLUMN IF NOT EXISTS backfill_started_at timestamptz,
            ADD COLUMN IF NOT EXISTS backfill_finished_at timestamptz,
            ADD COLUMN IF NOT EXISTS backfill_problem text;
    """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE ai_embedding_settings
            DROP COLUMN IF EXISTS backfill_problem,
            DROP COLUMN IF EXISTS backfill_finished_at,
            DROP COLUMN IF EXISTS backfill_started_at,
            DROP COLUMN IF EXISTS backfill_run;
    """)
