"""Q-01: two models solve a question; a disagreement with the key goes to reviewers."""

from typing import Any

from fastapi.testclient import TestClient

from tests.integration.ai_support import QUESTIONS, World, world
from tests.integration.conftest import make_member, sign_in
from tests.integration.test_ai_solve_verify import content_of, solved

__all__ = ["world"]

CHECKS = "/api/v1/answer-checks"


def check(world: World, *model_ids: Any) -> Any:
    return world.client.post(
        f"{QUESTIONS}/{world.question['id']}/answer-checks",
        json={"model_ids": [str(m) for m in model_ids]},
        headers=world.author_headers,
    )


def key_of(world: World) -> str:
    return str(content_of(world)["answer"]["option_id"])


def other_than(option: str) -> str:
    return "A" if option != "A" else "B"


def reviewer(world: World) -> tuple[TestClient, dict[str, str]]:
    client = TestClient(world.client.app)
    return client, sign_in(client, world.admin.email)


def test_two_models_that_agree_leave_nothing_to_review(world: World) -> None:
    second = world.add_model("fake-large")
    key = key_of(world)
    world.provider.script.extend([solved(key), solved(key)])
    before = content_of(world)

    response = check(world, world.first_model, second)

    assert response.status_code == 201, response.text
    assert response.json()["outcome"] == "AGREES"
    assert [a["model"] for a in response.json()["answers"]] == ["fake-small", "fake-large"]
    assert content_of(world) == before
    assert all('"answer":' not in call.user for _, call in world.provider.calls)  # never sent
    client, headers = reviewer(world)
    assert client.get(CHECKS, headers=headers).json()["data"] == []


def test_a_disagreement_is_listed_until_a_reviewer_closes_it(world: World) -> None:
    second = world.add_model("fake-large")
    key = key_of(world)
    world.provider.script.extend([solved(key), solved(other_than(key))])
    made = check(world, world.first_model, second).json()
    assert made["outcome"] == "DISAGREES"

    client, headers = reviewer(world)
    [listed] = client.get(CHECKS, headers=headers).json()["data"]
    assert (listed["id"], listed["question_changed"]) == (made["id"], False)

    # The author is not a reviewer: they can neither list nor close it.
    assert world.client.get(CHECKS, headers=world.author_headers).status_code == 403
    headers = sign_in(client, world.admin.email)
    closed = client.post(
        f"{CHECKS}/{made['id']}/resolve", json={"note": "The key is right."}, headers=headers
    )
    assert closed.status_code == 200, closed.text
    assert client.get(CHECKS, headers=headers).json()["data"] == []
    again = client.post(f"{CHECKS}/{made['id']}/resolve", json={"note": "x"}, headers=headers)
    assert again.status_code == 409


def test_the_same_model_twice_is_refused_before_anything_is_paid_for(world: World) -> None:
    response = check(world, world.first_model, world.first_model)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "AI_CHECK_NEEDS_TWO_MODELS"
    assert world.provider.calls == []


def test_another_coaching_cannot_see_or_close_it(world: World) -> None:
    second = world.add_model("fake-large")
    world.provider.script.extend([solved(other_than(key_of(world))), solved(key_of(world))])
    made = check(world, world.first_model, second).json()

    stranger = make_member(world.owner_db, "OWNER")
    client = TestClient(world.client.app)
    headers = sign_in(client, stranger.email)

    assert client.get(CHECKS, headers=headers).json()["data"] == []
    response = client.post(f"{CHECKS}/{made['id']}/resolve", json={"note": "x"}, headers=headers)
    assert response.status_code == 404
