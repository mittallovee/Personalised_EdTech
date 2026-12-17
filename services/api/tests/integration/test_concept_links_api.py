"""M10 10b: prerequisite links through the API (C-07, C-08; T83, T84, T87)."""

from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.ids import new_id
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from qbank.modules.taxonomy.models import ConceptEdge
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in

TAXONOMY = "/api/v1/taxonomy"
LINKS = f"{TAXONOMY}/concept-links"


@pytest.fixture
def client(migrated_database: MigratedDatabase) -> Iterator[TestClient]:
    settings = Settings(
        app_env=AppEnv.TEST, database_url=migrated_database.app_url, session_cookie_secure=False
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


@pytest.fixture
def team(owner_db: Database) -> dict[str, Member]:
    owner = make_member(owner_db, "OWNER")
    return {
        "owner": owner,
        "admin": make_member(owner_db, "ADMIN", org_id=owner.org_id),
        "faculty": make_member(owner_db, "FACULTY", org_id=owner.org_id),
    }


@pytest.fixture
def admin(client: TestClient, team: dict[str, Member]) -> dict[str, str]:
    return sign_in(client, team["admin"].email)


def node(client: TestClient, headers: dict[str, str], kind: str, name: str, parent: Any) -> str:
    body = {"kind": kind, "parent_id": parent, "name": name}
    response = client.post(f"{TAXONOMY}/nodes", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


def concept(client: TestClient, headers: dict[str, str], subject: str, name: str) -> str:
    response = client.post(
        f"{TAXONOMY}/concepts", json={"subject_id": subject, "name": name}, headers=headers
    )
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


@pytest.fixture
def world(client: TestClient, admin: dict[str, str]) -> dict[str, str]:
    """Physics of classes 11 and 12, and Mathematics of class 11, with a few concepts each."""
    class_11 = node(client, admin, "CLASS", "Class 11", None)
    class_12 = node(client, admin, "CLASS", "Class 12", None)
    physics_11 = node(client, admin, "SUBJECT", "Physics", class_11)
    physics_12 = node(client, admin, "SUBJECT", "Physics", class_12)
    maths = node(client, admin, "SUBJECT", "Mathematics", class_11)
    return {
        "subject": physics_11,
        "a": concept(client, admin, physics_11, "Vectors"),
        "b": concept(client, admin, physics_11, "Kinematics"),
        "c": concept(client, admin, physics_11, "Projectile motion"),
        "twelve": concept(client, admin, physics_12, "Electromagnetic induction"),
        "maths": concept(client, admin, maths, "Limits"),
    }


def link(client: TestClient, headers: dict[str, str], before: str, after: str, **extra: Any) -> Any:
    body = {"prerequisite_id": before, "dependent_id": after, **extra}
    return client.post(LINKS, json=body, headers=headers)


def etag_of(link_body: dict[str, Any]) -> dict[str, str]:
    return {"If-Match": f'"rev-{link_body["revision"]}"'}


def audit(owner_db: Database, org_id: UUID, action: str) -> list[AuditEvent]:
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        return list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.organization_id == org_id, AuditEvent.action == action
                )
            )
        )


def propose(owner_db: Database, org_id: UUID, before: str, after: str) -> UUID:
    """What the AI will do in 10d: a proposed link, written as the worker would."""
    edge_id = new_id()
    with owner_db.transaction(TenantContext(organization_id=org_id)) as session:
        session.add(
            ConceptEdge(
                id=edge_id,
                organization_id=org_id,
                prerequisite_id=UUID(before),
                dependent_id=UUID(after),
                state="PROPOSED",
                source="AI",
                reason="Velocity is a vector.",
            )
        )
    return edge_id


# --- Adding, and the neighbourhood ----------------------------------------------------------------


