"""M8 PR 8e: bulk send for review, archive and restore (D-17; design note tests T70 and T71)."""

from collections.abc import Iterator
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from tests.integration.conftest import (
    PLATFORM,
    Member,
    MigratedDatabase,
    make_member,
    sign_in,
)
from tests.integration.question_support import ready_for, seed_catalogue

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
        "author": make_member(owner_db, "FACULTY", org_id=owner.org_id),
        "other": make_member(owner_db, "FACULTY", org_id=owner.org_id),
    }


@pytest.fixture
def content(owner_db: Database, team: dict[str, Member]) -> dict[str, Any]:
    """A question with nothing left to do, so it can be sent for review."""
    return ready_for(seed_catalogue(owner_db, team["owner"].org_id))


def start(client: TestClient, headers: dict[str, str], content: dict[str, Any]) -> dict[str, str]:
    """A new ready draft, as the item a bulk request sends for it."""
    response = client.post(PATH, json={"content": content}, headers=headers)
    assert response.status_code == 201, response.text
    return {"id": response.json()["id"], "if_match": response.headers["ETag"]}


def bulk(
    client: TestClient,
    headers: dict[str, str],
    action: str,
    items: list[dict[str, str]],
    *,
    dry_run: bool = False,
    key: str | None = None,
) -> Any:
    return client.post(
        f"{PATH}/bulk/{action}",
        json={"items": items},
        params={"dry_run": dry_run},
        headers={**headers, **({"Idempotency-Key": key} if key else {})},
    )


def outcomes(response: Any) -> list[tuple[str, str | None]]:
    assert response.status_code == 200, response.text
    return [(r["outcome"], r["reason"]) for r in response.json()["results"]]


def state(client: TestClient, headers: dict[str, str], item: dict[str, str]) -> tuple[str, bool]:
    body = client.get(f"{PATH}/{item['id']}", headers=headers).json()
    return body["state"], body["archived"]


def events(owner_db: Database, org_id: Any) -> list[str]:
    with owner_db.transaction(PLATFORM) as session:
        return sorted(
            session.scalars(
                select(AuditEvent.action).where(
                    AuditEvent.organization_id == org_id,
                    AuditEvent.action.in_(
                        ["QUESTION_SUBMITTED", "QUESTION_LABELS_CHANGED", "BULK_ACTION"]
                    ),
                )
            )
        )


