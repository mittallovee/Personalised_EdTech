"""Groups of files that belong together: a paper, its answer key and its solutions (M9 9f, G-07).

Revision ID: 0053
Revises: 0052
Create Date: 2026-12-02

M9 design note §5. A group is one paper and its related files. Each file is in at most one group,
with a **role** (``PAPER``, ``KEY``, ``SOLUTIONS``, ``MIXED``, ``OTHER``), who decided it (``AI``
from what the pages say, or a ``PERSON`` who corrected it) and the evidence in a sentence. A
person's decision is never overwritten by the AI. Groups and placements only add links: no upload,
page picture or reading is changed. Tenant tables like the others (forced row-level security,
composite keys).

``title_key`` is the cleaned paper title the AI joined files by; at most one AI group per title in a
coaching. A group a person made has none.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0053"
down_revision: str | None = "0052"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"
TABLES = ("ingest_groups", "ingest_group_files")


def upgrade() -> None:
    op.execute("""
        CREATE TABLE ingest_groups (
            id              uuid PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES organizations (id),
            label           text NOT NULL CHECK (char_length(label) BETWEEN 1 AND 200),
            title_key       text,
            source          text NOT NULL CHECK (source IN ('AI', 'PERSON')),
            created_by      uuid REFERENCES users (id),
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, id)
        );
        CREATE UNIQUE INDEX ingest_groups_one_per_title
            ON ingest_groups (organization_id, title_key) WHERE title_key IS NOT NULL;

        CREATE TABLE ingest_group_files (
            file_id         uuid PRIMARY KEY,
            organization_id uuid NOT NULL,
            group_id        uuid NOT NULL,
            role            text NOT NULL
                CHECK (role IN ('PAPER', 'KEY', 'SOLUTIONS', 'MIXED', 'OTHER')),
            source          text NOT NULL CHECK (source IN ('AI', 'PERSON')),
            evidence        text CHECK (evidence IS NULL OR char_length(evidence) <= 300),
            changed_by      uuid REFERENCES users (id),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, file_id) REFERENCES ingest_files (organization_id, id),
            FOREIGN KEY (organization_id, group_id) REFERENCES ingest_groups (organization_id, id)
        );
        CREATE INDEX ingest_group_files_by_group
            ON ingest_group_files (organization_id, group_id);
    """)
    for table in TABLES:
        op.execute(f"""
            ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
            ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
            CREATE POLICY {table}_tenant ON {table} FOR ALL
                USING (organization_id = app_current_org())
                WITH CHECK (organization_id = app_current_org());
        """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON {', '.join(TABLES)} TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("""
        DROP TABLE ingest_group_files;
        DROP TABLE ingest_groups;
    """)
