"""Page pictures get a stored size, for the storage dashboard (M13 13a, G-10).

Revision ID: 0067
Revises: 0066
Create Date: 2026-12-18

M13 design note §2 and §4 (13a). An original file has ``byte_size`` and a question picture has
one, but a page of an original had none: the dashboard could not say how much the pages take.

``ingest_pages.image_bytes`` is the size of everything kept for the page: its picture, its
thumbnail and its figure crops. The renderer fills it for new pages. **NULL means "not counted"**
(a page made before this migration), never zero; ``qbank measure-pages`` fills the old ones once by
reading the stored files. No grant changes: the sandbox role already inserts whole rows, and the
app role only reads.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0067"
down_revision: str | None = "0066"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE ingest_pages ADD COLUMN image_bytes bigint CHECK (image_bytes >= 0);")


def downgrade() -> None:
    op.execute("ALTER TABLE ingest_pages DROP COLUMN image_bytes;")
