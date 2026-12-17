"""A candidate's pairing with a line of the answer key (M9 9g, G-07).

Revision ID: 0054
Revises: 0053
Create Date: 2026-12-02

M9 design note §5. Matching a candidate to a key line is a suggestion kept **beside** the candidate:
it is never written into the question's content. ``pairing`` says how the match went (``NONE``,
``MATCHED``, ``CONFLICT``, ``AMBIGUOUS``), ``key_entry_id`` is the line it found (if one),
and ``pairing_note`` says why in a sentence. The history of how a pairing changed is kept as
events on the candidate (the table that already exists), so a correction can be understood later.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0054"
down_revision: str | None = "0053"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE ingest_candidates
            ADD COLUMN IF NOT EXISTS pairing text NOT NULL DEFAULT 'NONE',
            ADD COLUMN IF NOT EXISTS key_entry_id uuid,
            ADD COLUMN IF NOT EXISTS pairing_note text;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE ingest_candidates DROP CONSTRAINT IF EXISTS ingest_cand_pairing_ck;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE ingest_candidates DROP CONSTRAINT IF EXISTS ingest_cand_pairing_note_ck;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE ingest_candidates DROP CONSTRAINT IF EXISTS ingest_cand_key_entry_fk;
        ALTER TABLE ingest_candidates
            ADD CONSTRAINT ingest_cand_pairing_ck
                CHECK (pairing IN ('NONE', 'MATCHED', 'CONFLICT', 'AMBIGUOUS')) NOT VALID,
            ADD CONSTRAINT ingest_cand_pairing_note_ck
                CHECK (pairing_note IS NULL OR char_length(pairing_note) <= 300) NOT VALID,
            ADD CONSTRAINT ingest_cand_key_entry_fk
                FOREIGN KEY (organization_id, key_entry_id)
                REFERENCES ingest_key_entries (organization_id, id) NOT VALID;
    """)
    with op.get_context().autocommit_block():  # reads are not blocked while the checks run
        for name in (
            "ingest_cand_pairing_ck",
            "ingest_cand_pairing_note_ck",
            "ingest_cand_key_entry_fk",
        ):
            op.execute(
                "-- squawk-ignore prefer-robust-stmts -- a validate cannot be made repeatable\n"
                f"ALTER TABLE ingest_candidates VALIDATE CONSTRAINT {name}"
            )


def downgrade() -> None:
    op.execute("""
        ALTER TABLE ingest_candidates
            DROP CONSTRAINT IF EXISTS ingest_cand_key_entry_fk,
            DROP CONSTRAINT IF EXISTS ingest_cand_pairing_note_ck,
            DROP CONSTRAINT IF EXISTS ingest_cand_pairing_ck;
        ALTER TABLE ingest_candidates
            DROP COLUMN IF EXISTS pairing_note,
            DROP COLUMN IF EXISTS key_entry_id,
            DROP COLUMN IF EXISTS pairing;
    """)
