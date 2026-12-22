"""Master dataset identities (M14 14f-1, L-07).

The target table depends on kind. Only the loader resolves the target, in the same
tenant transaction as its creation. Batch is provenance, never part of identity.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0073"
down_revision: str | None = "0072"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS dataset_ids (
            organization_id uuid NOT NULL REFERENCES organizations (id),
            kind text NOT NULL,
            source_id text NOT NULL,
            target_id uuid NOT NULL,
            batch_id integer NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (organization_id, kind, source_id)
        );
        -- squawk-ignore prefer-robust-stmts -- ENABLE and FORCE can be repeated safely
        ALTER TABLE dataset_ids ENABLE ROW LEVEL SECURITY;
        -- squawk-ignore prefer-robust-stmts -- ENABLE and FORCE can be repeated safely
        ALTER TABLE dataset_ids FORCE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS dataset_ids_tenant ON dataset_ids;
        CREATE POLICY dataset_ids_tenant ON dataset_ids FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
        GRANT SELECT, INSERT, UPDATE, DELETE ON dataset_ids TO qbank_app;
        -- squawk-ignore ban-drop-constraint -- allow retry after the validation boundary
        ALTER TABLE dataset_ids DROP CONSTRAINT IF EXISTS dataset_ids_kind_ck;
        ALTER TABLE dataset_ids ADD CONSTRAINT dataset_ids_kind_ck CHECK (
            kind IN ('SYLLABUS_NODE', 'CONCEPT', 'PASSAGE', 'ASSET', 'QUESTION')
        ) NOT VALID;
    """)
    with op.get_context().autocommit_block():
        op.execute("""
            -- squawk-ignore prefer-robust-stmts -- VALIDATE has no IF EXISTS form
            ALTER TABLE dataset_ids VALIDATE CONSTRAINT dataset_ids_kind_ck;
        """)


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS dataset_ids")
