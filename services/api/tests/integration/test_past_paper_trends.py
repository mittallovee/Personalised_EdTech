"""Q-04: chapter and concept weight per year, from published past-year questions."""

from typing import Any

from fastapi.testclient import TestClient

from qbank.core.db import Database
from tests.integration.conftest import Member, make_member, sign_in
from tests.integration.question_support import Catalogue, seed_exam
from tests.integration.test_bank_index import (  # the same team, catalogue and walk to publish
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

TRENDS = "/api/v1/bank/trends"
WORDINGS = {
    (2023, True): "A stone dropped from a tower reaches the ground after three seconds.",
    (2024, True): "Two trains moving on parallel tracks cross one another near a station.",
    (2024, False): "A cyclist accelerates uniformly from rest along a straight road.",
}


def past_paper(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    exam_id: Any,
    year: int,
    *,
    publish: bool = True,
    wording: str | None = None,
) -> None:
    content = ready_for(catalogue)
    content["metadata"] |= {"is_pyq": True, "exam_id": str(exam_id), "exam_year": year}
    content["stem"] = [{"kind": "paragraph", "text": wording or WORDINGS[year, publish]}]
    made = ok(
        client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
    )
    if publish:
        publish_through(client, team, made)


def trends(client: TestClient, headers: dict[str, str], **params: Any) -> dict[str, Any]:
    response = client.get(TRENDS, params=params, headers=headers)
    assert response.status_code == 200, response.text
    return dict(response.json())


def test_weight_per_year_counts_only_published_past_papers_of_one_exam(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    exam = seed_exam(owner_db, team["owner"].org_id)
    other_exam = seed_exam(owner_db, team["owner"].org_id, "NEET")
    past_paper(client, team, catalogue, exam, 2024)
    past_paper(client, team, catalogue, exam, 2023)
    past_paper(client, team, catalogue, exam, 2024, publish=False)
    past_paper(
        client,
        team,
        catalogue,
        other_exam,
        2024,
        wording="Find the focal length of a convex lens from the image it forms.",
    )

    found = trends(client, as_(client, team, "other"), exam_id=str(exam))

    assert found["years"] == [{"year": 2023, "questions": 1}, {"year": 2024, "questions": 1}]
    [chapter] = found["chapters"]
    assert (chapter["id"], chapter["name"]) == (str(catalogue.chapter_id), "Kinematics")
    assert chapter["counts"] == [{"year": 2023, "questions": 1}, {"year": 2024, "questions": 1}]
    assert [c["name"] for c in found["concepts"]] == ["Velocity"]
    assert (found["language"], found["languages"]) == ("en", ["en"])


def test_another_coaching_sees_none_of_it(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    exam = seed_exam(owner_db, team["owner"].org_id)
    past_paper(client, team, catalogue, exam, 2024)
    stranger = make_member(owner_db, "OWNER")

    found = trends(client, sign_in(client, stranger.email), exam_id=str(exam))

    assert (found["years"], found["chapters"], found["language"]) == ([], [], None)
