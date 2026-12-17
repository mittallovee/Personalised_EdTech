"""Find similar: one embedding per question, and what embedding has cost this month (M11 11c, F-04).

Revision ID: 0064
Revises: 0063
Create Date: 2026-12-17

M11 design note §5 and §6, ADR-0031.

- ``CREATE EXTENSION vector`` (pgvector). It is not a "trusted" extension, so the migration runs as
  the database owner, as every migration does (locally a superuser, on RDS the master user).
- ``question_embeddings``: one row per question (the text the bank shows), its 768 numbers in half
  precision, the model that made them and a hash of the exact text, so an unchanged text is never
  embedded or paid for twice. Coaching-owned: FORCE row-level security with the tenant policy
  (ADR-0005). A deleted question loses its row (cascade). No vector index (M11-D3).
- ``ai_embedding_settings`` gains the month and the dollars spent in it, so the coaching's monthly
  cap (M11-D5) can be checked under the row's lock. Both nullable: no existing row changes.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0064"
down_revision: str | None = "0063"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("""
        CREATE TABLE IF NOT EXISTS question_embeddings (
            organization_id uuid NOT NULL REFERENCES organizations (id),
            master_id       uuid NOT NULL,
            text_hash       text NOT NULL CHECK (text_hash ~ '^[0-9a-f]{64}$'),
            model_ref       uuid NOT NULL,
            model_id        text NOT NULL CHECK (length(model_id) BETWEEN 1 AND 200),
            dimensions      integer NOT NULL CHECK (dimensions = 768),
            embedding       halfvec(768) NOT NULL,
            truncated       boolean NOT NULL,
            embedded_at     timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (organization_id, master_id),
            FOREIGN KEY (organization_id, master_id)
                REFERENCES question_masters (organization_id, id) ON DELETE CASCADE,
            FOREIGN KEY (organization_id, model_ref)
                REFERENCES ai_models (organization_id, id) ON DELETE CASCADE
        );

        ALTER TABLE question_embeddings ENABLE ROW LEVEL SECURITY;
        ALTER TABLE question_embeddings FORCE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS question_embeddings_tenant ON question_embeddings;
        CREATE POLICY question_embeddings_tenant ON question_embeddings FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());

        ALTER TABLE ai_embedding_settings
            ADD COLUMN IF NOT EXISTS spent_period date,
            ADD COLUMN IF NOT EXISTS spent_usd numeric(14, 6);
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON question_embeddings TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("""
        DROP TABLE IF EXISTS question_embeddings;
        ALTER TABLE ai_embedding_settings
            DROP COLUMN IF EXISTS spent_usd,
            DROP COLUMN IF EXISTS spent_period;
    """)
