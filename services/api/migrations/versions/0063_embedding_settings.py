"""The switch for Find similar: which model, the monthly cap and who is charged (M11 11b, F-04).

Revision ID: 0063
Revises: 0062
Create Date: 2026-12-12

M11 design note M11-D5, ADR-0031. One row per coaching, made when an admin first saves it.
Coaching-owned, so FORCE row-level security with the tenant policy (ADR-0005). The database keeps
the model in the same coaching, and refuses "on" without a model and someone to charge.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0063"
down_revision: str | None = "0062"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS ai_embedding_settings (
            organization_id uuid PRIMARY KEY REFERENCES organizations (id),
            enabled         boolean NOT NULL,
            model_id        uuid,
            monthly_cap_usd numeric(10, 2) NOT NULL
                CHECK (monthly_cap_usd >= 0 AND monthly_cap_usd <= 10000),
            charged_user_id uuid REFERENCES users (id),
            revision        integer NOT NULL DEFAULT 1,
            updated_by      uuid NOT NULL REFERENCES users (id),
            updated_at      timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (organization_id, model_id)
                REFERENCES ai_models (organization_id, id),
            CHECK (NOT enabled OR (model_id IS NOT NULL AND charged_user_id IS NOT NULL))
        );

        ALTER TABLE ai_embedding_settings ENABLE ROW LEVEL SECURITY;
        ALTER TABLE ai_embedding_settings FORCE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS ai_embedding_settings_tenant ON ai_embedding_settings;
        CREATE POLICY ai_embedding_settings_tenant ON ai_embedding_settings FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE ON ai_embedding_settings TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS ai_embedding_settings")
