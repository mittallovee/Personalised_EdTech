"""Question codes become 6 characters; existing questions are renumbered (ADR-0037, D-11).

Revision ID: 0075
Revises: 0074
Create Date: 2026-12-25

- Every question with an 8-character code gets a new random 6-character one, from the same
  alphabet. The old code is kept in ``question_masters.previous_code``.
- Old codes stay in ``public_codes``, so they are never given to anything else. The check on that
  table therefore accepts both lengths.
- The copies of the code (the bank index and saved quick tests) follow. Audit events and
  notifications keep what was written at the time.

Row-level security stays on: the block acts in one coaching at a time, as the app does.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0075"
down_revision: str | None = "0074"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# The first six bytes of a version 4 UUID are all random, and 32 divides 256 evenly, so every
# character is equally likely. The alphabet is the one in ``core/codes.py``.
_RENUMBER = """
DO $$
DECLARE
    coaching record;
    question record;
    fresh text;
    bytes bytea;
    letters constant text := '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
BEGIN
    PERFORM set_config('app.is_platform', 'true', true);
    FOR coaching IN SELECT id FROM organizations LOOP
        PERFORM set_config('app.org_id', coaching.id::text, true);
        FOR question IN
            SELECT id, code FROM question_masters
            WHERE organization_id = coaching.id AND length(code) = 8
        LOOP
            LOOP
                bytes := uuid_send(gen_random_uuid());
                SELECT string_agg(
                        substr(letters, get_byte(bytes, i) % 32 + 1, 1), '' ORDER BY i)
                    INTO fresh FROM generate_series(0, 5) AS i;
                INSERT INTO public_codes (code, entity_type, organization_id)
                    VALUES (fresh, 'question', coaching.id) ON CONFLICT (code) DO NOTHING;
                EXIT WHEN FOUND;
            END LOOP;
            UPDATE question_masters SET previous_code = question.code, code = fresh
                WHERE id = question.id;
        END LOOP;
        UPDATE bank_index b SET code = m.code FROM question_masters m
            WHERE b.organization_id = coaching.id AND m.id = b.master_id AND b.code <> m.code;
        UPDATE quick_test_items t SET code = m.code FROM question_masters m
            WHERE t.organization_id = coaching.id AND m.id = t.master_id AND t.code <> m.code;
    END LOOP;
    PERFORM set_config('app.org_id', '', true);
    PERFORM set_config('app.is_platform', '', true);
END $$;
"""

_RESTORE = """
DO $$
DECLARE
    coaching record;
BEGIN
    PERFORM set_config('app.is_platform', 'true', true);
    FOR coaching IN SELECT id FROM organizations LOOP
        PERFORM set_config('app.org_id', coaching.id::text, true);
        UPDATE question_masters SET code = previous_code
            WHERE organization_id = coaching.id AND previous_code IS NOT NULL;
        UPDATE bank_index b SET code = m.code FROM question_masters m
            WHERE b.organization_id = coaching.id AND m.id = b.master_id AND b.code <> m.code;
        UPDATE quick_test_items t SET code = m.code FROM question_masters m
            WHERE t.organization_id = coaching.id AND m.id = t.master_id AND t.code <> m.code;
    END LOOP;
    PERFORM set_config('app.org_id', '', true);
    PERFORM set_config('app.is_platform', '', true);
END $$;
"""


def upgrade() -> None:
    op.execute("""
        ALTER TABLE question_masters ADD COLUMN IF NOT EXISTS previous_code text;
        -- squawk-ignore ban-drop-constraint -- replaced in this transaction by a wider one
        ALTER TABLE public_codes DROP CONSTRAINT IF EXISTS public_codes_code_check;
        -- squawk-ignore ban-drop-constraint -- not there yet: only so that a rerun works
        ALTER TABLE public_codes DROP CONSTRAINT IF EXISTS public_codes_code_format_ck;
        ALTER TABLE public_codes
            ADD CONSTRAINT public_codes_code_format_ck
                CHECK (code ~ '^[0-9A-HJKMNP-TV-Z]{6}([0-9A-HJKMNP-TV-Z]{2})?$') NOT VALID;
    """)
    op.execute(_RENUMBER)
    with op.get_context().autocommit_block():  # reads are not blocked while the check runs
        op.execute(
            "-- squawk-ignore prefer-robust-stmts -- a validate cannot be made repeatable\n"
            "ALTER TABLE public_codes VALIDATE CONSTRAINT public_codes_code_format_ck"
        )


def downgrade() -> None:
    # The 6-character codes stay reserved, so the old check comes back without rechecking rows.
    op.execute(_RESTORE)
    op.execute("""
        -- squawk-ignore ban-drop-constraint -- undoing this migration
        ALTER TABLE public_codes DROP CONSTRAINT IF EXISTS public_codes_code_format_ck;
        ALTER TABLE public_codes
            ADD CONSTRAINT public_codes_code_check
                CHECK (code ~ '^[0-9A-HJKMNP-TV-Z]{8}$') NOT VALID;
        -- squawk-ignore ban-drop-column -- undoing this migration
        ALTER TABLE question_masters DROP COLUMN IF EXISTS previous_code;
    """)
