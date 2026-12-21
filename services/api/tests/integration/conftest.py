"""Integration-test database setup.

Needs a disposable PostgreSQL server reachable with an admin (superuser/owner) account:
  QBANK_TEST_ADMIN_URL      e.g. postgresql+psycopg://qbank_owner:PASSWORD@localhost:5432/postgres
  QBANK_TEST_APP_PASSWORD     password of the restricted `qbank_app` role (created here if missing)
  QBANK_TEST_WORKER_PASSWORD  password of the `qbank_worker` role (created here if missing)
Defaults match `.env.example`, so `docker compose up -d postgres` is enough locally.
Each test session creates a fresh database and drops it afterwards.
"""

import os
import secrets
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from typing import Any
from uuid import UUID

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg import sql
from sqlalchemy import text
from sqlalchemy.engine import make_url

from qbank.core.config import SERVICE_ROOT
from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.security import hash_password
from qbank.core.tenancy import TenantContext
from qbank.modules.audit.models import AuditEvent
from qbank.modules.identity import totp
from qbank.modules.identity.models import PasswordCredential, User
from qbank.modules.identity.service import create_platform_admin
from qbank.modules.organizations.models import Membership, MembershipGrant, Organization

ADMIN_URL = os.environ.get(
    "QBANK_TEST_ADMIN_URL",
    "postgresql+psycopg://qbank_owner:change-me-local-only@localhost:5432/postgres",
)
APP_PASSWORD = os.environ.get("QBANK_TEST_APP_PASSWORD", "change-me-app-local")
APP_ROLE = "qbank_app"
WORKER_PASSWORD = os.environ.get("QBANK_TEST_WORKER_PASSWORD", "change-me-worker-local")
WORKER_ROLE = "qbank_worker"
INGEST_PASSWORD = os.environ.get("QBANK_TEST_INGEST_PASSWORD", "change-me-ingest-local")
INGEST_ROLE = "qbank_ingest"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "tests/integration" in str(item.path):
            item.add_marker(pytest.mark.integration)


def _admin_connection() -> psycopg.Connection:
    url = make_url(ADMIN_URL).set(drivername="postgresql")
    try:
        return psycopg.connect(url.render_as_string(hide_password=False), autocommit=True)
    except psycopg.OperationalError as exc:
        pytest.fail(f"Integration tests need PostgreSQL at QBANK_TEST_ADMIN_URL: {exc}")


def _ensure_role(conn: psycopg.Connection, role: str, password: str) -> None:
    """Same attributes as ``infra/db/ensure-app-role.sh`` gives the role locally."""
    if conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", (role,)).fetchone():
        return
    conn.execute(
        sql.SQL(
            "CREATE ROLE {} LOGIN PASSWORD {} NOSUPERUSER NOBYPASSRLS NOCREATEDB NOCREATEROLE"
        ).format(sql.Identifier(role), sql.Literal(password))
    )


def create_database(name: str) -> tuple[str, str, str]:
    """Create an empty database; return (owner_url, app_url, worker_url) for it."""
    with _admin_connection() as conn:
        _ensure_role(conn, APP_ROLE, APP_PASSWORD)
        _ensure_role(conn, WORKER_ROLE, WORKER_PASSWORD)
        _ensure_role(conn, INGEST_ROLE, INGEST_PASSWORD)
        conn.execute(
            sql.SQL("GRANT {} TO {}").format(sql.Identifier(APP_ROLE), sql.Identifier(WORKER_ROLE))
        )
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    owner = make_url(ADMIN_URL).set(database=name)
    app = owner.set(username=APP_ROLE, password=APP_PASSWORD)
    worker = owner.set(username=WORKER_ROLE, password=WORKER_PASSWORD)
    return (
        owner.render_as_string(hide_password=False),
        app.render_as_string(hide_password=False),
        worker.render_as_string(hide_password=False),
    )


