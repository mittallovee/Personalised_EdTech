"""Room for Find similar and variants: new operations, a model's kind, variant links (M11 11a).

Revision ID: 0062
Revises: 0058
Create Date: 2026-12-12

M11 design note section 5, ADR-0031 (F-04, H-11). Widening only; no existing row changes.

- ``ai_operation_settings.operation`` and ``ai_runs.operation`` also allow ``EMBED`` and
  ``VARIANTS``;
- ``ai_models`` gains ``kind`` (``CHAT`` or ``EMBEDDING``, from the provider's list) and the
  admin's correction ``overlay_kind``;
- ``question_links.kind`` also allows ``VARIANT``.

Each new check is added without looking at the existing rows first and then checked against them,
so no table is locked for the length of the check.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0062"
down_revision: str | None = "0058"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OPERATIONS = "'TAG', 'TRANSLATE', 'SOLVE', 'VERIFY'"
_NEW_OPERATIONS = f"{_OPERATIONS}, 'EMBED', 'VARIANTS'"
_KINDS = "'CHAT', 'EMBEDDING'"
_CHECKS = (
    ("ai_operation_settings", "ai_operation_settings_operation_check", "operation"),
    ("ai_runs", "ai_runs_operation_check", "operation"),
    ("question_links", "question_links_kind_check", "kind"),
)


def _replace(table: str, name: str, column: str, values: str) -> None:
    op.execute(f"""
        -- squawk-ignore ban-drop-constraint -- replaced in this transaction
        ALTER TABLE {table} DROP CONSTRAINT IF EXISTS {name};
        ALTER TABLE {table} ADD CONSTRAINT {name} CHECK ({column} IN ({values})) NOT VALID;
    """)


def _validate(checks: Sequence[tuple[str, str]]) -> None:
    with op.get_context().autocommit_block():  # reads are not blocked while the checks run
        for table, name in checks:
            op.execute(f"ALTER TABLE {table} VALIDATE CONSTRAINT {name}")


def upgrade() -> None:
    op.execute("""
        ALTER TABLE ai_models
            ADD COLUMN IF NOT EXISTS kind text NOT NULL DEFAULT 'CHAT',
            ADD COLUMN IF NOT EXISTS overlay_kind text;
    """)
    for column in ("kind", "overlay_kind"):
        _replace("ai_models", f"ai_models_{column}_check", column, _KINDS)
    for table, name, column in _CHECKS:
        values = "'TRANSLATION', 'VARIANT'" if column == "kind" else _NEW_OPERATIONS
        _replace(table, name, column, values)
    _validate(
        [("ai_models", f"ai_models_{c}_check") for c in ("kind", "overlay_kind")]
        + [(table, name) for table, name, _ in _CHECKS]
    )


def downgrade() -> None:
    op.execute("""
        DELETE FROM question_links WHERE kind = 'VARIANT';
        DELETE FROM ai_runs WHERE operation IN ('EMBED', 'VARIANTS');
        DELETE FROM ai_operation_settings WHERE operation IN ('EMBED', 'VARIANTS');
    """)
    for table, name, column in _CHECKS:
        values = "'TRANSLATION'" if column == "kind" else _OPERATIONS
        _replace(table, name, column, values)
    _validate([(table, name) for table, name, _ in _CHECKS])
    op.execute(
        "ALTER TABLE ai_models DROP COLUMN IF EXISTS kind, DROP COLUMN IF EXISTS overlay_kind"
    )
