"""Migration rehearsal (K-19, ADR-0026): run this code's new migrations on a copy of the live
database before they touch the live one.

The copy is made inside the same PostgreSQL server with ``CREATE DATABASE ... TEMPLATE``: a file
copy, so every row comes along whatever row-level security says, and nothing leaves the server.
PostgreSQL makes it only while nobody else is connected to the live database, so ``deploy.sh``
stops the app for those seconds. The migrations then run on the copy as the same admin role that
will run them for real; afterwards the copy must be at the code's latest revision and still hold
every tenant-isolation rule. The copy is always dropped.
"""

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.engine import URL, make_url

from qbank.core.config import SERVICE_ROOT
from qbank.core.migrations import migration_heads

# Tables with an organization_id that are deliberately not plain tenant tables, and why. Shared
# with tests/integration/test_every_tenant_table_is_isolated.py, which keeps each entry honest.
ISOLATION_EXEMPT = {
    "jobs": "the queue is read by owner-run worker functions, which must see every coaching",
}
COPY_PREFIX = "rehearsal_"


class RehearsalError(Exception):
    """The rehearsal could not be run at all (as opposed to a rehearsal that found a problem)."""


@dataclass(frozen=True)
class Plan:
    live_revision: str | None  # None: the database has no schema yet (first deploy)
    heads: frozenset[str]

    @property
    def waiting(self) -> bool:
        """True when this code brings migrations the live database has not had."""
        return self.live_revision is not None and self.live_revision not in self.heads


@dataclass(frozen=True)
class Protection:
    enabled: bool
    forced: bool
    policies: int

    @property
    def isolated(self) -> bool:
        # Forced with a policy (even the owner is held to it), or on with no policy (deny all).
        return self.enabled and ((self.forced and self.policies >= 1) or self.policies == 0)


@dataclass
class Report:
    copy: str
    from_revision: str
    to_revision: str | None = None
    copy_seconds: float = 0.0
    migrate_seconds: float = 0.0
    tables: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


Upgrade = Callable[[str], None]


def _url(owner_url: str) -> URL:
    return make_url(owner_url)


def _render(url: URL) -> str:
    return url.render_as_string(hide_password=False)


def _server(url: URL) -> psycopg.Connection:
    """The server's maintenance database, for CREATE/DROP DATABASE. Database names cannot be bind
    parameters, so they are quoted by psycopg's ``sql.Identifier``, never formatted into text."""
    maintenance = url.set(drivername="postgresql", database="postgres")
    return psycopg.connect(_render(maintenance), autocommit=True)


def _alembic_upgrade(database_url: str) -> None:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(config, "head")


def _revision(conn: Connection) -> str | None:
    if conn.execute(text("SELECT to_regclass('public.alembic_version')")).scalar() is None:
        return None
    revision = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
    return str(revision) if revision is not None else None


def plan(owner_url: str, migrations_dir: Path = SERVICE_ROOT / "migrations") -> Plan:
    engine = create_engine(_render(_url(owner_url)))
    try:
        with engine.connect() as conn:
            live = _revision(conn)
    finally:
        engine.dispose()
    return Plan(live, migration_heads(migrations_dir))


def _protections(conn: Connection) -> dict[str, Protection]:
    rows = conn.execute(
        text(
            "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity,"
            " (SELECT count(*) FROM pg_policy p WHERE p.polrelid = c.oid) AS policies"
            " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
            " WHERE n.nspname = 'public' AND c.relkind = 'r'"
        )
    ).all()
    return {
        row.relname: Protection(row.relrowsecurity, row.relforcerowsecurity, row.policies)
        for row in rows
    }


def _tenant_tables(conn: Connection) -> set[str]:
    rows = conn.execute(
        text(
            "SELECT c.table_name FROM information_schema.columns c"
            " JOIN information_schema.tables t"
            "   ON t.table_schema = c.table_schema AND t.table_name = c.table_name"
            " WHERE c.table_schema = 'public' AND c.column_name = 'organization_id'"
            "   AND t.table_type = 'BASE TABLE'"
        )
    ).scalars()
    return set(rows) - set(ISOLATION_EXEMPT)


def _snapshot(database_url: str) -> tuple[str | None, dict[str, Protection], set[str]]:
    engine = create_engine(database_url)
    try:
        with engine.connect() as conn:
            return _revision(conn), _protections(conn), _tenant_tables(conn)
    finally:
        engine.dispose()


def _findings(
    before: dict[str, Protection], after: dict[str, Protection], tenant_tables: set[str]
) -> list[str]:
    problems = []
    for name, was in sorted(before.items()):
        now = after.get(name)
        if now is None:
            continue  # a migration may drop a table on purpose; the version check covers the rest
        if (was.enabled and not now.enabled) or (was.forced and not now.forced):
            problems.append(f"{name}: lost its row-level security in these migrations")
    for name in sorted(tenant_tables):
        if name in after and not after[name].isolated:
            problems.append(
                f"{name}: has an organization_id but no forced row-level security with a policy"
            )
    return problems


def rehearse(owner_url: str, upgrade: Upgrade = _alembic_upgrade) -> Report:
    """Copy the live database, migrate the copy to this code's head, check it, drop it."""
    url = _url(owner_url)
    live = url.database
    if not live:
        raise RehearsalError("The connection has no database name.")
    stamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    copy = f"{COPY_PREFIX}{stamp}_{secrets.token_hex(2)}"
    copy_url = _render(url.set(database=copy))
    heads = migration_heads(SERVICE_ROOT / "migrations")
    try:
        with _server(url) as conn:
            started = time.monotonic()
            try:
                conn.execute(
                    sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(
                        sql.Identifier(copy), sql.Identifier(live)
                    )
                )
            except psycopg.Error as exc:
                row = conn.execute(
                    "SELECT string_agg(DISTINCT usename, ', ') FROM pg_stat_activity"
                    " WHERE datname = %s AND pid <> pg_backend_pid()",
                    (live,),
                ).fetchone()
                still = row[0] if row else None
                reason = str(exc).strip().splitlines()[0]
                hint = f" Still connected: {still}. Stop the app first." if still else ""
                raise RehearsalError(f"Could not copy {live}: {reason}.{hint}") from exc
            report = Report(copy=copy, from_revision="")
            report.copy_seconds = time.monotonic() - started

        revision, before, _ = _snapshot(copy_url)
        report.from_revision = revision or "(empty)"
        started = time.monotonic()
        try:
            upgrade(copy_url)
        except Exception as exc:  # any failure of a migration is the finding
            report.problems.append(f"the migrations failed on the copy: {exc}")
        report.migrate_seconds = time.monotonic() - started
        report.to_revision, after, tenant_tables = _snapshot(copy_url)
        report.tables = len(after)
        if report.to_revision not in heads:
            report.problems.append(
                f"the copy is at {report.to_revision}, not at this code's latest"
                f" ({', '.join(sorted(heads))})"
            )
        report.problems += _findings(before, after, tenant_tables)
        return report
    finally:
        with _server(url) as conn:
            conn.execute(
                sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(copy))
            )