def drop_database(name: str) -> None:
    with _admin_connection() as conn:
        conn.execute(
            sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name))
        )


def alembic_config(owner_url: str) -> Config:
    config = Config(str(SERVICE_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", owner_url.replace("%", "%%"))
    return config


@dataclass(frozen=True)
class MigratedDatabase:
    name: str
    owner_url: str
    app_url: str
    worker_url: str

    @property
    def ingest_url(self) -> str:
        """The sandboxed document worker's connection (its own restricted role)."""
        url = make_url(self.owner_url).set(username=INGEST_ROLE, password=INGEST_PASSWORD)
        return url.render_as_string(hide_password=False)


@pytest.fixture(scope="session")
def migrated_database() -> Iterator[MigratedDatabase]:
    name = f"qbank_test_{secrets.token_hex(6)}"
    owner_url, app_url, worker_url = create_database(name)
    try:
        command.upgrade(alembic_config(owner_url), "head")
        yield MigratedDatabase(name, owner_url, app_url, worker_url)
    finally:
        drop_database(name)


@pytest.fixture
def isolated_database() -> Iterator[MigratedDatabase]:
    """A fresh database for one test (about two seconds), for tests that make something there can be
    only one of (the Master coaching) and so must not share the session's database."""
    name = f"qbank_test_{secrets.token_hex(6)}"
    owner_url, app_url, worker_url = create_database(name)
    try:
        command.upgrade(alembic_config(owner_url), "head")
        yield MigratedDatabase(name, owner_url, app_url, worker_url)
    finally:
        drop_database(name)


@pytest.fixture
def db(migrated_database: MigratedDatabase) -> Iterator[Database]:
    """Runtime-role database access, exactly as the app uses it."""
    database = Database(migrated_database.app_url)
    yield database
    database.dispose()


@pytest.fixture
def worker_db(migrated_database: MigratedDatabase) -> Iterator[Database]:
    """Worker-role database access, exactly as the background worker uses it."""
    database = Database(migrated_database.worker_url)
    yield database
    database.dispose()


@pytest.fixture
def owner_db(migrated_database: MigratedDatabase) -> Iterator[Database]:
    """Table-owner access, used only to arrange test data the app itself may not write."""
    database = Database(migrated_database.owner_url)
    yield database
    database.dispose()


@dataclass(frozen=True)
class Coaching:
    org_id: UUID
    user_id: UUID
    membership_id: UUID
    audit_id: UUID

    @property
    def context(self) -> TenantContext:
        return TenantContext(organization_id=self.org_id, user_id=self.user_id)


PLATFORM = TenantContext(is_platform=True)


def make_coaching(db: Database, name: str) -> Coaching:
    org_id, user_id, membership_id, audit_id = new_id(), new_id(), new_id(), new_id()
    with db.transaction(PLATFORM) as session:
        session.add(Organization(id=org_id, display_name=name))
        session.add(User(id=user_id, display_name=f"Owner of {name}"))
    with db.transaction(TenantContext(organization_id=org_id)) as session:
        session.add(
            Membership(id=membership_id, organization_id=org_id, user_id=user_id, role="OWNER")
        )
        session.add(
            AuditEvent(
                id=audit_id,
                organization_id=org_id,
                action="TEST_EVENT",
                entity_type="organization",
                entity_id=org_id,
            )
        )
    return Coaching(org_id, user_id, membership_id, audit_id)


@pytest.fixture
def coaching_a(db: Database) -> Coaching:
    return make_coaching(db, "Coaching A")


@pytest.fixture
def coaching_b(db: Database) -> Coaching:
    return make_coaching(db, "Coaching B")


MEMBER_PASSWORD = "correct horse battery staple"


@dataclass(frozen=True)
class Member:
    email: str
    user_id: UUID
    org_id: UUID
    membership_id: UUID


def make_member(
    owner_db: Database,
    role: str,
    *,
    org_id: UUID | None = None,
    grants: Iterable[str] = (),
    coaching_name: str = "Test Coaching",
) -> Member:
    """A member who can sign in with MEMBER_PASSWORD; creates a new coaching unless ``org_id``."""
    email = f"{role.lower()}-{secrets.token_hex(5)}@example.com"
    user_id, membership_id = new_id(), new_id()
    with owner_db.transaction(PLATFORM) as session:
        if org_id is None:
            org_id = new_id()
            session.add(Organization(id=org_id, display_name=coaching_name))
        session.add(User(id=user_id, display_name=f"Test {role.title()}"))
        session.flush()
        session.add(
            PasswordCredential(
                user_id=user_id, email=email, password_hash=hash_password(MEMBER_PASSWORD)
            )
        )
        session.execute(
            text("INSERT INTO account_emails (email, user_id) VALUES (:email, :user_id)"),
            {"email": email, "user_id": user_id},
        )
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        session.add(
            Membership(id=membership_id, organization_id=org_id, user_id=user_id, role=role)
        )
        session.flush()
        for grant in grants:
            session.add(
                MembershipGrant(
                    organization_id=org_id, membership_id=membership_id, grant_name=grant
                )
            )
    return Member(email, user_id, org_id, membership_id)


# --- Signing in through the API -----------------------------------------------------------------

ORIGIN = {"Origin": "http://localhost:3000"}


# Platform admins pass a second factor on every sign-in (ADR-0027). The first time a test signs one
# in it sets the factor up; later sign-ins use up a recovery code, because a 6-digit code works once
# per 30 seconds and a test often signs the same admin in several times.
_RECOVERY_CODES: dict[str, list[str]] = {}


def pass_second_factor(client: TestClient, email: str, headers: dict[str, str]) -> None:
    """Finish a platform admin's sign-in: set the authenticator up, or use a recovery code."""
    if email not in _RECOVERY_CODES:
        started = client.post("/api/v1/auth/2fa/enrol", headers=headers)
        assert started.status_code == 200, started.text
        code = totp.code_for_step(started.json()["secret"], totp.step_at(time.time()))
        confirmed = client.post("/api/v1/auth/2fa/confirm", json={"code": code}, headers=headers)
        assert confirmed.status_code == 200, confirmed.text
        _RECOVERY_CODES[email] = list(confirmed.json()["recovery_codes"])
        return
    used = client.post(
        "/api/v1/auth/2fa/verify",
        json={"recovery_code": _RECOVERY_CODES[email].pop()},
        headers=headers,
    )
    assert used.status_code == 200, used.text


def sign_in(client: TestClient, email: str) -> dict[str, str]:
    """Sign in; return the headers a change needs (CSRF token and our web app's Origin)."""
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": MEMBER_PASSWORD}, headers=ORIGIN
    )
    assert response.status_code == 200, response.text
    headers = {**ORIGIN, "X-CSRF-Token": response.json()["csrf_token"]}
    if response.json()["user"]["second_factor"] == "PENDING":
        pass_second_factor(client, email, headers)
    return headers


def platform_admin(owner_db: Database) -> str:
    """A new platform admin (password MEMBER_PASSWORD); returns their email."""
    email = f"platform-{secrets.token_hex(5)}@example.com"
    create_platform_admin(owner_db, email, "Platform Admin", MEMBER_PASSWORD)
    return email


def new_coaching(name: str = "Sharma Classes", email: str | None = None) -> dict[str, Any]:
    """A body for POST /api/v1/platform/organizations."""
    email = email or f"owner-{secrets.token_hex(5)}@example.com"
    return {
        "display_name": name,
        "timezone": "Asia/Kolkata",
        "owner": {"email": email, "display_name": "Priya Sharma"},
    }


# The `world` fixture of the AI run tests. Imported last: its module uses what is above.
from tests.integration.ai_support import world as world  # noqa: E402
