"""M13 13f-2 (A-08): the routes of a dataset copy, behind the flag ``dataset_copy``.

Off: every route answers 404 (after sign-in). On: a platform admin asks; the source's Owner sees the
copy with the target's name and approves; the target's Owner sees it without the source's name and
accepts; faculty and a third coaching's Owner are refused. The copy itself is the job's (13f).
"""

from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.main import create_app
from tests.integration.conftest import (
    PLATFORM,
    MigratedDatabase,
    make_member,
    platform_admin,
    sign_in,
)
from tests.integration.question_support import seed_catalogue

ASK = "/api/v1/platform/dataset-copies"
MINE = "/api/v1/dataset-copies"


def _client(migrated_database: MigratedDatabase, flags: str) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        login_attempts_per_ip=10_000,
        login_attempts_per_email=10_000,
        feature_flags=flags,
    )
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    yield from _client(migrated_database, "dataset_copy")


@pytest.fixture
def client_off(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    yield from _client(migrated_database, "")


@pytest.fixture
def people(owner_db: Database) -> dict[str, Any]:
    source = make_member(owner_db, "OWNER", coaching_name="Kota Physics Circle")
    target = make_member(owner_db, "OWNER", coaching_name="Delhi Maths Point")
    return {
        "admin": platform_admin(owner_db),
        "source": source,
        "target": target,
        "faculty": make_member(owner_db, "FACULTY", org_id=target.org_id),
        "stranger": make_member(owner_db, "OWNER", coaching_name="Elsewhere Classes"),
    }


def _headers(client: TestClient, people: dict[str, Any], who: str) -> dict[str, str]:
    client.cookies.clear()
    person = people[who]
    return sign_in(client, person if isinstance(person, str) else person.email)


def _ask(client: TestClient, people: dict[str, Any]) -> Any:
    return client.post(
        ASK,
        json={
            "source_organization_id": str(people["source"].org_id),
            "target_organization_id": str(people["target"].org_id),
        },
        headers=_headers(client, people, "admin"),
    )


def test_while_the_flag_is_off_every_route_is_404(
    client_off: TestClient, people: dict[str, Any]
) -> None:
    assert _ask(client_off, people).status_code == 404
    owner = _headers(client_off, people, "source")
    assert client_off.get(MINE, headers=owner).status_code == 404
    some = "01a2b391-f85d-75a9-8967-52febfe5342a"
    assert client_off.post(f"{MINE}/{some}/approve", headers=owner).status_code == 404
    client_off.cookies.clear()
    assert client_off.get(MINE).status_code == 401  # sign-in is checked before the flag


def test_ask_then_each_owner_sees_their_side_and_decides(
    client: TestClient, owner_db: Database, people: dict[str, Any]
) -> None:
    asked = _ask(client, people)
    assert asked.status_code == 201, asked.text
    copy = asked.json()
    assert (copy["state"], copy["your_side"]) == ("REQUESTED", None)
    assert (copy["source_name"], copy["target_name"]) == (
        "Kota Physics Circle",
        "Delhi Maths Point",
    )
    assert _ask(client, people).json()["error"]["code"] == "COPY_OPEN"
    copy_id = copy["id"]

    owner = _headers(client, people, "source")  # an Owner cannot ask
    refused = client.post(
        ASK,
        json={
            "source_organization_id": str(people["source"].org_id),
            "target_organization_id": str(people["target"].org_id),
        },
        headers=owner,
    )
    assert refused.status_code == 403
    (seen,) = client.get(MINE, headers=owner).json()["data"]
    assert (seen["your_side"], seen["source_name"]) == ("source", "Kota Physics Circle")
    assert seen["target_name"] == "Delhi Maths Point" and seen["not_copied"]
    assert seen["counts"]["questions"] == 0  # counted before the Owner approves (M13-D6)
    approved = client.post(f"{MINE}/{copy_id}/approve", headers=owner)
    assert approved.status_code == 200, approved.text
    assert approved.json()["counts"] == {
        "questions": 0,
        "syllabus_items": 0,
        "concepts": 0,
        "concept_links": 0,
        "exams": 0,
    }

    faculty = _headers(client, people, "faculty")
    assert client.get(MINE, headers=faculty).status_code == 403
    assert client.post(f"{MINE}/{copy_id}/accept", headers=faculty).status_code == 403
    stranger = _headers(client, people, "stranger")
    assert client.get(MINE, headers=stranger).json()["data"] == []
    assert client.post(f"{MINE}/{copy_id}/accept", headers=stranger).status_code == 404

    target = _headers(client, people, "target")
    (theirs,) = client.get(MINE, headers=target).json()["data"]
    assert (theirs["your_side"], theirs["source_name"]) == ("target", None)
    assert theirs["counts"] is not None  # the counts the source's Owner approved
    assert "Kota" not in str(theirs)
    accepted = client.post(f"{MINE}/{copy_id}/accept", headers=target)
    assert accepted.status_code == 200 and accepted.json()["state"] == "ACCEPTED"
    again = client.post(f"{MINE}/{copy_id}/accept", headers=target)
    assert again.status_code == 409 and again.json()["error"]["code"] == "COPY_STATE"
    with owner_db.transaction(PLATFORM) as session:
        queued = session.scalar(
            text(
                "SELECT count(*) FROM jobs WHERE type = 'datasetcopy.run' AND organization_id = :o"
            ),
            {"o": people["target"].org_id},
        )
    assert queued == 1

    every = client.get(ASK, headers=_headers(client, people, "admin")).json()["data"]
    assert [row["id"] for row in every if row["id"] == copy_id] == [copy_id]


def test_the_admin_sees_the_sources_subjects_and_chapters_to_choose_from(
    client: TestClient, owner_db: Database, people: dict[str, Any]
) -> None:
    catalogue = seed_catalogue(owner_db, people["source"].org_id)
    admin = _headers(client, people, "admin")
    found = client.get(
        f"{ASK}/places", params={"organization_id": str(people["source"].org_id)}, headers=admin
    )
    assert found.status_code == 200, found.text
    (subject,) = found.json()["subjects"]
    assert subject["id"] == str(catalogue.subject_id)
    assert [c["id"] for c in subject["chapters"]] == [str(catalogue.chapter_id)]
    owner = _headers(client, people, "source")
    params = {"organization_id": str(people["source"].org_id)}
    assert client.get(f"{ASK}/places", params=params, headers=owner).status_code == 403

    asked = client.post(
        ASK,
        json={
            "source_organization_id": str(people["source"].org_id),
            "target_organization_id": str(people["target"].org_id),
            "scope": {"chapter_ids": [str(catalogue.chapter_id)], "question_types": ["TF"]},
        },
        headers=_headers(client, people, "admin"),
    )
    assert asked.status_code == 422 and asked.json()["error"]["code"] == "COPY_SCOPE_TYPE"
