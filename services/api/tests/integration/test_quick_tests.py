"""M14 14i: draw, save and print a quick test. Invented questions only."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from qbank.core.config import AppEnv, Settings
from qbank.core.db import Database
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


def questions_of(
    client: TestClient, headers: dict[str, str], *master_ids: str
) -> list[dict[str, Any]]:
    response = client.post(
        f"{TESTS}/pattern/questions", json={"master_ids": list(master_ids)}, headers=headers
    )
    assert response.status_code == 200, response.text
    return list(response.json())


def test_the_preview_shows_only_published_questions_of_this_coaching(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue, owner_db: Database
) -> None:
    author = as_(client, team, "author")
    content = ready_for(catalogue)
    draft = ok(client.post(QUESTIONS, json={"content": content}, headers=author))
    assert questions_of(client, as_(client, team, "admin"), draft["id"]) == []

    published = publish_through(client, team, draft)
    (shown,) = questions_of(client, as_(client, team, "admin"), draft["id"])
    assert (shown["master_id"], shown["code"]) == (draft["id"], published["code"])
    assert shown["content"]["stem"] == content["stem"]
    assert shown["content"]["options"] == content["options"]
    assert shown["content"]["answer"] == content["answer"]
    assert "solution" not in shown["content"] and "metadata" not in shown["content"]
    assert shown["passage"] is None

    stranger = make_member(owner_db, "OWNER")
    assert questions_of(client, sign_in(client, stranger.email), draft["id"]) == []


def test_the_preview_keeps_the_order_asked_and_brings_the_passage(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    child = child_of_a_passage(client, team, catalogue, "A tower has four floors.", "How many?")
    plain = publish_through(
        client,
        team,
        ok(
            client.post(
                QUESTIONS,
                json={"content": ready_for(catalogue)},
                headers=as_(client, team, "author"),
            )
        ),
    )
    first, second = questions_of(client, as_(client, team, "admin"), plain["id"], child["id"])
    assert (first["master_id"], first["passage"]) == (plain["id"], None)
    assert second["passage"] == [{"kind": "paragraph", "text": "A tower has four floors."}]
    assert second["content"]["stem"] == [{"kind": "paragraph", "text": "How many?"}]


def child_of_a_passage(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    passage: str,
    stem: str,
    *,
    picture: str | None = None,
) -> dict[str, object]:
    """Publish a question that depends on a new passage whose only paragraph is ``passage``."""
    author = as_(client, team, "author")
    body: list[dict[str, str]] = [{"kind": "paragraph", "text": passage}]
    if picture:
        body.append({"kind": "image", "asset_id": picture, "alt_text": "A tower"})
    started = ok(
        client.post(
            "/api/v1/passages",
            json={"content": {"schema_version": 1, "title": "Tower", "body": body}},
            headers=author,
        )
    )
    saved = ok(
        client.post(
            f"/api/v1/passages/{started['id']}/checkpoints",
            headers={**author, "If-Match": f'"rev-{started["revision"]}"'},
        )
    )
    content = ready_for(catalogue)
    content["stem"] = [{"kind": "paragraph", "text": stem}]
    content["context"] = {"passage_revision_id": saved["latest_checkpoint"]["id"], "ordinal": 1}
    made = ok(client.post(QUESTIONS, json={"content": content}, headers=author))
    return publish_through(client, team, made)


def test_a_question_on_a_passage_is_printed_under_that_passage(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    child_of_a_passage(
        client, team, catalogue, "A stone falls from an <invented> tower.", "How long does it take?"
    )
    admin = as_(client, team, "admin")
    saved = ok(client.post(TESTS, json=ask(1), headers=admin))

    paper = client.get(f"{TESTS}/{saved['id']}/print", headers=admin).text

    assert "A stone falls from an &lt;invented&gt; tower." in paper
    assert paper.index("A stone falls") < paper.index("How long does it take?")


def test_a_question_whose_passage_cannot_be_printed_is_not_drawn(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    child_of_a_passage(client, team, catalogue, r"Cancel \(\cancel{x}\) first.", "What is left?")

    short = client.post(f"{TESTS}/draw", json=ask(1), headers=as_(client, team, "admin"))

    assert short.status_code == 422
    assert short.json()["error"]["code"] == "BANK_TOO_SMALL"


def test_a_passage_whose_picture_is_missing_is_not_drawn(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    gone = "00000000-0000-7000-8000-000000000001"
    child_of_a_passage(client, team, catalogue, "Look at the picture.", "What falls?", picture=gone)

    short = client.post(f"{TESTS}/draw", json=ask(1), headers=as_(client, team, "admin"))

    assert short.status_code == 422
    assert short.json()["error"]["code"] == "BANK_TOO_SMALL"


def test_a_test_saved_with_an_unprintable_passage_still_prints(
    client: TestClient,
    team: dict[str, Member],
    catalogue: Catalogue,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Tests saved before passages were printed never had their passage checked."""
    child_of_a_passage(client, team, catalogue, r"Cancel \(\cancel{x}\) first.", "What is left?")
    admin = as_(client, team, "admin")
    with monkeypatch.context() as before_the_check:
        before_the_check.setattr(
            "qbank.modules.quicktests.service.printable", lambda _s, _p, ids: set(ids)
        )
        saved = ok(client.post(TESTS, json=ask(1), headers=admin))

    page = client.get(f"{TESTS}/{saved['id']}/print", headers=admin)
    booklet = client.get(f"{TESTS}/{saved['id']}/print?solutions_only=true", headers=admin)

    assert page.status_code == 200, page.text
    assert "This passage could not be printed" in page.text and "What is left?" in page.text
    assert booklet.status_code == 200
