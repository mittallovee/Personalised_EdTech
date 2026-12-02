"""Old Word files (.doc) are a kind of upload (M9 9a, G-02, ADR-0028).

Revision ID: 0051
Revises: 0050
Create Date: 2026-12-02

``ingest_files.kind`` is limited by a check. It gains ``DOC``. The new check is added without
looking at the existing rows first, then checked against them, so the table is not locked for the
length of the check (every row already satisfies it: it only allows one more value).
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0051"
down_revision: str | None = "0050"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD = "'PDF', 'DOCX', 'JPEG', 'PNG', 'WEBP', 'HEIC'"
_NEW = "'PDF', 'DOCX', 'DOC', 'JPEG', 'PNG', 'WEBP', 'HEIC'"


def upgrade() -> None:
    op.execute(f"""
        -- squawk-ignore ban-drop-constraint -- replaced in this transaction by a wider one
        ALTER TABLE ingest_files DROP CONSTRAINT IF EXISTS ingest_files_kind_check;
        ALTER TABLE ingest_files
            ADD CONSTRAINT ingest_files_kind_check CHECK (kind IN ({_NEW})) NOT VALID;
    """)
    with (
        op.get_context().autocommit_block()
    ):  # its own transaction: reads are not blocked meanwhile
        op.execute("ALTER TABLE ingest_files VALIDATE CONSTRAINT ingest_files_kind_check")


def downgrade() -> None:
    op.execute(f"""
        DELETE FROM ingest_files WHERE kind = 'DOC';
        ALTER TABLE ingest_files DROP CONSTRAINT IF EXISTS ingest_files_kind_check;
        ALTER TABLE ingest_files
            ADD CONSTRAINT ingest_files_kind_check CHECK (kind IN ({_OLD})) NOT VALID;
    """)  # noqa: S608 - fixed text
    with op.get_context().autocommit_block():
        op.execute("ALTER TABLE ingest_files VALIDATE CONSTRAINT ingest_files_kind_check")
