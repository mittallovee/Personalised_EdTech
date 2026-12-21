"""Extras: small named notes on a question, outside its text (M14 14c, L-02, M14-D4, M14-D5).

Revision ID: 0070
Revises: 0069

M14 design note section 5.

``question_extras`` holds one value per question and key: the registered labels (estimated time,
calculator use and so on), flags (``flag.*``) and free working notes (``src.*``, ``qc.*``,
``tmp.*``). They are kept **outside the revision** on purpose: changing a note does not freeze or
change the question's text, and a published question can be labelled without a correction.

Coaching-owned: FORCE row-level security with the tenant policy (ADR-0005). The key and size rules
are repeated here as checks so no code path can store a malformed one.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0070"
down_revision: str | None = "0069"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS question_extras (
            organization_id uuid NOT NULL REFERENCES organizations (id),
            master_id       uuid NOT NULL,
            key             text NOT NULL CHECK (length(key) <= 60
                                AND key ~ '^[a-z][a-z0-9_]*(\\.[a-z0-9_]+)*$'),
            value           jsonb NOT NULL CHECK (jsonb_typeof(value) <> 'null'
                                AND octet_length(value::text) <= 4096),
            source          text NOT NULL CHECK (source IN ('PERSON', 'LOADER', 'AI')),
            batch_id        uuid,
            set_by          uuid REFERENCES users (id),
            set_at          timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (organization_id, master_id, key),
            FOREIGN KEY (organization_id, master_id)
                REFERENCES question_masters (organization_id, id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS question_extras_by_key
            ON question_extras (organization_id, key);
        ALTER TABLE question_extras ENABLE ROW LEVEL SECURITY;
        ALTER TABLE question_extras FORCE ROW LEVEL SECURITY;
        DROP POLICY IF EXISTS question_extras_tenant ON question_extras;
        CREATE POLICY question_extras_tenant ON question_extras FOR ALL
            USING (organization_id = app_current_org())
            WITH CHECK (organization_id = app_current_org());
    """)
    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON question_extras TO {APP_ROLE}")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS question_extras")
