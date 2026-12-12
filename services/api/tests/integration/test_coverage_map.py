"""Q-02: published questions by concept, difficulty and format."""

from typing import Any

from fastapi.testclient import TestClient

from qbank.core.db import Database
from tests.integration.conftest import Member, make_member, sign_in
from tests.integration.question_support import Catalogue
from tests.integration.test_bank_index import (
    QUESTIONS,
    as_,
    catalogue,
    client,
    ok,
    publish_through,
    ready_for,
    settings,
    team,
)

__all__ = ["catalogue", "client", "settings", "team"]

COVERAGE = "/api/v1/bank/coverage"


def test_a_concept_counts_only_its_published_questions(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    headers = as_(client, team, "other")
    empty: dict[str, Any] = client.get(
        COVERAGE, params={"subject_id": str(catalogue.subject_id)}, headers=headers
    ).json()
    assert [c["name"] for c in empty["concepts"]] == ["Velocity"]
    assert empty["cells"] == []

    for stem, publish in (
        ("A stone falls from a tower for three seconds.", True),
        ("Two trains cross one another near a busy station.", False),
    ):
        content = ready_for(catalogue)
        content["stem"] = [{"kind": "paragraph", "text": stem}]
        made = ok(
            client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
        )
        if publish:
            publish_through(client, team, made)

    found = client.get(
        COVERAGE,
        params={"subject_id": str(catalogue.subject_id)},
        headers=as_(client, team, "other"),
    ).json()

    [cell] = found["cells"]
    assert (cell["concept_id"], cell["questions"]) == (str(catalogue.concept_id), 1)
    assert (cell["question_type"], found["language"]) == ("SCQ", "en")
    assert cell["difficulty"] == ready_for(catalogue)["metadata"]["difficulty"]


def test_another_coachings_subject_is_not_found(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    stranger = make_member(owner_db, "OWNER")
    response = client.get(
        COVERAGE,
        params={"subject_id": str(catalogue.subject_id)},
        headers=sign_in(client, stranger.email),
    )
    assert response.status_code == 404
