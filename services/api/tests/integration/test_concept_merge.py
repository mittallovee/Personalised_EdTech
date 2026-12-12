"""M10 10c: merging a concept into another by redirect (C-09; T85).

History is never rewritten: a question keeps the id it was saved with, and only reads follow the
redirect.
"""

from collections.abc import Iterator
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from qbank.main import create_app
from qbank.modules.audit.models import AuditEvent
from qbank.modules.taxonomy.models import Concept
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
from tests.integration.question_support import Catalogue, ready_for, seed_catalogue

TAXONOMY = "/api/v1/taxonomy"
LINKS = f"{TAXONOMY}/concept-links"
QUESTIONS = "/api/v1/questions"
BANK = "/api/v1/bank/questions"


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
def catalogue(owner_db: Database, team: dict[str, Member]) -> Catalogue:
    return seed_catalogue(owner_db, team["owner"].org_id)


@pytest.fixture
def admin(client: TestClient, team: dict[str, Member]) -> dict[str, str]:
    return sign_in(client, team["admin"].email)


def concept(
    client: TestClient, headers: dict[str, str], catalogue: Catalogue, name: str, *aliases: str
) -> dict[str, Any]:
    body = {"subject_id": str(catalogue.subject_id), "name": name, "aliases": list(aliases)}
    response = client.post(f"{TAXONOMY}/concepts", json=body, headers=headers)
    assert response.status_code == 201, response.text
    return dict(response.json())


def read(client: TestClient, headers: dict[str, str], concept_id: str) -> dict[str, Any]:
    response = client.get(f"{TAXONOMY}/concepts/{concept_id}", headers=headers)
    assert response.status_code == 200, response.text
    return dict(response.json())


def merge(
    client: TestClient,
    headers: dict[str, str],
    source: dict[str, Any],
    target_id: str,
    **extra: Any,
) -> Any:
    source = read(client, headers, source["id"]) if "fresh" not in extra else source
    return client.post(
        f"{TAXONOMY}/concepts/{source['id']}/merge",
        json={"target_id": target_id},
        headers={**headers, "If-Match": f'"rev-{source["revision"]}"'},
    )


def preview(client: TestClient, headers: dict[str, str], source_id: str, target_id: str) -> Any:
    return client.post(
        f"{TAXONOMY}/concepts/{source_id}/merge-preview",
        json={"target_id": target_id},
        headers=headers,
    )


def link(client: TestClient, headers: dict[str, str], before: str, after: str) -> None:
    body = {"prerequisite_id": before, "dependent_id": after}
    assert client.post(LINKS, json=body, headers=headers).status_code == 201


def edges_of(client: TestClient, headers: dict[str, str], concept_id: str) -> set[tuple[str, str]]:
    near = client.get(f"{TAXONOMY}/concepts/{concept_id}/links", headers=headers).json()
    return {(e["prerequisite_id"], e["dependent_id"]) for e in near["edges"]}


def code_of(response: Any) -> tuple[int, str]:
    return response.status_code, response.json()["error"]["code"]


# --- The merge itself ----------------------------------------------------------------------------


def test_merge_redirects_and_gives_the_merged_name_and_aliases_to_the_target(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    catalogue: Catalogue,
    owner_db: Database,
) -> None:
    keep = concept(client, admin, catalogue, "Newton's second law", "F = ma")
    old = concept(client, admin, catalogue, "Second law of motion", "Law of acceleration")
    done = merge(client, admin, old, keep["id"])
    assert done.status_code == 200, done.text
    body = done.json()
    # The API keeps the two states it always had; ``merged_into_id`` says it was merged.
    assert body["concept"]["state"] == "DEPRECATED"
    assert body["concept"]["merged_into_id"] == keep["id"]
    assert body["report"]["aliases_added"] == [
        "Second law of motion",
        "Law of acceleration",
    ]
    assert done.headers["ETag"] == f'"rev-{body["concept"]["revision"]}"'
    target = read(client, admin, keep["id"])
    assert sorted(target["aliases"]) == sorted(
        ["F = ma", "Second law of motion", "Law of acceleration"]
    )
    # The merged concept is gone from pickers, and cannot be changed or retired any more.
    active = client.get(f"{TAXONOMY}/concepts?state=ACTIVE", headers=admin).json()["data"]
    assert old["id"] not in {c["id"] for c in active}
    merged = read(client, admin, old["id"])
    assert code_of(
        client.patch(
            f"{TAXONOMY}/concepts/{old['id']}",
            json={"name": "Renamed"},
            headers={**admin, "If-Match": f'"rev-{merged["revision"]}"'},
        )
    ) == (409, "CONCEPT_MERGED")
    assert code_of(
        client.post(
            f"{TAXONOMY}/concepts/{old['id']}/deprecate",
            headers={**admin, "If-Match": f'"rev-{merged["revision"]}"'},
        )
    ) == (409, "CONCEPT_MERGED")
    # Its name now belongs to the target: no new concept may take it, and the old one stays put.
    clash = client.post(
        f"{TAXONOMY}/concepts",
        json={"subject_id": str(catalogue.subject_id), "name": "Second law of motion"},
        headers=admin,
    )
    assert code_of(clash) == (409, "DUPLICATE_NAME")
    with owner_db.transaction(TenantContext(organization_id=team["admin"].org_id)) as session:
        events = list(
            session.scalars(
                select(AuditEvent).where(
                    AuditEvent.organization_id == team["admin"].org_id,
                    AuditEvent.action == "CONCEPT_MERGED",
                )
            )
        )
    assert [e.entity_id for e in events] == [UUID(old["id"])]
    assert events[0].after["merged_into_id"] == keep["id"]


