"""Structure facts for the bank version (M14 14d-1, L-05).

Revision ID: 0071
Revises: 0070

After deploying the writer, use qbank reindex-bank to populate existing rows.
Migration 0029 grants the app access to the whole table.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0071"
down_revision: str | None = "0070"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE bank_index
            ADD COLUMN IF NOT EXISTS option_count integer,
            ADD COLUMN IF NOT EXISTS statement_count integer,
            ADD COLUMN IF NOT EXISTS list_rows integer,
            ADD COLUMN IF NOT EXISTS list_cols integer,
            ADD COLUMN IF NOT EXISTS has_picture boolean NOT NULL DEFAULT false,
            ADD COLUMN IF NOT EXISTS char_count integer NOT NULL DEFAULT 0;

        COMMENT ON COLUMN bank_index.option_count IS
            'Options including matching mappings, null if unknown or inapplicable.';
        COMMENT ON COLUMN bank_index.statement_count IS
            'Statements for multiple statement questions, null otherwise or if unknown.';
        COMMENT ON COLUMN bank_index.list_rows IS
            'Left items for matching, null otherwise or if unknown.';
        COMMENT ON COLUMN bank_index.list_cols IS
            'Right items for matching, null otherwise or if unknown.';
        COMMENT ON COLUMN bank_index.has_picture IS
            'An image block anywhere in the shown revision, including the solution.';
        COMMENT ON COLUMN bank_index.char_count IS
            'Characters in the normalized, capped bank search text including the solution.';

        -- squawk-ignore ban-drop-constraint -- allow retry after the validation boundary
        ALTER TABLE bank_index DROP CONSTRAINT IF EXISTS bank_structure_counts_ck;
        ALTER TABLE bank_index ADD CONSTRAINT bank_structure_counts_ck CHECK (
            option_count >= 0 AND statement_count >= 0 AND list_rows >= 0
            AND list_cols >= 0 AND char_count >= 0
        ) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("""
            -- squawk-ignore prefer-robust-stmts -- VALIDATE has no IF EXISTS form
            ALTER TABLE bank_index VALIDATE CONSTRAINT bank_structure_counts_ck;
        """)


def downgrade() -> None:
    op.execute("""
        ALTER TABLE bank_index DROP CONSTRAINT IF EXISTS bank_structure_counts_ck;
        ALTER TABLE bank_index
            DROP COLUMN IF EXISTS option_count,
            DROP COLUMN IF EXISTS statement_count,
            DROP COLUMN IF EXISTS list_rows,
            DROP COLUMN IF EXISTS list_cols,
            DROP COLUMN IF EXISTS has_picture,
            DROP COLUMN IF EXISTS char_count;
    """)
