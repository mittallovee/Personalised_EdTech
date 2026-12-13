"""A golden set has a kind of paper: printed, scanned, photo, handwritten (M9 9j, G-05).

Revision ID: 0055
Revises: 0054
Create Date: 2026-12-02

``qbank ingest-measure`` reports per kind, so a number for printed papers never hides a poor one
for handwriting. Existing sets are printed papers (that is what the M6 sets held). The column has
a constant default, so adding it rewrites nothing; the check is added without looking at the rows
and then validated in its own transaction.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0055"
down_revision: str | None = "0054"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE golden_sets ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'PRINTED';
        -- squawk-ignore ban-drop-constraint -- makes the statement safe to repeat
        ALTER TABLE golden_sets DROP CONSTRAINT IF EXISTS golden_sets_kind_ck;
        ALTER TABLE golden_sets ADD CONSTRAINT golden_sets_kind_ck
            CHECK (kind IN ('PRINTED', 'SCANNED', 'PHOTO', 'HANDWRITTEN', 'OTHER')) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("ALTER TABLE golden_sets VALIDATE CONSTRAINT golden_sets_kind_ck")


def downgrade() -> None:
    op.execute("""
        -- squawk-ignore ban-drop-constraint -- the column goes with it
        ALTER TABLE golden_sets DROP CONSTRAINT IF EXISTS golden_sets_kind_ck;
        -- squawk-ignore ban-drop-column -- undoing this migration
        ALTER TABLE golden_sets DROP COLUMN IF EXISTS kind;
    """)
