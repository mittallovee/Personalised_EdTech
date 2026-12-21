"""M14 14a: the Master coaching (L-01, M14-D1). Each test has its own database (only one Master)."""

from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from qbank import cli
from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.errors import Conflict
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from qbank.modules.identity.service import list_platform_admins
from qbank.modules.organizations.models import Membership, Organization
from qbank.modules.organizations.public import ensure_master
from tests.integration.conftest import (
    PLATFORM,
    MigratedDatabase,
    make_coaching,
    platform_admin,
    sign_in,
)


@pytest.fixture
def owner(isolated_database: MigratedDatabase) -> Iterator[Database]:
    database = Database(isolated_database.owner_url)
    yield database
    database.dispose()


@pytest.fixture
def app_db(isolated_database: MigratedDatabase) -> Iterator[Database]:
    database = Database(isolated_database.app_url)
    yield database
    database.dispose()


@pytest.fixture
def client(isolated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST, database_url=isolated_database.app_url, session_cookie_secure=False
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def _user_id(owner: Database, email: str) -> UUID:
    return next(uid for uid, mail in list_platform_admins(owner) if mail == email)


def _masters(owner: Database) -> list[Organization]:
    with owner.transaction(PLATFORM) as session:
        rows = list(session.scalars(select(Organization).where(Organization.is_master.is_(True))))
        session.expunge_all()
    return rows


def test_master_is_made_once_with_the_admin_as_owner(owner: Database) -> None:
    admin = _user_id(owner, platform_admin(owner))

    first = ensure_master(owner, admin)
    again = ensure_master(owner, admin)

    assert (first.created, first.owner_added) == (True, True)
    assert (again.created, again.owner_added) == (False, False)
    assert again.organization_id == first.organization_id
    assert [row.id for row in _masters(owner)] == [first.organization_id]
    with owner.transaction(PLATFORM) as session:
        roles = list(session.scalars(select(Membership.role).where(Membership.user_id == admin)))
        actions = list(
            session.scalars(
                select(AuditEvent.action).where(AuditEvent.organization_id == first.organization_id)
            )
        )
    assert roles == ["OWNER"]
    assert sorted(actions) == ["MASTER_COACHING_CREATED", "MASTER_OWNER_ASSIGNED"]


def test_a_second_master_is_refused_by_the_database(owner: Database) -> None:
    ensure_master(owner, _user_id(owner, platform_admin(owner)))

    with pytest.raises(IntegrityError), owner.transaction(PLATFORM) as session:
        session.add(Organization(display_name="Another master", is_master=True))
        session.flush()


def test_master_must_be_active_in_the_database(owner: Database) -> None:
    master = ensure_master(owner, _user_id(owner, platform_admin(owner))).organization_id

    with pytest.raises(IntegrityError), owner.transaction(PLATFORM) as session:
        session.execute(
            text("UPDATE organizations SET status = 'SUSPENDED' WHERE id = :id"), {"id": master}
        )


def test_the_app_role_cannot_write_the_master_mark(owner: Database, app_db: Database) -> None:
    master = ensure_master(owner, _user_id(owner, platform_admin(owner))).organization_id
    other = make_coaching(app_db, "Ordinary coaching").org_id  # an insert without the column works

    with pytest.raises(DBAPIError, match="permission denied"), app_db.transaction(PLATFORM) as s:
        s.execute(text("UPDATE organizations SET is_master = true WHERE id = :id"), {"id": other})
    with pytest.raises(DBAPIError, match="permission denied"), app_db.transaction(PLATFORM) as s:
        s.execute(text("UPDATE organizations SET is_master = false WHERE id = :id"), {"id": master})
    with pytest.raises(DBAPIError, match="permission denied"), app_db.transaction(PLATFORM) as s:
        s.execute(
            text(
                "INSERT INTO organizations (id, display_name, is_master)"
                " VALUES (gen_random_uuid(), 'x', true)"
            )
        )


def test_someone_in_another_coaching_cannot_own_the_master(
    owner: Database, app_db: Database
) -> None:
    ordinary = make_coaching(app_db, "Ordinary coaching")

    with pytest.raises(Conflict) as caught:
        ensure_master(owner, ordinary.user_id)

    assert caught.value.code == "MASTER_OWNER_HAS_COACHING"
    assert _masters(owner) == []  # all or nothing: no Master was left behind


def test_an_owner_who_lost_the_role_gets_it_back(owner: Database) -> None:
    admin = _user_id(owner, platform_admin(owner))
    master = ensure_master(owner, admin).organization_id
    with owner.transaction(TenantContext(organization_id=master, is_platform=True)) as session:
        session.execute(
            text("UPDATE memberships SET role = 'ADMIN' WHERE user_id = :u"), {"u": admin}
        )

    result = ensure_master(owner, admin)

    assert (result.created, result.owner_added) == (False, True)
    with owner.transaction(PLATFORM) as session:
        assert session.scalar(select(Membership.role).where(Membership.user_id == admin)) == "OWNER"


def test_the_platform_admin_signs_in_as_owner_and_cannot_suspend_the_master(
    owner: Database, client: TestClient
) -> None:
    email = platform_admin(owner)
    master = ensure_master(owner, _user_id(owner, email)).organization_id
    headers = sign_in(client, email)

    me = client.get("/api/v1/me").json()
    assert me["organization"]["id"] == str(master)
    assert me["organization"]["role"] == "OWNER"
    assert me["is_platform_admin"] is True

    listing = client.get("/api/v1/platform/organizations").json()["data"]
    assert [row["is_master"] for row in listing if row["id"] == str(master)] == [True]

    one = client.get(f"/api/v1/platform/organizations/{master}")
    refused = client.post(
        f"/api/v1/platform/organizations/{master}/suspend",
        headers={**headers, "If-Match": one.headers["ETag"]},
    )
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "MASTER_COACHING_PROTECTED"


def test_another_coaching_cannot_see_the_master(owner: Database, app_db: Database) -> None:
    ensure_master(owner, _user_id(owner, platform_admin(owner)))
    ordinary = make_coaching(app_db, "Ordinary coaching")

    with app_db.transaction(ordinary.context) as session:
        assert session.scalars(select(Organization.id)).all() == [ordinary.org_id]
        assert session.scalars(select(Membership.id)).all() == [ordinary.membership_id]
        assert (
            session.scalars(select(AuditEvent.id).where(AuditEvent.action.like("MASTER_%"))).all()
            == []
        )


def test_the_command_makes_the_master_for_an_existing_admin(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_database: MigratedDatabase,
    owner: Database,
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    email = platform_admin(owner)

    assert cli.main(["ensure-master", "--email", email]) == 0
    assert "is the Owner of the Master coaching" in capsys.readouterr().out
    assert cli.main(["ensure-master", "--email", email]) == 0
    assert "already exists" in capsys.readouterr().out
    assert len(_masters(owner)) == 1


def test_the_command_asks_which_admin_when_there_are_several_or_none(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_database: MigratedDatabase,
    owner: Database,
) -> None:
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    platform_admin(owner)
    platform_admin(owner)

    assert cli.main(["ensure-master"]) == 1
    assert "pass --email" in capsys.readouterr().err
    assert cli.main(["ensure-master", "--email", "nobody@example.com"]) == 1


def test_a_second_platform_admin_is_left_alone(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    isolated_database: MigratedDatabase,
    owner: Database,
) -> None:
    """A coaching has one Owner: the next platform admin does not become a second one."""
    monkeypatch.setenv("MIGRATION_DATABASE_URL", isolated_database.owner_url)
    first, second = platform_admin(owner), platform_admin(owner)
    master = ensure_master(owner, _user_id(owner, first)).organization_id

    result = ensure_master(owner, _user_id(owner, second))

    assert (result.organization_id, result.created, result.owner_added) == (master, False, False)
    assert result.other_owner is True
    with owner.transaction(PLATFORM) as session:
        members = list(
            session.scalars(select(Membership.user_id).where(Membership.organization_id == master))
        )
    assert members == [_user_id(owner, first)]
    assert cli.main(["ensure-master", "--email", second]) == 0
    assert "already has an Owner" in capsys.readouterr().out