def test_submit_does_each_question_on_its_own(
    client: TestClient, owner_db: Database, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    good, stale, sent = [start(client, headers, content) for _ in range(3)]
    stale = {**stale, "if_match": '"rev-99"'}
    assert outcomes(bulk(client, headers, "submit", [sent])) == [("OK", None)]
    current = client.get(f"{PATH}/{sent['id']}", headers=headers).json()["revision"]
    sent = {**sent, "if_match": f'"rev-{current}"'}
    missing = {"id": str(uuid4()), "if_match": '"rev-1"'}

    response = bulk(client, headers, "submit", [stale, good, sent, missing])

    assert outcomes(response) == [
        ("FAILED", "REVISION_STALE"),
        ("OK", None),
        ("SKIPPED", "WORKFLOW_STEP_INVALID"),
        ("FAILED", "NOT_FOUND"),
    ]
    assert [r["id"] for r in response.json()["results"]] == [
        i["id"] for i in (stale, good, sent, missing)
    ]
    assert (response.json()["ok"], response.json()["skipped"], response.json()["failed"]) == (
        1,
        1,
        2,
    )
    assert state(client, headers, good) == ("IN_REVIEW", False)
    assert state(client, headers, stale) == ("DRAFT", False)
    # One event per question done, as for the single action, and one summary per request.
    assert events(owner_db, team["owner"].org_id) == [
        "BULK_ACTION",
        "BULK_ACTION",
        "QUESTION_SUBMITTED",
        "QUESTION_SUBMITTED",
    ]


def test_someone_elses_draft_is_not_found_and_stays(
    client: TestClient, team: dict[str, Member], content: dict[str, Any]
) -> None:
    author = sign_in(client, team["author"].email)
    item = start(client, author, content)
    other = sign_in(client, team["other"].email)

    for action in ("submit", "archive"):
        assert outcomes(bulk(client, other, action, [item])) == [("FAILED", "NOT_FOUND")]
    author = sign_in(client, team["author"].email)
    assert state(client, author, item) == ("DRAFT", False)


def test_a_preview_changes_and_records_nothing(
    client: TestClient, owner_db: Database, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    item = start(client, headers, content)

    response = bulk(client, headers, "submit", [item], dry_run=True, key="k1")

    assert outcomes(response) == [("OK", None)]
    assert response.json()["dry_run"] is True
    assert state(client, headers, item) == ("DRAFT", False)
    assert events(owner_db, team["owner"].org_id) == []
    # The preview did not use up the key.
    assert outcomes(bulk(client, headers, "submit", [item], key="k1")) == [("OK", None)]


def test_a_retry_with_the_same_key_returns_the_first_results(
    client: TestClient, owner_db: Database, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    item, another = start(client, headers, content), start(client, headers, content)

    first = bulk(client, headers, "submit", [item], key="k2")
    again = bulk(client, headers, "submit", [item], key="k2")

    assert outcomes(first) == outcomes(again) == [("OK", None)]
    assert events(owner_db, team["owner"].org_id) == ["BULK_ACTION", "QUESTION_SUBMITTED"]
    reused = bulk(client, headers, "submit", [another], key="k2")
    assert reused.status_code == 409
    assert reused.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"
    assert state(client, headers, another) == ("DRAFT", False)


def test_archive_and_restore_say_what_was_already_so(
    client: TestClient, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    first, second = start(client, headers, content), start(client, headers, content)
    ids = [{"id": first["id"]}, {"id": second["id"]}]
    assert outcomes(bulk(client, headers, "archive", ids[:1])) == [("OK", None)]

    assert outcomes(bulk(client, headers, "archive", ids)) == [
        ("SKIPPED", "ALREADY_ARCHIVED"),
        ("OK", None),
    ]
    assert outcomes(bulk(client, headers, "submit", [first])) == [("SKIPPED", "QUESTION_ARCHIVED")]
    assert outcomes(bulk(client, headers, "restore", ids)) == [("OK", None), ("OK", None)]
    assert outcomes(bulk(client, headers, "restore", ids[:1])) == [("SKIPPED", "NOT_ARCHIVED")]
    assert state(client, headers, second) == ("DRAFT", False)


@pytest.mark.parametrize(
    "items",
    [
        [],
        [{"id": str(uuid4())} for _ in range(101)],
        [{"id": "00000000-0000-0000-0000-000000000001"}] * 2,
    ],
    ids=["none", "over-100", "repeated"],
)
def test_a_bad_list_is_refused(
    client: TestClient, team: dict[str, Member], items: list[dict[str, str]]
) -> None:
    headers = sign_in(client, team["author"].email)
    assert bulk(client, headers, "archive", items).status_code == 400


# --- Labels (8f) ------------------------------------------------------------------------------


def label(
    client: TestClient,
    headers: dict[str, str],
    items: list[dict[str, str]],
    labels: dict[str, Any],
    *,
    dry_run: bool = False,
    key: str | None = None,
) -> Any:
    return client.post(
        f"{PATH}/bulk/labels",
        json={"items": [{"id": item["id"]} for item in items], "labels": labels},
        params={"dry_run": dry_run},
        headers={**headers, **({"Idempotency-Key": key} if key else {})},
    )


def metadata(client: TestClient, headers: dict[str, str], item: dict[str, str]) -> dict[str, Any]:
    body = client.get(f"{PATH}/{item['id']}", headers=headers).json()
    return dict(body["content"]["metadata"])


def test_labels_change_only_what_was_sent(
    client: TestClient, owner_db: Database, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    item = start(client, headers, content)
    before = metadata(client, headers, item)

    preview = label(client, headers, [item], {"difficulty": 9}, dry_run=True)
    assert outcomes(preview) == [("OK", None)]
    assert metadata(client, headers, item) == before

    done = label(client, headers, [item], {"difficulty": 9, "bloom_level": "EVALUATE"}, key="l-1")
    assert outcomes(done) == [("OK", None)]
    assert metadata(client, headers, item) == before | {"difficulty": 9, "bloom_level": "EVALUATE"}
    assert events(owner_db, team["owner"].org_id).count("QUESTION_LABELS_CHANGED") == 1

    again = label(client, headers, [item], {"difficulty": 9, "bloom_level": "EVALUATE"})
    assert outcomes(again) == [("SKIPPED", "NO_CHANGE")]
    retried = label(
        client, headers, [item], {"difficulty": 9, "bloom_level": "EVALUATE"}, key="l-1"
    )
    assert outcomes(retried) == [("OK", None)]
    other_body = label(client, headers, [item], {"difficulty": 2}, key="l-1")
    assert other_body.status_code == 409


def test_labels_that_would_break_a_question_are_refused_for_it(
    client: TestClient, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    item = start(client, headers, content)
    before = metadata(client, headers, item)

    response = label(client, headers, [item], {"chapter_id": str(uuid4())})

    assert outcomes(response) == [("SKIPPED", "CATALOGUE_ID_UNKNOWN")]
    assert metadata(client, headers, item) == before


def test_labels_leave_published_and_in_review_questions_and_others_drafts(
    client: TestClient, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    draft, sent = start(client, headers, content), start(client, headers, content)
    assert outcomes(bulk(client, headers, "submit", [sent])) == [("OK", None)]

    response = label(client, headers, [draft, sent], {"difficulty": 8})
    assert outcomes(response) == [("OK", None), ("SKIPPED", "QUESTION_NOT_EDITABLE")]

    other = sign_in(client, team["other"].email)
    assert outcomes(label(client, other, [draft], {"difficulty": 1})) == [("FAILED", "NOT_FOUND")]


@pytest.mark.parametrize("labels", [{}, {"difficulty": 11}, {"colour": "red"}])
def test_a_label_request_must_name_real_labels(
    client: TestClient,
    team: dict[str, Member],
    content: dict[str, Any],
    labels: dict[str, Any],
) -> None:
    headers = sign_in(client, team["author"].email)
    item = start(client, headers, content)
    assert label(client, headers, [item], labels).status_code == 400


def test_a_submit_preview_says_which_copy_it_looked_at(
    client: TestClient, team: dict[str, Member], content: dict[str, Any]
) -> None:
    headers = sign_in(client, team["author"].email)
    item = start(client, headers, content)
    unread = {"id": item["id"]}

    preview = bulk(client, headers, "submit", [unread], dry_run=True)

    assert preview.json()["results"][0]["etag"] == item["if_match"]
    assert state(client, headers, item) == ("DRAFT", False)
    assert outcomes(bulk(client, headers, "submit", [unread])) == [("FAILED", "IF_MATCH_REQUIRED")]
    assert outcomes(bulk(client, headers, "submit", [item])) == [("OK", None)]
