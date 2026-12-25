"""ADR-0037, D-11: the migration that gives every question a 6-character code.

It runs here as an ordinary (not superuser) database owner, as on the hosted database: a superuser
skips row-level security, so a migration that renumbered nothing on the server would still pass.
"""

import re
import secrets
from collections.abc import Iterator

import pytest
from alembic import command
from psycopg import sql
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import make_url

from qbank.core.ids import new_id
from tests.integration.conftest import (
    _admin_connection,
    alembic_config,
    create_database,
    drop_database,
)

SIX = re.compile(r"^[0-9A-HJKMNP-TV-Z]{6}$")


@pytest.fixture
def owned_by_an_ordinary_role() -> Iterator[str]:
    """A fresh database and the connection URL of its owner, who is not a superuser."""
    name = f"qbank_test_{secrets.token_hex(6)}"
    owner = f"{name}_owner"
    password = secrets.token_hex(12)
    admin_url, _, _ = create_database(name)
    try:
        with _admin_connection() as conn:
            conn.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOBYPASSRLS").format(
                    sql.Identifier(owner), sql.Literal(password)
                )
            )
            conn.execute(
                sql.SQL("ALTER DATABASE {} OWNER TO {}").format(
                    sql.Identifier(name), sql.Identifier(owner)
                )
            )
        engine = create_engine(admin_url)
        with engine.begin() as conn:
            # Extensions need the administrator; the migrations then find them already there.
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.execute(text(f'GRANT ALL ON SCHEMA public TO "{owner}"'))
        engine.dispose()
        url = make_url(admin_url).set(username=owner, password=password)
        yield url.render_as_string(hide_password=False)
    finally:
        drop_database(name)
        with _admin_connection() as conn:
            conn.execute(sql.SQL("DROP ROLE IF EXISTS {}").format(sql.Identifier(owner)))


def act_in(conn: Connection, organization_id: object) -> None:
    conn.execute(
        text(
            "SELECT set_config('app.org_id', :org, true),"
            " set_config('app.is_platform', 'true', true)"
        ),
        {"org": str(organization_id)},
    )


def add_question(conn: Connection, organization_id: object, user_id: object, code: str) -> object:
    master_id = new_id()
    values = {"org": organization_id, "user": user_id, "id": master_id, "code": code}
    conn.execute(
        text(
            "INSERT INTO public_codes (code, entity_type, organization_id)"
            " VALUES (:code, 'question', :org)"
        ),
        values,
    )
    conn.execute(
        text(
            "INSERT INTO question_masters (id, organization_id, code, created_by)"
            " VALUES (:id, :org, :code, :user)"
        ),
        values,
    )
    conn.execute(
        text(
            "INSERT INTO bank_index (organization_id, master_id, code, created_by, created_at,"
            " updated_at, version_number, state, is_private, is_archived, has_published,"
            " has_open_correction, is_pyq, has_solution, has_video)"
            " VALUES (:org, :id, :code, :user, now(), now(), 1, 'DRAFT', false, false, false,"
            " false, false, false, false)"
        ),
        values,
    )
    return master_id


def codes_of(conn: Connection, master_id: object) -> tuple[str, str | None, str]:
    row = conn.execute(
        text(
            "SELECT m.code, m.previous_code, b.code FROM question_masters m"
            " JOIN bank_index b ON b.master_id = m.id WHERE m.id = :id"
        ),
        {"id": master_id},
    ).one()
    return row[0], row[1], row[2]


def test_every_question_gets_a_new_code_and_the_old_one_stays_reserved(
    owned_by_an_ordinary_role: str,
) -> None:
    config = alembic_config(owned_by_an_ordinary_role)
    command.upgrade(config, "0074")
    engine = create_engine(owned_by_an_ordinary_role)
    user_id = new_id()
    questions: list[tuple[object, object, str]] = []
    with engine.begin() as conn:
        act_in(conn, "")  # as the platform: no coaching exists yet
        conn.execute(
            text("INSERT INTO users (id, display_name) VALUES (:id, 'Author')"), {"id": user_id}
        )
        for number, old in enumerate(("7K2M9PQX", "4HJ8WZ3N")):
            organization_id = new_id()
            act_in(conn, organization_id)
            conn.execute(
                text("INSERT INTO organizations (id, display_name) VALUES (:id, :name)"),
                {"id": organization_id, "name": f"Coaching {number}"},
            )
            questions.append(
                (organization_id, add_question(conn, organization_id, user_id, old), old)
            )

        organization_id, master_id, old = questions[0]
        act_in(conn, organization_id)
        saved = {"org": organization_id, "user": user_id, "id": master_id, "code": old}
        conn.execute(
            text(
                "INSERT INTO quick_tests (id, organization_id, name, seed, spec, total_seconds,"
                " created_by) VALUES (:test, :org, 'Saved', 1, '{}', 60, :user)"
            ),
            saved | {"test": (test_id := new_id())},
        )
        conn.execute(
            text(
                "INSERT INTO quick_test_items (organization_id, test_id, position, master_id,"
                " code, version_id, revision_id, question_type, marks_correct, marks_wrong)"
                " VALUES (:org, :test, 1, :id, :code, :id, :id, 'SCQ', 4, -1)"
            ),
            saved | {"test": test_id},
        )

    command.upgrade(config, "head")

    fresh: dict[object, str] = {}
    with engine.begin() as conn:
        for organization_id, master_id, old in questions:
            act_in(conn, organization_id)
            code, previous, indexed = codes_of(conn, master_id)
            assert SIX.match(code)
            assert (previous, indexed) == (old, code)
            reserved = conn.execute(text("SELECT code FROM public_codes")).scalars().all()
            assert sorted(reserved) == sorted([old, code])
            fresh[master_id] = code
        organization_id, master_id, _ = questions[0]
        act_in(conn, organization_id)
        saved_code = conn.execute(text("SELECT code FROM quick_test_items")).scalar_one()
        assert saved_code == fresh[master_id]
    assert len(set(fresh.values())) == 2

    command.downgrade(config, "0074")

    with engine.begin() as conn:
        for organization_id, master_id, old in questions:
            act_in(conn, organization_id)
            row = conn.execute(
                text(
                    "SELECT m.code, b.code FROM question_masters m"
                    " JOIN bank_index b ON b.master_id = m.id WHERE m.id = :id"
                ),
                {"id": master_id},
            ).one()
            assert (row[0], row[1]) == (old, old)
    engine.dispose()
