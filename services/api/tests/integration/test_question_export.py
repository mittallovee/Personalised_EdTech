"""Q-06: published questions as HTML with inline MathML."""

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
from tests.integration.test_quick_tests import child_of_a_passage

__all__ = ["catalogue", "client", "settings", "team"]

EXPORT = "/api/v1/questions/export/qbg"


def make(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    stem: str,
    *,
    publish: bool = True,
) -> dict[str, Any]:
    content = ready_for(catalogue)
    content["stem"] = [{"kind": "paragraph", "text": stem}]
    content["solution"] = [{"kind": "equation", "format": "latex", "source": r"\frac{4}{2}=2"}]
    made = ok(
        client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
    )
    return publish_through(client, team, made) if publish else made


def export(client: TestClient, headers: dict[str, str], *questions: dict[str, Any]) -> Any:
    ids = [q["id"] for q in questions]
    return client.post(EXPORT, json={"question_ids": ids}, headers=headers)


def test_each_question_is_followed_by_its_solution_with_mathml(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    first = make(client, team, catalogue, r"Find \(x^{2}\) when <b>x</b> is two.")
    second = make(client, team, catalogue, "A car brakes uniformly on a straight road today.")

    response = export(client, as_(client, team, "admin"), first, second)

    assert response.status_code == 200, response.text
    page = response.text
    assert response.headers["content-disposition"].startswith("attachment")
    assert "<msup><mi>x</mi><mn>2</mn></msup>" in page
    assert "<mfrac><mn>4</mn><mn>2</mn></mfrac>" in page
    assert "&lt;b&gt;x&lt;/b&gt;" in page  # typed markup stays text
    assert "<script" not in page and " data-" not in page
    order = [page.index(f'id="{anchor}"') for anchor in ("q1", "s1", "q2", "s2")]
    assert order == sorted(order)
    assert "Correct Answer:" in page


def test_a_question_on_a_passage_is_exported_with_it(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    child = child_of_a_passage(client, team, catalogue, "A stone falls.", "How long does it take?")

    page = export(client, as_(client, team, "admin"), child).text

    assert page.index("A stone falls.") < page.index("How long does it take?")


def test_nothing_is_written_when_one_cannot_be(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    good = make(client, team, catalogue, "A ball is thrown upward from the roof of a building.")
    bad = make(client, team, catalogue, r"Evaluate \(\unknown{y}\) for the given circuit.")
    draft = make(client, team, catalogue, "A third question kept as a draft.", publish=False)

    response = export(client, as_(client, team, "admin"), good, bad, draft)

    assert response.status_code == 422, response.text
    error = response.json()["error"]
    assert error["code"] == "EXPORT_REFUSED"
    assert [p["code"] for p in error["details"]["problems"]] == [bad["code"], draft["code"]]


def test_only_admins_of_that_coaching_may_export(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    question = make(client, team, catalogue, "A spring is compressed by a small block.")

    assert export(client, as_(client, team, "author"), question).status_code == 403
    stranger = make_member(owner_db, "OWNER")
    assert export(client, sign_in(client, stranger.email), question).status_code == 404
