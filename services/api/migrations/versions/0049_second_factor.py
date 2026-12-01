"""Second factor for platform admins: sealed TOTP secret, recovery codes, verified sessions (8a).

Revision ID: 0049
Revises: 0047
Create Date: 2026-12-01

M8 design note §5 and §6.3, ADR-0027. Number 0049 is the cloud session's under the owner's split
of M8 (the local session takes 0048 for the review settings table, 8d; H-16's index is 0050).
Until 0048 is merged, this migration's parent is 0047, so the chain is still a single line here.
**Whichever of the two is merged second must change its ``down_revision`` to the other**
(this one to ``"0048"``); until then Alembic would report two heads.

Security model, the same as ``password_credentials`` (migration 0002):
- ``user_second_factors`` and ``user_recovery_codes`` are not coaching-owned. Row-level security is
  on with **no policy** (deny all) and the runtime role has **no privilege** on them. The only
  way in is a handful of narrow ``auth_*`` functions (SECURITY DEFINER, owned by the migration role,
  executable by the runtime role only). A bug or injection in a route cannot list secrets.
- The secret is stored sealed (AES-256-GCM, master key outside the database); recovery codes only as
  SHA-256 hashes (they are 79 random bits, so a fast hash is enough).
- ``sessions.second_factor_at`` says "a second factor was checked for this session". The runtime
  role may no longer write that column: its INSERT and UPDATE rights on ``sessions`` become
  column-by-column and leave it out. Only the functions below set it, after a code was accepted.
- The functions work only for a user who has a platform role until a later decision widens it.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0049"
down_revision: str | None = "0047"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

APP_ROLE = "qbank_app"

NEW_FUNCTIONS = (
    "auth_second_factor_get(uuid)",
    "auth_second_factor_begin(uuid, bytea, bytea, text)",
    "auth_second_factor_confirm(uuid, uuid, bigint, text[])",
    "auth_second_factor_accept(uuid, uuid, bigint)",
    "auth_second_factor_register_failure(uuid, integer, interval)",
    "auth_recovery_code_use(uuid, uuid, text)",
    "auth_recovery_codes_replace(uuid, text[])",
)


def upgrade() -> None:
    op.execute("""
        CREATE TABLE user_second_factors (
            user_id         uuid PRIMARY KEY REFERENCES users (id),
            ciphertext      bytea NOT NULL,
            nonce           bytea NOT NULL,
            key_id          text NOT NULL CHECK (key_id ~ '^[a-z0-9_-]{1,20}$'),
            confirmed_at    timestamptz,
            last_used_step  bigint NOT NULL DEFAULT 0,
            failed_attempts integer NOT NULL DEFAULT 0,
            locked_until    timestamptz,
            created_at      timestamptz NOT NULL DEFAULT now(),
            updated_at      timestamptz NOT NULL DEFAULT now()
        );

        CREATE TABLE user_recovery_codes (
            user_id    uuid NOT NULL REFERENCES users (id),
            code_hash  text NOT NULL CHECK (code_hash ~ '^[0-9a-f]{64}$'),
            used_at    timestamptz,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY (user_id, code_hash)
        );

        ALTER TABLE user_second_factors ENABLE ROW LEVEL SECURITY;  -- no policies: deny all
        ALTER TABLE user_recovery_codes ENABLE ROW LEVEL SECURITY;  -- no policies: deny all

        ALTER TABLE sessions ADD COLUMN second_factor_at timestamptz;
    """)

    # The session lookup now also says whether a second factor was checked.
    op.execute("""
        -- squawk-ignore ban-drop-function -- recreated at once, same name, same columns plus one
        DROP FUNCTION auth_find_session(text);

        CREATE FUNCTION auth_find_session(p_token_hash text)
        RETURNS TABLE (id uuid, user_id uuid, csrf_token_hash text,
                       acting_organization_id uuid, last_seen_at timestamptz,
                       idle_expires_at timestamptz, absolute_expires_at timestamptz,
                       revoked_at timestamptz, second_factor_at timestamptz)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
            SELECT s.id, s.user_id, s.csrf_token_hash, s.acting_organization_id, s.last_seen_at,
                   s.idle_expires_at, s.absolute_expires_at, s.revoked_at, s.second_factor_at
            FROM sessions s
            WHERE s.token_hash = p_token_hash
        $$;
    """)

    op.execute("""
        CREATE FUNCTION auth_second_factor_get(p_user_id uuid)
        RETURNS TABLE (ciphertext bytea, nonce bytea, key_id text, confirmed_at timestamptz,
                       last_used_step bigint, failed_attempts integer, locked_until timestamptz,
                       recovery_remaining integer)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
            SELECT f.ciphertext, f.nonce, f.key_id, f.confirmed_at, f.last_used_step,
                   f.failed_attempts, f.locked_until,
                   (SELECT count(*)::integer FROM user_recovery_codes c
                     WHERE c.user_id = f.user_id AND c.used_at IS NULL)
            FROM user_second_factors f
            WHERE f.user_id = p_user_id
        $$;

        -- Start (or restart, until it is confirmed) an enrolment. False: not a platform admin, or
        -- a confirmed factor exists (it is never overwritten; the operator command removes it).
        CREATE FUNCTION auth_second_factor_begin(
            p_user_id uuid, p_ciphertext bytea, p_nonce bytea, p_key_id text)
        RETURNS boolean
        LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM platform_roles WHERE user_id = p_user_id) THEN
                RETURN false;
            END IF;
            INSERT INTO user_second_factors (user_id, ciphertext, nonce, key_id)
            VALUES (p_user_id, p_ciphertext, p_nonce, p_key_id)
            ON CONFLICT (user_id) DO UPDATE
                SET ciphertext = excluded.ciphertext, nonce = excluded.nonce,
                    key_id = excluded.key_id, last_used_step = 0, failed_attempts = 0,
                    locked_until = NULL, updated_at = now()
                WHERE user_second_factors.confirmed_at IS NULL;
            RETURN FOUND;
        END
        $$;

        -- Switch the factor on after the first code was right, store the recovery code hashes, and
        -- mark the session verified. The step is burned so that code cannot sign in again.
        CREATE FUNCTION auth_second_factor_confirm(
            p_user_id uuid, p_session_id uuid, p_step bigint, p_code_hashes text[])
        RETURNS boolean
        LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
        BEGIN
            UPDATE user_second_factors
               SET confirmed_at = now(), last_used_step = p_step, failed_attempts = 0,
                   locked_until = NULL, updated_at = now()
             WHERE user_id = p_user_id AND confirmed_at IS NULL
               AND (locked_until IS NULL OR locked_until <= now());
            IF NOT FOUND THEN
                RETURN false;
            END IF;
            DELETE FROM user_recovery_codes WHERE user_id = p_user_id;
            INSERT INTO user_recovery_codes (user_id, code_hash)
                SELECT p_user_id, h FROM unnest(p_code_hashes) AS h;
            UPDATE sessions SET second_factor_at = now()
             WHERE id = p_session_id AND user_id = p_user_id AND revoked_at IS NULL;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'no live session for this user' USING ERRCODE = 'P0002';
            END IF;
            RETURN true;
        END
        $$;

        -- A right code at sign-in: burn its step (a step at or before the last one is refused, so
        -- a code cannot be replayed) and mark the session verified, in one transaction.
        CREATE FUNCTION auth_second_factor_accept(
            p_user_id uuid, p_session_id uuid, p_step bigint)
        RETURNS boolean
        LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
        BEGIN
            UPDATE user_second_factors
               SET last_used_step = p_step, failed_attempts = 0, locked_until = NULL,
                   updated_at = now()
             WHERE user_id = p_user_id AND confirmed_at IS NOT NULL AND last_used_step < p_step
               AND (locked_until IS NULL OR locked_until <= now());
            IF NOT FOUND THEN
                RETURN false;
            END IF;
            UPDATE sessions SET second_factor_at = now()
             WHERE id = p_session_id AND user_id = p_user_id AND revoked_at IS NULL;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'no live session for this user' USING ERRCODE = 'P0002';
            END IF;
            RETURN true;
        END
        $$;

        CREATE FUNCTION auth_second_factor_register_failure(
            p_user_id uuid, p_max_failures integer, p_lock_for interval)
        RETURNS void
        LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
            UPDATE user_second_factors
               SET failed_attempts = failed_attempts + 1,
                   locked_until = CASE WHEN failed_attempts + 1 >= p_max_failures
                                       THEN now() + p_lock_for ELSE locked_until END,
                   updated_at = now()
             WHERE user_id = p_user_id
        $$;

        -- Use one recovery code in place of a 6-digit code. Returns how many are left, or -1
        -- when the code is wrong, already used, or the user has no confirmed factor. It works
        -- even while the 6-digit check is locked, so someone who only has the password cannot
        -- lock the owner out.
        CREATE FUNCTION auth_recovery_code_use(
            p_user_id uuid, p_session_id uuid, p_code_hash text)
        RETURNS integer
        LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM user_second_factors
                            WHERE user_id = p_user_id AND confirmed_at IS NOT NULL) THEN
                RETURN -1;
            END IF;
            UPDATE user_recovery_codes SET used_at = now()
             WHERE user_id = p_user_id AND code_hash = p_code_hash AND used_at IS NULL;
            IF NOT FOUND THEN
                RETURN -1;
            END IF;
            UPDATE user_second_factors
               SET failed_attempts = 0, locked_until = NULL, updated_at = now()
             WHERE user_id = p_user_id;
            UPDATE sessions SET second_factor_at = now()
             WHERE id = p_session_id AND user_id = p_user_id AND revoked_at IS NULL;
            IF NOT FOUND THEN
                RAISE EXCEPTION 'no live session for this user' USING ERRCODE = 'P0002';
            END IF;
            RETURN (SELECT count(*)::integer FROM user_recovery_codes
                     WHERE user_id = p_user_id AND used_at IS NULL);
        END
        $$;

        -- Replace every recovery code (used or not) with a new set. Only for a confirmed factor.
        CREATE FUNCTION auth_recovery_codes_replace(p_user_id uuid, p_code_hashes text[])
        RETURNS boolean
        LANGUAGE plpgsql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM user_second_factors
                            WHERE user_id = p_user_id AND confirmed_at IS NOT NULL) THEN
                RETURN false;
            END IF;
            DELETE FROM user_recovery_codes WHERE user_id = p_user_id;
            INSERT INTO user_recovery_codes (user_id, code_hash)
                SELECT p_user_id, h FROM unnest(p_code_hashes) AS h;
            RETURN true;
        END
        $$;
    """)

    functions = ", ".join(NEW_FUNCTIONS)
    op.execute(f"""
        REVOKE EXECUTE ON FUNCTION {functions}, auth_find_session(text) FROM PUBLIC;
        GRANT EXECUTE ON FUNCTION {functions}, auth_find_session(text) TO {APP_ROLE};

        -- The runtime role writes sessions column by column and never second_factor_at.
        REVOKE INSERT, UPDATE ON sessions FROM {APP_ROLE};
        GRANT INSERT (id, user_id, token_hash, csrf_token_hash, acting_organization_id,
                      last_seen_at, idle_expires_at, absolute_expires_at, revoked_at)
            ON sessions TO {APP_ROLE};
        GRANT UPDATE (acting_organization_id, last_seen_at, idle_expires_at, revoked_at)
            ON sessions TO {APP_ROLE};
        -- No grant at all on user_second_factors and user_recovery_codes.
    """)


def downgrade() -> None:
    op.execute(f"DROP FUNCTION {', '.join(NEW_FUNCTIONS)}")
    op.execute("""
        DROP FUNCTION auth_find_session(text);

        CREATE FUNCTION auth_find_session(p_token_hash text)
        RETURNS TABLE (id uuid, user_id uuid, csrf_token_hash text,
                       acting_organization_id uuid, last_seen_at timestamptz,
                       idle_expires_at timestamptz, absolute_expires_at timestamptz,
                       revoked_at timestamptz)
        LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, public AS $$
            SELECT s.id, s.user_id, s.csrf_token_hash, s.acting_organization_id, s.last_seen_at,
                   s.idle_expires_at, s.absolute_expires_at, s.revoked_at
            FROM sessions s
            WHERE s.token_hash = p_token_hash
        $$;
    """)
    op.execute(f"""
        REVOKE EXECUTE ON FUNCTION auth_find_session(text) FROM PUBLIC;
        GRANT EXECUTE ON FUNCTION auth_find_session(text) TO {APP_ROLE};

        REVOKE INSERT, UPDATE ON sessions FROM {APP_ROLE};
        GRANT INSERT, UPDATE ON sessions TO {APP_ROLE};
    """)
    op.execute("""
        ALTER TABLE sessions DROP COLUMN second_factor_at;
        DROP TABLE user_recovery_codes;
        DROP TABLE user_second_factors;
    """)