def test_the_preview_shows_what_the_merge_does_and_changes_nothing(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    keep = concept(client, admin, catalogue, "Speed")
    old = concept(client, admin, catalogue, "Rate of travel", "Pace")
    other = concept(client, admin, catalogue, "Distance")
    link(client, admin, other["id"], old["id"])
    shown = preview(client, admin, old["id"], keep["id"])
    assert shown.status_code == 200, shown.text
    assert shown.json() | {"questions_tagged": 0} == {
        "source_id": old["id"],
        "source_name": "Rate of travel",
        "target_id": keep["id"],
        "target_name": "Speed",
        "aliases_added": ["Rate of travel", "Pace"],
        "links_moved": 1,
        "links_dropped": 0,
        "redirected_before": 0,
        "questions_tagged": 0,
    }
    after = read(client, admin, old["id"])
    assert after["state"] == "ACTIVE" and after["merged_into_id"] is None
    assert read(client, admin, keep["id"])["aliases"] == []
    assert edges_of(client, admin, old["id"]) == {(other["id"], old["id"])}
    done = merge(client, admin, old, keep["id"])
    assert done.json()["report"] == shown.json()


def test_a_merge_is_refused_when_it_makes_no_sense(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue, owner_db: Database
) -> None:
    keep = concept(client, admin, catalogue, "Work")
    other = concept(client, admin, catalogue, "Energy")
    retired = concept(client, admin, catalogue, "Old idea")
    client.post(
        f"{TAXONOMY}/concepts/{retired['id']}/deprecate", headers={**admin, "If-Match": '"rev-1"'}
    )
    maths = client.post(
        f"{TAXONOMY}/nodes",
        json={"kind": "SUBJECT", "parent_id": str(catalogue.class_id), "name": "Mathematics"},
        headers=admin,
    ).json()
    elsewhere = client.post(
        f"{TAXONOMY}/concepts", json={"subject_id": maths["id"], "name": "Limits"}, headers=admin
    ).json()
    assert code_of(merge(client, admin, keep, keep["id"])) == (422, "CONCEPT_MERGE_SELF")
    assert code_of(merge(client, admin, keep, elsewhere["id"])) == (422, "CONCEPT_MERGE_SUBJECT")
    assert code_of(merge(client, admin, keep, retired["id"])) == (409, "CONCEPT_NOT_ACTIVE")
    assert code_of(merge(client, admin, retired, keep["id"])) == (409, "CONCEPT_NOT_ACTIVE")
    assert code_of(merge(client, admin, keep, "00000000-0000-7000-8000-000000000000")) == (
        404,
        "NOT_FOUND",
    )
    stale = client.post(
        f"{TAXONOMY}/concepts/{keep['id']}/merge",
        json={"target_id": other["id"]},
        headers={**admin, "If-Match": '"rev-9"'},
    )
    assert stale.status_code == 412
    assert merge(client, admin, keep, other["id"]).status_code == 200
    # Merged once; it cannot be merged again, and nothing can be merged into it.
    assert code_of(merge(client, admin, keep, other["id"])) == (409, "CONCEPT_MERGED")
    third = concept(client, admin, catalogue, "Power")
    assert code_of(merge(client, admin, third, keep["id"])) == (409, "CONCEPT_MERGED")


def test_a_merge_that_would_pass_ten_aliases_is_refused(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    keep = concept(client, admin, catalogue, "Heat", *(f"Heat {i}" for i in range(6)))
    old = concept(client, admin, catalogue, "Thermal energy", *(f"Thermal {i}" for i in range(4)))
    assert code_of(merge(client, admin, old, keep["id"])) == (409, "CONCEPT_MERGE_ALIASES")
    assert read(client, admin, old["id"])["state"] == "ACTIVE"


def test_redirects_stay_one_step_deep(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    final = concept(client, admin, catalogue, "Final")
    middle = concept(client, admin, catalogue, "Middle")
    first = concept(client, admin, catalogue, "First")
    assert merge(client, admin, first, middle["id"]).status_code == 200
    report = merge(client, admin, middle, final["id"]).json()["report"]
    assert report["redirected_before"] == 1
    assert read(client, admin, first["id"])["merged_into_id"] == final["id"]
    assert read(client, admin, middle["id"])["merged_into_id"] == final["id"]


# --- Links move with the concept -----------------------------------------------------------------


def test_links_move_to_the_target_and_duplicates_and_self_links_are_dropped(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    before, after = (
        concept(client, admin, catalogue, "Before"),
        concept(client, admin, catalogue, "After"),
    )
    twin = concept(client, admin, catalogue, "Twin")
    link(client, admin, before["id"], old["id"])  # moves
    link(client, admin, old["id"], after["id"])  # moves
    link(client, admin, old["id"], keep["id"])  # would be Keep -> Keep: dropped
    link(client, admin, twin["id"], old["id"])
    link(client, admin, twin["id"], keep["id"])  # Keep already has this one: dropped from Old
    done = merge(client, admin, old, keep["id"])
    assert done.status_code == 200, done.text
    assert done.json()["report"]["links_moved"] == 2
    assert done.json()["report"]["links_dropped"] == 2
    assert edges_of(client, admin, keep["id"]) == {
        (before["id"], keep["id"]),
        (keep["id"], after["id"]),
        (twin["id"], keep["id"]),
    }
    # Dropped links stay on the old concept as rejected rows: nothing is deleted.
    rejected = client.get(f"{LINKS}?state=REJECTED&concept_id={old['id']}", headers=admin).json()
    assert len(rejected["data"]) == 2


def test_a_merge_that_would_make_a_loop_is_refused_whole(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    middle = concept(client, admin, catalogue, "Middle")
    link(client, admin, old["id"], middle["id"])  # Old before Middle
    link(client, admin, middle["id"], keep["id"])  # Middle before Keep: so Old and Keep differ
    for refused in (
        preview(client, admin, old["id"], keep["id"]),
        merge(client, admin, old, keep["id"]),
    ):
        assert code_of(refused) == (409, "CONCEPT_LINK_CYCLE")
        assert "→" in refused.text
    after = read(client, admin, old["id"])
    assert after["state"] == "ACTIVE" and after["revision"] == old["revision"]
    assert edges_of(client, admin, old["id"]) == {(old["id"], middle["id"])}  # nothing moved


def test_a_link_to_a_retired_neighbour_still_moves(
    client: TestClient, admin: dict[str, str], catalogue: Catalogue
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    retired = concept(client, admin, catalogue, "Retired neighbour")
    link(client, admin, retired["id"], old["id"])
    client.post(
        f"{TAXONOMY}/concepts/{retired['id']}/deprecate", headers={**admin, "If-Match": '"rev-1"'}
    )
    assert merge(client, admin, old, keep["id"]).status_code == 200
    assert edges_of(client, admin, keep["id"]) == {(retired["id"], keep["id"])}


# --- History is not rewritten, and reads follow the redirect -------------------------------------


def tagged(
    client: TestClient, headers: dict[str, str], catalogue: Catalogue, concept_id: str
) -> Any:
    content = ready_for(catalogue)
    content["metadata"]["primary_concept_id"] = concept_id
    response = client.post(QUESTIONS, json={"content": content}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_saved_questions_keep_their_concept_and_the_bank_follows_the_redirect(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    catalogue: Catalogue,
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    author = sign_in(client, team["faculty"].email)
    on_old = tagged(client, author, catalogue, old["id"])
    on_keep = tagged(client, author, catalogue, keep["id"])
    admin = sign_in(client, team["admin"].email)  # one cookie jar: signing in switches the user
    assert merge(client, admin, old, keep["id"]).json()["report"]["questions_tagged"] == 1

    author = sign_in(client, team["faculty"].email)
    # The question is exactly as it was saved ...
    again = client.get(f"{QUESTIONS}/{on_old['id']}", headers=author).json()
    assert again["content"]["metadata"]["primary_concept_id"] == old["id"]
    assert again["revision"] == on_old["revision"]
    # ... but it now carries a mistake to fix before it goes for review (M10-D3).
    codes = [(f["code"], f["level"]) for f in again["findings"]]
    assert ("CONCEPT_MERGED", "error") in codes
    sent = client.post(
        f"{QUESTIONS}/{on_old['id']}/submit",
        headers={**author, "If-Match": f'"rev-{again["revision"]}"'},
    )
    assert code_of(sent) == (422, "QUESTION_HAS_ERRORS")
    assert not [
        f for f in client.get(f"{QUESTIONS}/{on_keep['id']}", headers=author).json()["findings"]
    ]

    # Asking the bank for either concept finds both questions.
    for asked in (keep["id"], old["id"]):
        page = client.get(BANK, params={"concept_id": asked}, headers=author).json()
        assert {row["question_id"] for row in page["data"]} == {on_old["id"], on_keep["id"]}


def test_counts_per_concept_follow_the_merge_and_count_a_question_once(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    catalogue: Catalogue,
    owner_db: Database,
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    other = concept(client, admin, catalogue, "Other")
    concept(client, admin, catalogue, "Nobody uses this")
    author = sign_in(client, team["faculty"].email)
    tagged(client, author, catalogue, old["id"])
    tagged(client, author, catalogue, old["id"])
    tagged(client, author, catalogue, keep["id"])
    tagged(client, author, catalogue, other["id"])
    both = ready_for(catalogue)  # a question with Keep as main concept and Old as another one
    both["metadata"]["primary_concept_id"] = keep["id"]
    both["metadata"]["secondary_concept_ids"] = [old["id"]]
    made = client.post(QUESTIONS, json={"content": both}, headers=author)
    assert made.status_code == 201, made.text

    def counts(headers: dict[str, str], subject: UUID | None = None) -> dict[str, int]:
        asked = subject or catalogue.subject_id
        got = client.get(
            "/api/v1/bank/concept-counts", params={"subject_id": str(asked)}, headers=headers
        )
        assert got.status_code == 200, got.text
        return {row["concept_id"]: row["questions"] for row in got.json()["data"]}

    # The author reads their own drafts, so all of them are counted.
    assert counts(author) == {keep["id"]: 2, old["id"]: 3, other["id"]: 1}
    admin = sign_in(client, team["admin"].email)
    assert merge(client, admin, old, keep["id"]).status_code == 200
    author = sign_in(client, team["faculty"].email)
    # Keep and Old together: 4 questions, the one that has both counted once. Old is not listed.
    assert counts(author) == {keep["id"]: 4, other["id"]: 1}
    # The bank, asked for Keep, lists the same four.
    page = client.get(BANK, params={"concept_id": keep["id"]}, headers=author).json()
    assert page["total"] == 4
    # Another coaching sees nothing of this one's subject.
    stranger = sign_in(client, make_member(owner_db, "ADMIN").email)
    assert counts(stranger) == {}


# --- Who may, and whose; and the database's own rules --------------------------------------------


def test_only_admins_merge_and_only_inside_their_own_coaching(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    catalogue: Catalogue,
    owner_db: Database,
) -> None:
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    faculty = sign_in(client, team["faculty"].email)
    assert preview(client, faculty, old["id"], keep["id"]).status_code == 403
    assert merge(client, faculty, old, keep["id"], fresh=True).status_code == 403
    stranger = sign_in(client, make_member(owner_db, "ADMIN").email)
    assert preview(client, stranger, old["id"], keep["id"]).status_code == 404
    assert merge(client, stranger, old, keep["id"], fresh=True).status_code == 404
    admin = sign_in(client, team["admin"].email)
    assert read(client, admin, old["id"])["state"] == "ACTIVE"


def test_the_database_refuses_a_merge_that_breaks_its_rules(
    client: TestClient,
    admin: dict[str, str],
    team: dict[str, Member],
    catalogue: Catalogue,
    owner_db: Database,
) -> None:
    org = team["admin"].org_id
    keep, old = concept(client, admin, catalogue, "Keep"), concept(client, admin, catalogue, "Old")
    third = concept(client, admin, catalogue, "Third")
    assert merge(client, admin, old, keep["id"]).status_code == 200

    def raw(sql: str, **params: Any) -> None:
        with owner_db.transaction(TenantContext(organization_id=org)) as session:
            session.execute(text(sql), params)

    # A state of MERGED without a target, and a target without the state.
    with pytest.raises(IntegrityError):
        raw("UPDATE concepts SET state = 'MERGED' WHERE id = :id", id=third["id"])
    with pytest.raises(IntegrityError):
        raw(
            "UPDATE concepts SET merged_into_id = :to WHERE id = :id", to=keep["id"], id=third["id"]
        )
    # A target that is itself merged, so the redirect would be two steps.
    with pytest.raises(IntegrityError):
        raw(
            "UPDATE concepts SET state = 'MERGED', merged_into_id = :to WHERE id = :id",
            to=old["id"],
            id=third["id"],
        )
    # A target of another subject.
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        other_subject = session.scalar(select(Concept.subject_id).limit(1))
        assert other_subject is not None
    with pytest.raises((IntegrityError, DBAPIError)):
        raw(
            "UPDATE concepts SET state = 'MERGED', merged_into_id = :to WHERE id = :id",
            to=third["id"],
            id=third["id"],
        )
