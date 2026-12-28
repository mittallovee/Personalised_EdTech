"""J-01: solutions that follow a paper. Invented questions only."""

from fastapi.testclient import TestClient

from tests.integration.conftest import Member
from tests.integration.question_support import Catalogue
from tests.integration.test_bank_index import (
    QUESTIONS,
    as_,
    catalogue,
    client,
    ok,
    publish_through,
    ready_for,
    team,
)
from tests.integration.test_quick_tests import TESTS, ask, settings

__all__ = ["catalogue", "client", "settings", "team"]


def test_a_missing_solution_is_said_in_both_downloads_with_solutions(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    content = ready_for(catalogue)
    content.pop("solution", None)
    author = as_(client, team, "author")
    made = ok(client.post(QUESTIONS, json={"content": content}, headers=author))
    publish_through(client, team, made)
    admin = as_(client, team, "admin")
    saved = ok(client.post(TESTS, json=ask(1), headers=admin))

    for query in ("solutions=true", "solutions_only=true"):
        page = client.get(f"{TESTS}/{saved['id']}/print?{query}", headers=admin).text
        assert "Solution 1</h2>" in page and "No solution yet." in page, query
