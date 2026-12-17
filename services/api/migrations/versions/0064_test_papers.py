"""Test Builder (J-01): tenant drafts and immutable published papers.

Revision ID: 0064
Revises: 0062
"""

from alembic import op

revision = "0064"
down_revision = "0062"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE test_papers (
            id uuid PRIMARY KEY,
            organization_id uuid NOT NULL REFERENCES organizations (id),
            created_by uuid NOT NULL REFERENCES users (id),
            draft jsonb NOT NULL,
            pins jsonb NOT NULL,
            revision integer NOT NULL CHECK (revision > 0),
            latest_version integer NOT NULL CHECK (latest_version >= 0),
            last_published_revision integer,
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (organization_id, id)
        );
        CREATE INDEX test_papers_recent ON test_papers (organization_id, updated_at DESC, id DESC);
        ALTER TABLE test_papers ENABLE ROW LEVEL SECURITY;
        ALTER TABLE test_papers FORCE ROW LEVEL SECURITY;
        CREATE POLICY test_papers_tenant ON test_papers FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
        GRANT SELECT, INSERT, UPDATE ON test_papers TO qbank_app;

        CREATE TABLE test_paper_versions (
            organization_id uuid NOT NULL,
            paper_id uuid NOT NULL,
            number integer NOT NULL CHECK (number > 0),
            published_by uuid NOT NULL REFERENCES users (id),
            published_at timestamptz NOT NULL DEFAULT now(),
            hash text NOT NULL CHECK (char_length(hash) = 64),
            snapshot jsonb NOT NULL,
            PRIMARY KEY (paper_id, number),
            FOREIGN KEY (organization_id, paper_id)
                REFERENCES test_papers (organization_id, id)
        );
        ALTER TABLE test_paper_versions ENABLE ROW LEVEL SECURITY;
        ALTER TABLE test_paper_versions FORCE ROW LEVEL SECURITY;
        CREATE POLICY test_paper_versions_tenant ON test_paper_versions FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
        GRANT SELECT, INSERT ON test_paper_versions TO qbank_app;
    """)


def downgrade() -> None:
    op.execute("DROP TABLE test_paper_versions; DROP TABLE test_papers;")
