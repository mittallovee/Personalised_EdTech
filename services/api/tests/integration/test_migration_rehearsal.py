"""K-19: the migration rehearsal (qbank rehearse-migrations, ADR-0026) tells the truth.

A rehearsal that passes when the migrations would hurt the live database is worse than none. These
tests run it on a database one migration behind this code: it must pass and leave the live database
as it was, fail when a migration breaks or removes row-level security, refuse to copy while someone
is connected, and never leave its copy behind.
"""

import secrets
from collections.abc import Callable, Iterator
from dataclasses import dataclass

import psycopg
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy.engine import make_url

from qbank.cli import NOTHING_TO_REHEARSE, main
from qbank.core.config import SERVICE_ROOT
from qbank.core.rehearsal import RehearsalError, _alembic_upgrade, plan, rehearse
from tests.integration.conftest import (
    ADMIN_URL,
    MigratedDatabase,
    alembic_config,
    create_database,
    drop_database,
)

SCRIPTS = ScriptDirectory(str(SERVICE_ROOT / "migrations"))
HEAD = SCRIPTS.get_current_head()
BEFORE_HEAD = SCRIPTS.get_revision(HEAD).down_revision if HEAD else None


@dataclass(frozen=True)
class Live:
    name: str
    owner_url: str


def _connect(database: str) -> psycopg.Connection:
    url = make_url(ADMIN_URL).set(drivername="postgresql", database=database)
    return psycopg.connect(url.render_as_string(hide_password=False), autocommit=True)


def _revision(database: str) -> str:
    with _connect(database) as conn:
        row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
    assert row is not None
    return str(row[0])


def _copies_left() -> list[str]:
    with _connect("postgres") as conn:
        rows = conn.execute(
            "SELECT datname FROM pg_database WHERE datname LIKE 'rehearsal\\_%'"
        ).fetchall()
    return [row[0] for row in rows]


@pytest.fixture
def live() -> Iterator[Live]:
    """A database one migration behind this code, as the live one is before a deploy."""
    assert isinstance(BEFORE_HEAD, str), "the rehearsal tests need at least two migrations"
    name = f"qbank_live_{secrets.token_hex(4)}"
    owner_url, _, _ = create_database(name)
    try:
        command.upgrade(alembic_config(owner_url), BEFORE_HEAD)
        yield Live(name, owner_url)
    finally:
        drop_database(name)


def test_new_migrations_are_seen_and_an_up_to_date_database_has_none(
    live: Live, migrated_database: MigratedDatabase
) -> None:
    behind = plan(live.owner_url)
    assert behind.live_revision == BEFORE_HEAD and behind.waiting
    assert not plan(migrated_database.owner_url).waiting


def test_a_good_rehearsal_passes_and_leaves_the_live_database_alone(live: Live) -> None:
    report = rehearse(live.owner_url)
    assert report.ok, report.problems
    assert (report.from_revision, report.to_revision) == (BEFORE_HEAD, HEAD)
    assert report.tables > 10
    assert _revision(live.name) == BEFORE_HEAD  # the live database was only copied
    assert _copies_left() == []


def _upgrade_then(sql: str) -> Callable[[str], None]:
    def upgrade(database_url: str) -> None:
        _alembic_upgrade(database_url)
        database = make_url(database_url).database or ""
        with _connect(database) as conn:
            conn.execute(sql)

    return upgrade


@pytest.mark.parametrize(
    "damage",
    [
        "ALTER TABLE memberships NO FORCE ROW LEVEL SECURITY",
        "ALTER TABLE question_masters DISABLE ROW LEVEL SECURITY",
    ],
)
def test_a_migration_that_weakens_tenant_isolation_fails(live: Live, damage: str) -> None:
    report = rehearse(live.owner_url, upgrade=_upgrade_then(damage))
    assert not report.ok
    table = damage.split()[2]
    assert any(problem.startswith(f"{table}:") for problem in report.problems), report.problems
    assert _copies_left() == []


def test_a_new_tenant_table_without_isolation_fails(live: Live) -> None:
    report = rehearse(
        live.owner_url,
        upgrade=_upgrade_then("CREATE TABLE notes_k19 (id uuid, organization_id uuid)"),
    )
    assert any(problem.startswith("notes_k19:") for problem in report.problems), report.problems


def test_a_failing_migration_fails_and_the_copy_is_still_dropped(live: Live) -> None:
    def broken(database_url: str) -> None:
        raise RuntimeError("relation does not exist")

    report = rehearse(live.owner_url, upgrade=broken)
    assert not report.ok
    assert any("migrations failed" in problem for problem in report.problems)
    assert any("not at this code's latest" in problem for problem in report.problems)
    assert _copies_left() == []


def test_the_copy_is_refused_while_someone_is_connected(live: Live) -> None:
    with _connect(live.name), pytest.raises(RehearsalError, match="Stop the app first"):
        rehearse(live.owner_url)
    assert _copies_left() == []


def test_the_command(
    live: Live,
    migrated_database: MigratedDatabase,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", migrated_database.owner_url)
    assert main(["rehearse-migrations", "--check"]) == NOTHING_TO_REHEARSE
    assert main(["rehearse-migrations"]) == 0

    monkeypatch.setenv("MIGRATION_DATABASE_URL", live.owner_url)
    assert main(["rehearse-migrations", "--check"]) == 0
    assert _copies_left() == []
    assert main(["rehearse-migrations"]) == 0
    out = capsys.readouterr().out
    assert "RESULT: PASS" in out and f"from {BEFORE_HEAD} to {HEAD}" in out
    assert _revision(live.name) == BEFORE_HEAD
