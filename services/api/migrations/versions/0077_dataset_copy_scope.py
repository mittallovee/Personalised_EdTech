"""M14 14h (A-08, M14-D6): what one dataset copy takes.

The platform admin chooses subjects, chapters, question types and whether solutions travel; the
choice is kept with the copy and shown to both Owners with the counts before they decide.
Empty lists mean everything.

Revision ID: 0077
Revises: 0076
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0077"
down_revision: str | None = "0076"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TABLE dataset_copies ADD COLUMN scope jsonb NOT NULL DEFAULT '{}'::jsonb")


def downgrade() -> None:
    op.execute("ALTER TABLE dataset_copies DROP COLUMN scope")
