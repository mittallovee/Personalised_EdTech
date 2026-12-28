"""M14 14i: one question per family across the types of a quick test."""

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
from tests.integration.test_quick_tests import TESTS, ask, publish, settings

__all__ = ["catalogue", "client", "settings", "team"]


def test_two_types_of_one_question_are_never_both_on_a_test(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    """A variant is the same question; it may be of another type (L-06)."""
    single = publish(client, team, catalogue, "Count the invented boxes on the floor.")
    content = ready_for(catalogue, "INTEGER")
    author = as_(client, team, "author")
    path = f"{QUESTIONS}/{single['id']}/variant"
    variant = ok(client.post(path, json={"content": content}, headers=author))
    publish_through(client, team, variant)
    admin = as_(client, team, "admin")

    one = ok(client.post(f"{TESTS}/draw", json=ask(1), headers=admin))
    both = {"name": "Mixed", "per_type": {"SCQ": 1, "INTEGER": 1}, "seed": 3}
    short = client.post(f"{TESTS}/draw", json=both, headers=admin)

    assert len(one["picks"]) == 1
    assert short.status_code == 422, short.text
    assert short.json()["error"]["details"]["short"] == {"INTEGER": 1}
