"""M8 PR 8d-1: a coaching can require that the person who sent a question for review does not pass
QC on it or approve it (E-03, decisions M8-D1 and M8-D2; test T68).

The setting is off by default. With it on, the submitter of a version is refused QC and approval
on that version (403 ``REVIEWER_IS_AUTHOR``) and does not see those steps; someone else can take
them, and the submitter may still withdraw. A platform admin acting in the coaching is bound too.
Switching it on is refused while fewer than two people can QC or fewer than two can approve.
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from tests.integration.conftest import (
    Member,
    MigratedDatabase,
    make_member,
    platform_admin,
    sign_in,
)
from tests.integration.question_support import Catalogue, ready_for, seed_catalogue

PATH = "/api/v1/questions"
SETTING = "/api/v1/settings/review"
QUEUE = "/api/v1/review/queue"


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def team(owner_db: Database) -> dict[str, Member]:
    owner = make_member(owner_db, "OWNER")
    org = owner.org_id
    return {
        "owner": owner,
        "admin": make_member(owner_db, "ADMIN", org_id=org),
        "faculty": make_member(owner_db, "FACULTY", org_id=org),
        "qc": make_member(owner_db, "FACULTY", org_id=org, grants=["QC"]),
        "approver": make_member(owner_db, "FACULTY", org_id=org, grants=["APPROVE"]),
    }


@pytest.fixture
def catalogue(owner_db: Database, team: dict[str, Member]) -> Catalogue:
    return seed_catalogue(owner_db, team["owner"].org_id)


def as_(client: TestClient, member: Member) -> dict[str, str]:
    return sign_in(client, member.email)


def switch(client: TestClient, headers: dict[str, str], on: bool) -> Any:
    current = client.get(SETTING)
    return client.put(
        SETTING,
        json={"reviewer_must_differ": on},
        headers={**headers, "If-Match": current.headers["ETag"]},
    )


def submitted(client: TestClient, headers: dict[str, str], catalogue: Catalogue) -> dict[str, Any]:
    question = client.post(PATH, json={"content": ready_for(catalogue)}, headers=headers).json()
    response = client.post(
        f"{PATH}/{question['id']}/submit",
        headers={**headers, "If-Match": f'"rev-{question["revision"]}"'},
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def step(client: TestClient, headers: dict[str, str], question: dict[str, Any], name: str) -> Any:
    return client.post(
        f"{PATH}/{question['id']}/{name}",
        headers={**headers, "If-Match": question["flow_etag"]},
    )


def events(owner_db: Database, team: dict[str, Member]) -> list[AuditEvent]:
    org = team["owner"].org_id
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        rows = session.scalars(
            select(AuditEvent).where(AuditEvent.action == "REVIEW_SETTINGS_CHANGED")
        ).all()
        session.expunge_all()
    return list(rows)


# ---- the setting ------------------------------------------------------------------------------


def test_it_is_off_until_an_admin_turns_it_on_and_the_change_is_audited(
    client: TestClient, team: dict[str, Member], owner_db: Database
) -> None:
    headers = as_(client, team["admin"])
    first = client.get(SETTING)
    assert first.status_code == 200, first.text
    assert first.headers["ETag"] == '"rev-0"'
    # Owner, admin and one granted faculty member each, for QC and for approval.
    assert first.json() == {
        "revision": 0,
        "reviewer_must_differ": False,
        "can_qc": 3,
        "can_approve": 3,
    }

    turned = switch(client, headers, True)
    assert turned.status_code == 200, turned.text
    assert turned.json()["reviewer_must_differ"] is True
    assert turned.headers["ETag"] == '"rev-1"'
    stale = client.put(
        SETTING, json={"reviewer_must_differ": False}, headers={**headers, "If-Match": '"rev-0"'}
    )
    assert stale.status_code == 412

    [event] = events(owner_db, team)
    assert event.actor_user_id == team["admin"].user_id
    assert (event.before, event.after) == (
        {"reviewer_must_differ": False},
        {"reviewer_must_differ": True},
    )


def test_faculty_may_neither_read_nor_change_it(
    client: TestClient, team: dict[str, Member]
) -> None:
    headers = as_(client, team["qc"])
    assert client.get(SETTING).status_code == 403
    refused = client.put(
        SETTING, json={"reviewer_must_differ": True}, headers={**headers, "If-Match": '"rev-0"'}
    )
    assert refused.status_code == 403


def test_a_coaching_with_one_reviewer_cannot_turn_it_on(
    client: TestClient, owner_db: Database
) -> None:
    owner = make_member(owner_db, "OWNER")
    make_member(owner_db, "FACULTY", org_id=owner.org_id, grants=["QC"])  # QC: two; approve: one
    refused = switch(client, as_(client, owner), True)
    assert refused.status_code == 409, refused.text
    assert refused.json()["error"]["code"] == "REVIEW_SETTING_WOULD_BLOCK"
    assert refused.json()["error"]["details"] == {"can_qc": 2, "can_approve": 1}
    assert client.get(SETTING).json()["reviewer_must_differ"] is False
    assert switch(client, as_(client, owner), False).status_code == 200  # off is always allowed


# ---- the rule ---------------------------------------------------------------------------------


def test_with_it_off_the_submitter_may_review_their_own_question(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    headers = as_(client, team["admin"])
    question = submitted(client, headers, catalogue)
    assert "PASS_QC" in question["allowed_steps"]
    assert step(client, headers, question, "pass-qc").status_code == 200


def test_with_it_on_the_submitter_is_refused_qc_and_someone_else_takes_it(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    assert switch(client, as_(client, team["owner"]), True).status_code == 200
    headers = as_(client, team["admin"])
    question = submitted(client, headers, catalogue)

    assert "PASS_QC" not in question["allowed_steps"]
    assert "RETURN" not in question["allowed_steps"]
    assert "WITHDRAW" in question["allowed_steps"]  # the submitter may still take it back
    refused = step(client, headers, question, "pass-qc")
    assert refused.status_code == 403, refused.text
    assert refused.json()["error"]["code"] == "REVIEWER_IS_AUTHOR"

    passed = step(client, as_(client, team["qc"]), question, "pass-qc")
    assert passed.status_code == 200, passed.text


def test_with_it_on_the_submitter_is_refused_approval_too(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    assert switch(client, as_(client, team["owner"]), True).status_code == 200
    question = submitted(client, as_(client, team["admin"]), catalogue)
    at_qc = step(client, as_(client, team["qc"]), question, "pass-qc").json()

    headers = as_(client, team["admin"])
    shown = client.get(f"{PATH}/{question['id']}").json()
    assert "APPROVE" not in shown["allowed_steps"]
    refused = step(client, headers, at_qc, "approve")
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "REVIEWER_IS_AUTHOR"
    assert step(client, as_(client, team["approver"]), at_qc, "approve").status_code == 200


def test_the_rule_follows_who_submitted_not_who_wrote_it(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    """The owner submits a question first written by the admin: the owner is the one barred."""
    assert switch(client, as_(client, team["owner"]), True).status_code == 200
    admin = as_(client, team["admin"])
    draft = client.post(PATH, json={"content": ready_for(catalogue)}, headers=admin).json()
    owner = as_(client, team["owner"])
    sent = client.post(
        f"{PATH}/{draft['id']}/submit",
        headers={**owner, "If-Match": f'"rev-{draft["revision"]}"'},
    ).json()
    assert step(client, owner, sent, "pass-qc").status_code == 403
    assert step(client, as_(client, team["admin"]), sent, "pass-qc").status_code == 200


def test_a_platform_admin_acting_in_the_coaching_is_bound_too(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, owner_db: Database
) -> None:
    assert switch(client, as_(client, team["owner"]), True).status_code == 200
    staff = TestClient(client.app)
    headers = sign_in(staff, platform_admin(owner_db))
    acting = staff.post(
        "/api/v1/platform/acting-organization",
        json={"organization_id": str(team["owner"].org_id)},
        headers=headers,
    )
    assert acting.status_code == 204, acting.text
    question = submitted(staff, headers, catalogue)
    refused = step(staff, headers, question, "pass-qc")
    assert refused.status_code == 403
    assert refused.json()["error"]["code"] == "REVIEWER_IS_AUTHOR"


def test_the_submitter_is_told_why_on_the_question_and_in_the_queue(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    def queue_row(question_id: str) -> dict[str, Any]:
        rows = client.get(QUEUE).json()["data"]
        return next(row for row in rows if row["question_id"] == question_id)

    question = submitted(client, as_(client, team["admin"]), catalogue)
    assert question["review_barred"] is False  # the rule is off: nothing to explain
    assert queue_row(question["id"])["review_barred"] is False

    assert switch(client, as_(client, team["owner"]), True).status_code == 200
    as_(client, team["admin"])
    assert client.get(f"{PATH}/{question['id']}").json()["review_barred"] is True
    assert queue_row(question["id"])["review_barred"] is True

    as_(client, team["qc"])  # someone else: free to review, nothing to explain
    assert client.get(f"{PATH}/{question['id']}").json()["review_barred"] is False
    assert queue_row(question["id"])["review_barred"] is False
