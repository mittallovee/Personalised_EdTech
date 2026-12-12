"""Q-07: subjects route review items; long waits are flagged; admins see reviewer speed."""

from datetime import timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import text

from qbank.core.db import Database
from qbank.core.tenancy import TenantContext
from tests.integration.conftest import Member, make_member, sign_in
from tests.integration.question_support import Catalogue
from tests.integration.test_bank_index import (
    QUESTIONS,
    act,
    as_,
    catalogue,
    client,
    ok,
    ready_for,
    settings,
    team,
)

__all__ = ["catalogue", "client", "settings", "team"]

QUEUE = "/api/v1/review/queue"
REVIEWERS = "/api/v1/review/reviewers"


def submitted(client: TestClient, team: dict[str, Member], catalogue: Catalogue) -> dict[str, Any]:
    made = ok(
        client.post(
            QUESTIONS, json={"content": ready_for(catalogue)}, headers=as_(client, team, "author")
        )
    )
    return act(client, team, "author", made, "submit")


def put_subjects(
    client: TestClient, team: dict[str, Member], who: str, of: str, *subjects: Any
) -> Any:
    return client.put(
        f"{REVIEWERS}/{team[of].user_id}/subjects",
        json={"subject_ids": [str(s) for s in subjects]},
        headers=as_(client, team, who),
    )


def queue(client: TestClient, team: dict[str, Member], who: str, **params: Any) -> list[Any]:
    return list(ok(client.get(QUEUE, params=params, headers=as_(client, team, who)))["data"])


def test_my_subjects_narrows_the_queue_and_gives_no_permission(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    submitted(client, team, catalogue)
    org = team["owner"].org_id
    with owner_db.transaction(TenantContext(organization_id=org)) as session:
        session.execute(
            text(
                "INSERT INTO taxonomy_nodes (id, organization_id, kind, parent_id, parent_kind,"
                " name, name_key) VALUES (gen_random_uuid(), :org, 'SUBJECT', :klass, 'CLASS',"
                " 'Chemistry', 'chemistry')"
            ),
            {"org": org, "klass": catalogue.class_id},
        )
        other = session.execute(
            text(
                "SELECT id FROM taxonomy_nodes"
                " WHERE organization_id = :org AND name_key = 'chemistry'"
            ),
            {"org": org},
        ).scalar_one()

    assert len(queue(client, team, "qc", mine=True)) == 1  # none assigned yet: everything
    assert put_subjects(client, team, "admin", "qc", other).status_code == 204
    assert queue(client, team, "qc", mine=True) == []
    assert len(queue(client, team, "qc")) == 1  # the whole queue is still theirs to see
    assert put_subjects(client, team, "admin", "qc", catalogue.subject_id).status_code == 204
    assert len(queue(client, team, "qc", mine=True)) == 1

    assert put_subjects(client, team, "admin", "other", catalogue.subject_id).status_code == 204
    refused = client.get(QUEUE, params={"mine": True}, headers=as_(client, team, "other"))
    assert refused.status_code == 403


def test_long_waits_are_flagged_and_admins_see_speed(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    question = submitted(client, team, catalogue)
    [row] = queue(client, team, "qc")
    assert row["overdue"] is False
    with owner_db.transaction(TenantContext(organization_id=team["owner"].org_id)) as session:
        session.execute(
            text(
                "UPDATE question_versions SET state_changed_at = state_changed_at - :ago"
                " WHERE master_id = :id"
            ),
            {"ago": timedelta(days=4), "id": question["id"]},
        )
    [row] = queue(client, team, "qc")
    assert row["overdue"] is True

    act(client, team, "qc", question, "pass-qc")
    found = ok(client.get(REVIEWERS, headers=as_(client, team, "admin")))["data"]
    [qc] = [r for r in found if r["user_id"] == str(team["qc"].user_id)]
    assert qc["decisions"] == 1
    assert 0 <= qc["median_hours"] < 1
    assert client.get(REVIEWERS, headers=as_(client, team, "qc")).status_code == 403


def test_assignments_stay_inside_the_coaching(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    stranger = make_member(owner_db, "OWNER")
    headers = sign_in(client, stranger.email)
    response = client.put(
        f"{REVIEWERS}/{team['qc'].user_id}/subjects",
        json={"subject_ids": [str(catalogue.subject_id)]},
        headers=headers,
    )
    assert response.status_code == 404
    assert client.get(REVIEWERS, headers=headers).json()["data"] == []
