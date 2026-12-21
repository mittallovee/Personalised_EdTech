"""Family membership for the bank (M14 14d-2, L-06).

Revision ID: 0072
Revises: 0071

Run qbank reindex-bank after deploying the writer to fill existing rows.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0072"
down_revision: str | None = "0071"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE bank_index
            ADD COLUMN IF NOT EXISTS family_root_id uuid,
            ADD COLUMN IF NOT EXISTS origin varchar(12) NOT NULL DEFAULT 'ORIGINAL';

        -- squawk-ignore ban-drop-constraint -- allow retry after the validation boundary
        ALTER TABLE bank_index DROP CONSTRAINT IF EXISTS bank_origin_ck;
        ALTER TABLE bank_index ADD CONSTRAINT bank_origin_ck CHECK (
            origin IN ('ORIGINAL', 'MODIFIED', 'VARIANT', 'TRANSLATION')
        ) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("""
            -- squawk-ignore prefer-robust-stmts -- VALIDATE has no IF EXISTS form
            ALTER TABLE bank_index VALIDATE CONSTRAINT bank_origin_ck;
        """)
        # Both the page totals and the member list look up roots within one coaching.
        op.execute("""
            CREATE INDEX CONCURRENTLY IF NOT EXISTS bank_by_family
            ON bank_index (organization_id, family_root_id)
        """)


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS bank_by_family")
    op.execute("""
        ALTER TABLE bank_index DROP CONSTRAINT IF EXISTS bank_origin_ck;
        ALTER TABLE bank_index
            DROP COLUMN IF EXISTS origin,
            DROP COLUMN IF EXISTS family_root_id;
    """)
