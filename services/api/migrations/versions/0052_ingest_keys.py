"""Answer keys and solutions read from pages: printed numbers and key entries (M9 9e, G-07).

Revision ID: 0052
Revises: 0051
Create Date: 2026-12-02

M9 design note §5. The page reading (prompt v2) now says what each page is (a page of questions, an
answer key, solutions), the printed number of each question, and, for key and solution pages, one
**entry** per line: the number, the answer or the solution. Nothing here changes a candidate's
content: a key entry is evidence kept beside the questions, never an answer written into one.

- ``ingest_run_pages``: what the page was (``page_kind``) and the paper's title or code if a header
  showed one (``paper_title``).
- ``ingest_candidates``: the number and section as printed, as text (``printed_number``,
  ``section``), for matching a candidate to a key entry later (9g).
- ``ingest_key_entries``: one line of a key or a solution page. A tenant table like the others:
  forced row-level security, composite keys; unique per ``(run, page, ordinal)`` so a retry never
  makes one twice.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0052"
down_revision: str | None = "0051"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        ALTER TABLE ingest_run_pages ADD COLUMN page_kind text, ADD COLUMN paper_title text;
        ALTER TABLE ingest_candidates ADD COLUMN printed_number text, ADD COLUMN section text;

        CREATE TABLE ingest_key_entries (
            id              uuid PRIMARY KEY,
            organization_id uuid NOT NULL,
            file_id         uuid NOT NULL,
            run_id          uuid NOT NULL,
            page_no         integer NOT NULL CHECK (page_no >= 1),
            ordinal         integer NOT NULL CHECK (ordinal >= 1),
            number          text NOT NULL CHECK (char_length(number) BETWEEN 1 AND 12),
            section         text CHECK (section IS NULL OR char_length(section) <= 40),
            answer_text     text CHECK (answer_text IS NULL OR char_length(answer_text) <= 200),
            solution_text   text
                CHECK (solution_text IS NULL OR char_length(solution_text) <= 6000),
            confidence      text NOT NULL CHECK (confidence IN ('HIGH', 'MEDIUM', 'LOW')),
            created_at      timestamptz NOT NULL DEFAULT now(),
            UNIQUE (run_id, page_no, ordinal),
            UNIQUE (organization_id, id),
            FOREIGN KEY (organization_id, run_id) REFERENCES ingest_runs (organization_id, id),
            FOREIGN KEY (organization_id, file_id) REFERENCES ingest_files (organization_id, id)
        );
        CREATE INDEX ingest_key_entries_by_file
            ON ingest_key_entries (organization_id, file_id, page_no, ordinal);

        ALTER TABLE ingest_key_entries ENABLE ROW LEVEL SECURITY;
        ALTER TABLE ingest_key_entries FORCE ROW LEVEL SECURITY;
        CREATE POLICY ingest_key_entries_tenant ON ingest_key_entries FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT ON ingest_key_entries TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("""
        DROP TABLE ingest_key_entries;
        ALTER TABLE ingest_candidates DROP COLUMN section, DROP COLUMN printed_number;
        ALTER TABLE ingest_run_pages DROP COLUMN paper_title, DROP COLUMN page_kind;
    """)
