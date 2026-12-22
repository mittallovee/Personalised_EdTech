"""Quick tests (M14 14i, J-01 first slice): a saved paper and the exact versions it uses."""

from collections.abc import Sequence

from alembic import op

revision: str = "0074"
down_revision: str | None = "0073"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS quick_tests (
            id uuid PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES organizations (id),
            name text NOT NULL,
            seed bigint NOT NULL,
            spec jsonb NOT NULL,
            total_seconds integer NOT NULL,
            created_by uuid NOT NULL REFERENCES users (id),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, id)
        );
        CREATE TABLE IF NOT EXISTS quick_test_items (
            organization_id uuid NOT NULL,
            test_id uuid NOT NULL,
            position integer NOT NULL,
            master_id uuid NOT NULL,
            code text NOT NULL,
            version_id uuid NOT NULL,
            revision_id uuid NOT NULL,
            question_type text NOT NULL,
            marks_correct integer NOT NULL,
            marks_wrong integer NOT NULL,
            PRIMARY KEY (test_id, position),
            FOREIGN KEY (organization_id, test_id)
                REFERENCES quick_tests (organization_id, id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS quick_tests_org_created_idx
            ON quick_tests (organization_id, created_at DESC);
    """)
    for table in ("quick_tests", "quick_test_items"):
        op.execute(f"""
            ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
            ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
            DROP POLICY IF EXISTS {table}_tenant ON {table};
            CREATE POLICY {table}_tenant ON {table} FOR ALL
                USING (organization_id = app_current_org())
                WITH CHECK (organization_id = app_current_org());
            GRANT SELECT, INSERT, UPDATE, DELETE ON {table} TO qbank_app;
        """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS quick_test_items; DROP TABLE IF EXISTS quick_tests;")
