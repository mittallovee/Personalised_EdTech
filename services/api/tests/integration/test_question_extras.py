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
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        login_attempts_per_email=1000,  # these tests sign in again for every call
        login_attempts_per_ip=1000,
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


def codes(listing: Any) -> set[str]:
    assert listing.status_code == 200, listing.text
    return {row["code"] for row in listing.json()["data"]}


def listed(client: TestClient, member: Member, query: str) -> Any:
    return client.get(f"{PATH}?{query}", headers=sign_in(client, member.email))


@pytest.fixture
def three(client: TestClient, team: dict[str, Member]) -> list[dict[str, Any]]:
    one, two, none = (start(client, team["faculty"])["question"] for _ in range(3))
    put(client, team["admin"], one, "calc.use", "HIGH")
    put(client, team["admin"], one, "flag.tags_unreviewed", {"blocking": False})
    put(client, team["admin"], one, "skills", ["Vectors", "graphs"])
    put(client, team["admin"], two, "calc.use", "LOW")
    put(client, team["admin"], two, "flag.no_answer", {"blocking": True, "note": "add the key"})
    return [one, two, none]


def test_the_list_filters_by_label_flag_and_tag(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    one, two, none = (q["code"] for q in three)
    admin = team["admin"]

    assert codes(listed(client, admin, "extra=calc.use:HIGH")) == {one}
    assert codes(listed(client, admin, "has_extra=calc.use")) == {one, two}
    assert codes(listed(client, admin, "flag=no_answer")) == {two}
    assert codes(listed(client, admin, "no_flag=tags_unreviewed")) == {two, none}
    assert codes(listed(client, admin, "extra=skills:vectors")) == {one}  # a tag in a list
    assert codes(listed(client, admin, "has_extra=calc.use&no_flag=no_answer")) == {one}


def test_filters_are_for_admins_and_refuse_unknown_keys(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    assert listed(client, team["faculty"], "has_extra=calc.use").status_code == 403
    assert listed(client, team["faculty"], "").status_code == 200  # the plain list is unchanged
    unknown = listed(client, team["admin"], "has_extra=calc.usage")
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (422, "EXTRA_KEY_UNKNOWN")
    bad = listed(client, team["admin"], "extra=calc.use")
    assert (bad.status_code, bad.json()["error"]["code"]) == (422, "EXTRA_FILTER_INVALID")


def delete_call(client: TestClient, member: Member, **body: Any) -> Any:
    return client.post(
        "/api/v1/question-extras/delete", json=body, headers=sign_in(client, member.email)
    )


def test_delete_by_filter_counts_first_and_needs_the_count_back(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]], owner_db: Database
) -> None:
    admin = team["admin"]
    dry = delete_call(client, admin, key="calc.use", has_extra=["calc.use"])
    assert dry.status_code == 200, dry.text
    assert (dry.json()["count"], dry.json()["deleted"]) == (2, False)
    assert set(dry.json()["sample"]) == {three[0]["code"], three[1]["code"]}
    assert codes(listed(client, admin, "has_extra=calc.use")) == {
        three[0]["code"],
        three[1]["code"],
    }

    wrong = delete_call(client, admin, key="calc.use", has_extra=["calc.use"], dry_run=False)
    wrong3 = delete_call(
        client, admin, key="calc.use", has_extra=["calc.use"], dry_run=False, confirm_count=3
    )
    assert [r.status_code for r in (wrong, wrong3)] == [409, 409]
    assert wrong3.json()["error"]["code"] == "EXTRA_COUNT_MISMATCH"
    assert wrong3.json()["error"]["details"]["count"] == 2

    done = delete_call(
        client, admin, key="calc.use", extra=["calc.use:HIGH"], dry_run=False, confirm_count=1
    )
    assert (done.json()["count"], done.json()["deleted"]) == (1, True)
    assert codes(listed(client, admin, "has_extra=calc.use")) == {three[1]["code"]}  # LOW stays
    with owner_db.transaction(PLATFORM) as session:
        events = session.scalars(
            select(AuditEvent).where(
                AuditEvent.action == "QUESTION_EXTRAS_DELETED_BY_FILTER",
                AuditEvent.organization_id == admin.org_id,
            )
        ).all()
    assert len(events) == 1 and events[0].before == {
        "key": "calc.use",
        "count": 1,
        "sample": [three[0]["code"]],
    }