def test_admin_links_concepts_across_classes_and_everyone_sees_the_neighbourhood(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    world: dict[str, str],
    owner_db: Database,
) -> None:
    first = link(client, admin, world["a"], world["b"], reason="  Vectors come first.  ")
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["state"] == "APPROVED" and body["source"] == "PERSON"
    assert body["reason"] == "Vectors come first." and body["decided_at"] is not None
    assert first.headers["ETag"] == f'"rev-{body["revision"]}"'
    assert link(client, admin, world["b"], world["c"]).status_code == 201
    assert link(client, admin, world["c"], world["twelve"]).status_code == 201  # Class 11 -> 12

    faculty = sign_in(client, team["faculty"].email)
    near = client.get(f"{TAXONOMY}/concepts/{world['b']}/links", headers=faculty).json()
    assert {(e["prerequisite_id"], e["dependent_id"]) for e in near["edges"]} == {
        (world["a"], world["b"]),
        (world["b"], world["c"]),
    }
    assert {n["name"] for n in near["nodes"]} == {"Vectors", "Kinematics", "Projectile motion"}
    far = client.get(f"{TAXONOMY}/concepts/{world['b']}/links?depth=2", headers=faculty).json()
    assert len(far["edges"]) == 3 and not far["truncated"]  # the step to Class 12 appears
    assert (
        client.get(f"{TAXONOMY}/concepts/{world['b']}/links?depth=3", headers=faculty).status_code
        == 400
    )
    assert [
        e.after["state"] for e in audit(owner_db, team["admin"].org_id, "CONCEPT_LINK_APPROVED")
    ] == ["APPROVED"] * 3


def test_a_loop_is_refused_with_the_names_of_the_loop(
    client: TestClient, admin: dict[str, str], world: dict[str, str]
) -> None:
    assert link(client, admin, world["a"], world["b"]).status_code == 201
    assert link(client, admin, world["b"], world["c"]).status_code == 201
    refused = link(client, admin, world["c"], world["a"])
    assert refused.status_code == 409
    assert refused.json()["error"]["code"] == "CONCEPT_LINK_CYCLE"
    assert "Projectile motion → Vectors → Kinematics → Projectile motion" in refused.text


def test_other_refusals_have_their_own_codes(
    client: TestClient, admin: dict[str, str], world: dict[str, str], owner_db: Database
) -> None:
    def code(response: Any) -> tuple[int, str]:
        return response.status_code, response.json()["error"]["code"]

    assert code(link(client, admin, world["a"], world["a"])) == (422, "CONCEPT_LINK_SELF")
    assert code(link(client, admin, world["a"], world["maths"])) == (422, "CONCEPT_LINK_DISCIPLINE")
    assert code(link(client, admin, world["a"], str(new_id()))) == (404, "NOT_FOUND")
    assert code(link(client, admin, world["a"], world["b"], reason="two\nlines")) == (
        400,
        "MALFORMED_REQUEST",
    )
    assert link(client, admin, world["a"], world["b"]).status_code == 201
    assert code(link(client, admin, world["a"], world["b"])) == (409, "CONCEPT_LINK_EXISTS")
    retired = client.post(
        f"{TAXONOMY}/concepts/{world['c']}/deprecate",
        headers={**admin, "If-Match": '"rev-1"'},
    )
    assert retired.status_code == 200, retired.text
    assert code(link(client, admin, world["b"], world["c"])) == (409, "CONCEPT_NOT_ACTIVE")


def test_a_retry_with_the_same_key_returns_the_same_link(
    client: TestClient, admin: dict[str, str], world: dict[str, str]
) -> None:
    headers = {**admin, "Idempotency-Key": "once"}
    first = link(client, headers, world["a"], world["b"])
    again = link(client, headers, world["a"], world["b"])
    assert first.status_code == again.status_code == 201
    assert first.json()["id"] == again.json()["id"]
    other = link(client, headers, world["a"], world["c"])
    assert other.status_code == 409 and other.json()["error"]["code"] == "IDEMPOTENCY_KEY_REUSED"


# --- Reviewing -------------------------------------------------------------------------------


