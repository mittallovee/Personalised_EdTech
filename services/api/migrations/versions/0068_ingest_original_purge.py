"""Deleting an original for good: two marks on the file and the right to remove its pages (M13 13c).

Revision ID: 0068
Revises: 0067
Create Date: 2026-12-19

M13 design note §2, M13-D3 and D4. Deleting an original removes the file and every version of it,
its page pictures and its page text. The file's row stays, so the audit log, the counts and the
history of the questions made from it keep making sense.

- ``ingest_files.purge_requested_at``: an Owner or admin asked for the deletion. The file takes no
  new reading or retry from then on, and the request can be made again if the job did not finish.
- ``ingest_files.purged_at``: the job finished. The file, its pictures and its text are gone.
- The app role may set those two columns (and nothing else new on the file), and may delete the
  pages of a file: the job removes them in the same transaction that marks the file purged.

Both columns are NULL until used (no default), so adding them rewrites nothing.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0068"
down_revision: str | None = "0067"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute(f"""
        ALTER TABLE ingest_files
            ADD COLUMN purge_requested_at timestamptz,
            ADD COLUMN purged_at timestamptz;
        GRANT UPDATE (purge_requested_at, purged_at) ON ingest_files TO {APP_ROLE};
        GRANT DELETE ON ingest_pages TO {APP_ROLE};
    """)


def downgrade() -> None:
    op.execute(f"""
        REVOKE DELETE ON ingest_pages FROM {APP_ROLE};
        ALTER TABLE ingest_files DROP COLUMN purged_at, DROP COLUMN purge_requested_at;
    """)
