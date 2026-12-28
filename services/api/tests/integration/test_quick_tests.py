"""M14 14i: draw, save and print a quick test. Invented questions only."""

import pytest
from fastapi.testclient import TestClient

from qbank.core.config import AppEnv, Settings
from tests.integration.conftest import Member, MigratedDatabase, make_member, sign_in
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

__all__ = ["catalogue", "client", "team"]

TESTS = "/api/v1/quick-tests"


@pytest.fixture
def settings(migrated_database: MigratedDatabase) -> Settings:
    return Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
        login_attempts_per_ip=10_000,
        login_attempts_per_email=10_000,
        feature_flags="test_builder",
    )


def publish(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, stem: str
) -> dict[str, object]:
    content = ready_for(catalogue)
    content["stem"] = [{"kind": "paragraph", "text": stem}]
    content["solution"] = [{"kind": "paragraph", "text": "Because it is so."}]
    made = ok(
        client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
    )
    return publish_through(client, team, made)


def ask(count: int, seed: int | None = 7, name: str = "Quick test") -> dict[str, object]:
    body: dict[str, object] = {"name": name, "per_type": {"SCQ": count}}
    if seed is not None:
        body["seed"] = seed
    return body


def test_the_same_seed_gives_the_same_paper_and_a_short_bank_is_said(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    for number in range(4):
        publish(client, team, catalogue, f"Invented question number {number} about boxes.")
    admin = as_(client, team, "admin")

    first = ok(client.post(f"{TESTS}/draw", json=ask(2), headers=admin))
    again = ok(client.post(f"{TESTS}/draw", json=ask(2), headers=admin))
    assert [p["code"] for p in first["picks"]] == [p["code"] for p in again["picks"]]
    assert len(first["picks"]) == 2
    assert first["seed"] == 7
    others = {
        tuple(
            p["code"]
            for p in ok(client.post(f"{TESTS}/draw", json=ask(2, s), headers=admin))["picks"]
        )
        for s in range(1, 8)
    }
    assert len(others) > 1  # another seed can give another paper

    short = client.post(f"{TESTS}/draw", json=ask(9), headers=admin)
    assert short.status_code == 422
    assert short.json()["error"]["code"] == "BANK_TOO_SMALL"
    assert short.json()["error"]["details"]["short"] == {"SCQ": 5}


def test_a_saved_test_prints_a_safe_paper_with_an_answer_key(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    publish(client, team, catalogue, "<script>alert(1)</script> Count the invented boxes.")
    publish(client, team, catalogue, "Another invented question about stacks.")
    admin = as_(client, team, "admin")

    saved = ok(client.post(TESTS, json=ask(2, name="Friday <b>drill</b>"), headers=admin))
    assert saved["total_minutes"] == 6
    assert [q["marks_correct"] for q in saved["questions"]] == [4, 4]
    assert ok(client.get(f"{TESTS}/{saved['id']}", headers=admin))["seed"] == 7
    assert [t["id"] for t in client.get(TESTS, headers=admin).json()] == [saved["id"]]

    page = client.get(f"{TESTS}/{saved['id']}/print", headers=admin)
    assert page.status_code == 200
    assert "<script>" not in page.text and "&lt;script&gt;" in page.text
    assert "Friday &lt;b&gt;drill&lt;/b&gt;" in page.text
    assert "Answer key" in page.text and "Solution 1" not in page.text
    assert "script-src" not in page.headers["content-security-policy"]
    assert "sandbox" in page.headers["content-security-policy"]
    assert (
        "Solution 1"
        in client.get(f"{TESTS}/{saved['id']}/print?solutions=true", headers=admin).text
    )


def test_a_test_is_private_to_its_coaching_and_off_until_the_flag_is_on(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    owner_db: object,
    settings: Settings,
) -> None:
    publish(client, team, catalogue, "Invented question for the first coaching.")
    admin = as_(client, team, "admin")
    saved = ok(client.post(TESTS, json=ask(1), headers=admin))

    stranger = make_member(owner_db, "OWNER")  # type: ignore[arg-type]
    outsider = sign_in(client, stranger.email)
    assert client.get(f"{TESTS}/{saved['id']}", headers=outsider).status_code == 404
    assert client.get(f"{TESTS}/{saved['id']}/print", headers=outsider).status_code == 404
    assert client.get(TESTS, headers=outsider).json() == []
    empty = client.post(f"{TESTS}/draw", json=ask(1), headers=outsider)
    assert empty.status_code == 422  # it never draws another coaching's question
    assert empty.json()["error"]["details"]["short"] == {"SCQ": 1}


def test_the_whole_group_is_404_while_the_flag_is_off(
    migrated_database: MigratedDatabase, owner_db: object
) -> None:
    from qbank.main import create_app

    off = Settings(
        app_env=AppEnv.TEST,
        database_url=migrated_database.app_url,
        session_cookie_secure=False,
    )
    with TestClient(create_app(off)) as client_off:
        member = make_member(owner_db, "OWNER")  # type: ignore[arg-type]
        headers = sign_in(client_off, member.email)
        assert client_off.get(TESTS, headers=headers).status_code == 404
        assert client_off.post(f"{TESTS}/draw", json=ask(1), headers=headers).status_code == 404


def test_a_question_that_cannot_be_printed_is_passed_over_not_a_reason_to_fail(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    publish(client, team, catalogue, r"Odd equation \(\frobnicate{x}\) in an invented question.")
    good = publish(client, team, catalogue, "A plain invented question about marbles.")
    admin = as_(client, team, "admin")

    one = ok(client.post(f"{TESTS}/draw", json=ask(1), headers=admin))
    assert [p["master_id"] for p in one["picks"]] == [good["id"]]
    two = client.post(f"{TESTS}/draw", json=ask(2), headers=admin)
    assert two.status_code == 422
    assert two.json()["error"]["details"]["short"] == {"SCQ": 1}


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