def test_review_list_approve_reject_and_reopen(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    world: dict[str, str],
    owner_db: Database,
) -> None:
    org = team["admin"].org_id
    proposed = propose(owner_db, org, world["a"], world["b"])
    propose(owner_db, org, world["b"], world["c"])

    # A proposal is not part of the picture until someone approves it.
    near = client.get(f"{TAXONOMY}/concepts/{world['b']}/links", headers=admin).json()
    assert near["edges"] == []

    page = client.get(f"{LINKS}?state=PROPOSED&limit=1", headers=admin).json()
    assert len(page["data"]) == 1 and page["page"]["has_more"]
    assert page["data"][0]["reason"] == "Velocity is a vector."
    second = client.get(
        f"{LINKS}?state=PROPOSED&limit=1&cursor={page['page']['next_cursor']}", headers=admin
    )
    assert second.json()["data"][0]["id"] != page["data"][0]["id"]
    assert not second.json()["page"]["has_more"]
    by_subject = client.get(f"{LINKS}?subject_id={world['subject']}", headers=admin).json()
    assert len(by_subject["data"]) == 2
    assert client.get(f"{LINKS}?subject_id={new_id()}", headers=admin).json()["data"] == []

    item = page["data"][0]
    assert item["id"] == str(proposed)
    approve = f"{LINKS}/{item['id']}/approve"
    assert client.post(approve, headers=admin).status_code == 428
    assert client.post(approve, headers={**admin, "If-Match": '"rev-9"'}).status_code == 412
    done = client.post(approve, headers={**admin, **etag_of(item)})
    assert done.status_code == 200, done.text
    assert done.json()["state"] == "APPROVED" and done.json()["revision"] == 2
    again = client.post(approve, headers={**admin, "If-Match": '"rev-2"'})
    assert again.json()["revision"] == 2  # no change, no new revision
    near = client.get(f"{TAXONOMY}/concepts/{world['b']}/links", headers=admin).json()
    assert len(near["edges"]) == 1

    removed = client.post(f"{LINKS}/{item['id']}/reject", headers={**admin, "If-Match": '"rev-2"'})
    assert removed.json()["state"] == "REJECTED"
    assert client.get(f"{TAXONOMY}/concepts/{world['b']}/links", headers=admin).json()["edges"] == [
        e for e in near["edges"] if e["id"] != item["id"]
    ]
    # A rejected pair is still one row: adding it by hand re-opens it, it does not make another.
    reopened = link(client, admin, world["a"], world["b"])
    assert reopened.status_code == 201 and reopened.json()["id"] == item["id"]
    assert reopened.json()["state"] == "APPROVED" and reopened.json()["source"] == "AI"
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(ConceptEdge)
                .where(ConceptEdge.organization_id == org)
            )
            == 2
        )
    actions = {
        e.action
        for a in ("CONCEPT_LINK_APPROVED", "CONCEPT_LINK_REJECTED")
        for e in audit(owner_db, org, a)
    }
    assert actions == {"CONCEPT_LINK_APPROVED", "CONCEPT_LINK_REJECTED"}


def test_approving_a_proposal_that_has_become_a_loop_is_refused(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    world: dict[str, str],
    owner_db: Database,
) -> None:
    proposed = propose(owner_db, team["admin"].org_id, world["b"], world["a"])
    assert link(client, admin, world["a"], world["b"]).status_code == 201  # now B before A loops
    refused = client.post(f"{LINKS}/{proposed}/approve", headers={**admin, "If-Match": '"rev-1"'})
    assert refused.status_code == 409 and refused.json()["error"]["code"] == "CONCEPT_LINK_CYCLE"


# --- Who may, and whose --------------------------------------------------------------------------


def test_faculty_can_read_the_picture_but_not_the_review_list_or_change_links(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    world: dict[str, str],
    owner_db: Database,
) -> None:
    proposed = propose(owner_db, team["admin"].org_id, world["a"], world["b"])
    faculty = sign_in(client, team["faculty"].email)
    assert client.get(f"{TAXONOMY}/concepts/{world['a']}/links", headers=faculty).status_code == 200
    assert client.get(LINKS, headers=faculty).status_code == 403
    assert link(client, faculty, world["a"], world["c"]).status_code == 403
    for action in ("approve", "reject"):
        denied = client.post(
            f"{LINKS}/{proposed}/{action}", headers={**faculty, "If-Match": '"rev-1"'}
        )
        assert denied.status_code == 403


def test_another_coaching_sees_and_changes_nothing(
    client: TestClient,
    admin: dict[str, str],
    world: dict[str, str],
    owner_db: Database,
) -> None:
    made = link(client, admin, world["a"], world["b"]).json()
    stranger = sign_in(client, make_member(owner_db, "ADMIN").email)
    assert client.get(LINKS, headers=stranger).json()["data"] == []
    assert (
        client.get(f"{TAXONOMY}/concepts/{world['a']}/links", headers=stranger).status_code == 404
    )
    assert link(client, stranger, world["a"], world["c"]).status_code == 404
    for action in ("approve", "reject"):
        response = client.post(
            f"{LINKS}/{made['id']}/{action}", headers={**stranger, "If-Match": '"rev-1"'}
        )
        assert response.status_code == 404
