"""M14 14c: extras on a question (L-02): labels, flags and working notes outside its text.

Only admins and the Owner may read or change them; another coaching sees nothing; every change is
audited; changing one never touches the question's text or ETag.
"""

import copy
from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from qbank.modules.questions.models import QuestionExtra
from tests.integration.conftest import (
    PLATFORM,
    Member,
    MigratedDatabase,
    make_member,
    sign_in,
)
from tests.unit.test_question_content import FIXTURES

READY = FIXTURES["SCQ"]["ready"]
PATH = "/api/v1/questions"


@pytest.fixture
def settings(migrated_database: MigratedDatabase) -> Settings:
    return Settings(
        app_env=AppEnv.TEST, database_url=migrated_database.app_url, session_cookie_secure=False
    )


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def team(owner_db: Database) -> dict[str, Member]:
    owner = make_member(owner_db, "OWNER")
    return {
        "owner": owner,
        "admin": make_member(owner_db, "ADMIN", org_id=owner.org_id),
        "faculty": make_member(owner_db, "FACULTY", org_id=owner.org_id),
        "stranger": make_member(owner_db, "OWNER"),  # another coaching
    }


def start(client: TestClient, member: Member) -> dict[str, Any]:
    headers = sign_in(client, member.email)
    response = client.post(PATH, json={"content": copy.deepcopy(READY)}, headers=headers)
    assert response.status_code == 201, response.text
    return {"question": response.json(), "etag": response.headers["ETag"]}


def put(client: TestClient, member: Member, question: dict[str, Any], key: str, value: Any) -> Any:
    return client.put(
        f"{PATH}/{question['id']}/extras/{key}",
        json={"value": value},
        headers=sign_in(client, member.email),
    )


def test_an_admin_sets_lists_replaces_and_deletes_an_extra(
    client: TestClient, team: dict[str, Member]
) -> None:
    made = start(client, team["faculty"])["question"]

    first = put(client, team["admin"], made, "time.est_s", 120)
    assert first.status_code == 200, first.text
    assert first.json()["value"] == 120 and first.json()["source"] == "PERSON"
    put(client, team["admin"], made, "flag.no_answer", {"blocking": True, "note": "needs a key"})
    assert put(client, team["admin"], made, "time.est_s", 150).json()["value"] == 150

    headers = sign_in(client, team["owner"].email)
    listed = client.get(f"{PATH}/{made['id']}/extras", headers=headers).json()["data"]
    assert [(e["key"], e["value"]) for e in listed] == [
        ("flag.no_answer", {"blocking": True, "note": "needs a key"}),
        ("time.est_s", 150),
    ]

    gone = client.delete(f"{PATH}/{made['id']}/extras/time.est_s", headers=headers)
    assert gone.status_code == 204
    again = client.delete(f"{PATH}/{made['id']}/extras/time.est_s", headers=headers)
    assert (again.status_code, again.json()["error"]["code"]) == (404, "EXTRA_NOT_FOUND")


def test_faculty_may_neither_read_nor_change_extras(
    client: TestClient, team: dict[str, Member]
) -> None:
    made = start(client, team["faculty"])["question"]
    headers = sign_in(client, team["faculty"].email)

    assert client.get(f"{PATH}/{made['id']}/extras", headers=headers).status_code == 403
    assert put(client, team["faculty"], made, "time.est_s", 60).status_code == 403
    assert client.delete(f"{PATH}/{made['id']}/extras/x", headers=headers).status_code == 403


def test_bad_keys_and_values_are_refused_and_nothing_is_stored(
    client: TestClient, team: dict[str, Member], owner_db: Database
) -> None:
    made = start(client, team["faculty"])["question"]

    unknown = put(client, team["admin"], made, "time.estimate", 60)
    wrong = put(client, team["admin"], made, "calc.use", "EXTREME")
    big = put(client, team["admin"], made, "tmp.big", "x" * 5000)

    assert [r.status_code for r in (unknown, wrong, big)] == [422, 422, 422]
    assert [r.json()["error"]["code"] for r in (unknown, wrong, big)] == [
        "EXTRA_KEY_UNKNOWN",
        "EXTRA_VALUE_INVALID",
        "EXTRA_VALUE_TOO_LARGE",
    ]
    with owner_db.transaction(PLATFORM) as session:
        stored = session.scalar(
            select(func.count())
            .select_from(QuestionExtra)
            .where(QuestionExtra.master_id == UUID(made["id"]))
        )
    assert stored == 0


def test_changing_an_extra_does_not_change_the_question_or_its_etag(
    client: TestClient, team: dict[str, Member]
) -> None:
    made = start(client, team["faculty"])["question"]
    before = client.get(f"{PATH}/{made['id']}", headers=sign_in(client, team["faculty"].email))
    put(client, team["admin"], made, "calc.use", "HIGH")

    after = client.get(f"{PATH}/{made['id']}", headers=sign_in(client, team["faculty"].email))

    assert after.headers["ETag"] == before.headers["ETag"]
    assert after.json() == before.json()


def test_another_coaching_cannot_see_or_touch_the_extras(
    client: TestClient, team: dict[str, Member], owner_db: Database
) -> None:
    made = start(client, team["faculty"])["question"]
    put(client, team["admin"], made, "tmp.secret", "mine")

    headers = sign_in(client, team["stranger"].email)
    assert client.get(f"{PATH}/{made['id']}/extras", headers=headers).status_code == 404
    assert put(client, team["stranger"], made, "tmp.secret", "theirs").status_code == 404
    headers = sign_in(client, team["stranger"].email)
    gone = client.delete(f"{PATH}/{made['id']}/extras/tmp.secret", headers=headers)
    assert gone.status_code == 404
    with owner_db.transaction(PLATFORM) as session:
        value = session.scalar(
            select(QuestionExtra.value).where(QuestionExtra.master_id == UUID(made["id"]))
        )
    assert value == "mine"


def test_each_change_is_audited_with_the_old_and_new_value(
    client: TestClient, team: dict[str, Member], owner_db: Database
) -> None:
    made = start(client, team["faculty"])["question"]
    put(client, team["admin"], made, "time.est_s", 60)
    put(client, team["admin"], made, "time.est_s", 90)
    client.delete(
        f"{PATH}/{made['id']}/extras/time.est_s", headers=sign_in(client, team["admin"].email)
    )

    with owner_db.transaction(PLATFORM) as session:
        events = session.scalars(
            select(AuditEvent)
            .where(
                AuditEvent.action.like("QUESTION_EXTRA_%"),
                AuditEvent.entity_id == UUID(made["id"]),
            )
            .order_by(AuditEvent.created_at)
        ).all()
    assert [e.action for e in events] == [
        "QUESTION_EXTRA_SET",
        "QUESTION_EXTRA_SET",
        "QUESTION_EXTRA_DELETED",
    ]
    assert events[0].before is None and events[0].after == {"key": "time.est_s", "value": 60}
    assert events[1].before == {"key": "time.est_s", "value": 60}
    assert events[2].after is None and events[2].before == {"key": "time.est_s", "value": 90}
