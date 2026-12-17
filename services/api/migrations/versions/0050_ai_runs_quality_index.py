"""An index for the AI quality table (M8 8h, H-16).

Revision ID: 0050
Revises: 0049
Create Date: 2026-12-02

The quality table reads a coaching's finished runs of one date range, grouped by operation. This
index lets it find them without reading every run. Built ``CONCURRENTLY`` (the table stays usable
while it is built), which Postgres only allows outside a transaction, hence the autocommit block.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0050"
down_revision: str | None = "0049"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS ai_runs_by_operation_and_time"
            " ON ai_runs (organization_id, operation, started_at)"
        )


def downgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("DROP INDEX CONCURRENTLY IF EXISTS ai_runs_by_operation_and_time")