def test_delete_by_filter_needs_a_filter_and_an_admin(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    none = delete_call(client, team["admin"], key="calc.use")
    assert (none.status_code, none.json()["error"]["code"]) == (422, "EXTRA_FILTER_REQUIRED")
    denied = delete_call(client, team["faculty"], key="calc.use", has_extra=["calc.use"])
    assert denied.status_code == 403
    # another coaching's identical call finds nothing of ours
    other = delete_call(client, team["stranger"], key="calc.use", has_extra=["calc.use"])
    assert other.json()["count"] == 0


def test_an_open_blocking_flag_is_a_finding_and_stops_submit(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    flagged = three[1]  # flag.no_answer, blocking
    faculty = sign_in(client, team["faculty"].email)

    shown = client.get(f"{PATH}/{flagged['id']}", headers=faculty).json()
    mine = [f for f in shown["findings"] if f["code"] == "OPEN_BLOCKING_FLAG"]
    assert [(f["level"], f["path"]) for f in mine] == [("incomplete", "extras.flag.no_answer")]
    assert "add the key" in mine[0]["message"]

    refused = client.post(
        f"{PATH}/{flagged['id']}/submit",
        headers={**faculty, "If-Match": f'"rev-{flagged["revision"]}"'},
    )
    assert (refused.status_code, refused.json()["error"]["code"]) == (422, "OPEN_BLOCKING_FLAG")

    # a note-only flag never blocks, and closing the flag lets it through
    put(client, team["admin"], flagged, "flag.no_answer", {"blocking": False, "note": "fixed"})
    faculty = sign_in(client, team["faculty"].email)
    again = client.get(f"{PATH}/{flagged['id']}", headers=faculty).json()
    assert not [f for f in again["findings"] if f["code"] == "OPEN_BLOCKING_FLAG"]
    sent = client.post(
        f"{PATH}/{flagged['id']}/submit",
        headers={**faculty, "If-Match": f'"rev-{flagged["revision"]}"'},
    )
    # The made-up content has catalogue mistakes, so Submit still says no: not for the flag.
    assert sent.json()["error"]["code"] == "QUESTION_HAS_ERRORS"


def test_the_registry_tells_the_screen_how_to_draw_each_label(
    client: TestClient, team: dict[str, Member]
) -> None:
    denied = client.get(
        "/api/v1/question-extras/registry", headers=sign_in(client, team["faculty"].email)
    )
    assert denied.status_code == 403

    body = client.get(
        "/api/v1/question-extras/registry", headers=sign_in(client, team["admin"].email)
    ).json()
    labels = {item["key"]: item for item in body["labels"]}
    assert (labels["time.est_s"]["kind"], labels["time.est_s"]["low"]) == ("INT", 10)
    assert labels["time.est_s"]["high"] == 3600
    assert labels["calc.use"]["allowed"] == ["LOW", "MEDIUM", "HIGH"]
    assert (labels["skills"]["kind"], labels["skills"]["high"]) == ("TAGS", 5)
    assert labels["calc.use"]["low"] is None and labels["calc.use"]["high"] is None
    assert body["flag_prefix"] == "flag." and body["free_namespaces"] == ["src.", "qc.", "tmp."]


def test_tag_hints_list_the_tags_already_used_in_this_coaching_only(
    client: TestClient, team: dict[str, Member]
) -> None:
    first = start(client, team["faculty"])["question"]
    second = start(client, team["faculty"])["question"]
    theirs = start(client, team["stranger"])["question"]
    put(client, team["admin"], first, "skills", ["vectors", "graphs"])
    put(client, team["admin"], second, "skills", ["vectors"])
    put(client, team["stranger"], theirs, "skills", ["secret-tag"])

    mine = client.get(
        "/api/v1/question-extras/tags",
        params={"key": "skills"},
        headers=sign_in(client, team["admin"].email),
    )
    assert mine.status_code == 200, mine.text
    assert mine.json()["data"] == ["vectors", "graphs"]  # most used first, nothing of theirs

    wrong = client.get(
        "/api/v1/question-extras/tags",
        params={"key": "calc.use"},
        headers=sign_in(client, team["admin"].email),
    )
    assert (wrong.status_code, wrong.json()["error"]["code"]) == (422, "EXTRA_KEY_UNKNOWN")
    faculty = client.get(
        "/api/v1/question-extras/tags",
        params={"key": "skills"},
        headers=sign_in(client, team["faculty"].email),
    )
    assert faculty.status_code == 403


def test_filters_do_not_leak_before_the_permission_check_and_refuse_odd_values(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    faculty = team["faculty"]
    # a faculty member gets 403 whether or not the key exists: the answer reveals nothing
    assert listed(client, faculty, "has_extra=calc.usage").status_code == 403
    assert delete_call(client, faculty, key="tmp.x", has_extra=["calc.usagee"]).status_code == 403

    nul = listed(client, team["admin"], "extra=calc.use:HIGH%00")
    assert (nul.status_code, nul.json()["error"]["code"]) == (422, "EXTRA_FILTER_INVALID")

    # a list is matched by its items, not by its own text
    assert codes(listed(client, team["admin"], 'extra=skills:["vectors"]')) == set()
