"""Q-08: a template numerical makes versions with worked-out answers."""

from typing import Any

from fastapi.testclient import TestClient

from qbank.core.db import Database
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

TEMPLATE: dict[str, Any] = {
    "variables": [
        {"name": "u", "minimum": "2", "maximum": "10", "step": "1"},
        {"name": "t", "minimum": "1", "maximum": "5", "step": "1"},
    ],
    "formula": "u * t",
}


def make_template(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> dict[str, Any]:
    content = ready_for(catalogue, "NUMERICAL")
    content["stem"] = [{"kind": "paragraph", "text": "At [[u]] m/s for [[t]] s, how far?"}]
    content["solution"] = [{"kind": "paragraph", "text": "[[u]] x [[t]] = [[answer]] m."}]
    return ok(
        client.post(QUESTIONS, json={"content": content}, headers=as_(client, team, "author"))
    )


def test_versions_have_their_own_values_and_answers(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    question = make_template(client, team, catalogue)
    url = f"{QUESTIONS}/{question['id']}/template"
    headers = as_(client, team, "author")
    assert client.get(url, headers=headers).json() == {"template": None}
    assert client.put(url, json=TEMPLATE, headers=headers).status_code == 200

    ask = {"count": 4, "seed": 7}
    preview = client.post(f"{url}/versions", json=ask, headers=headers).json()["versions"]
    made = client.post(f"{url}/versions", json={**ask, "create": True}, headers=headers).json()

    assert [v["values"] for v in preview] == [v["values"] for v in made["versions"]]
    assert len({(v["values"]["u"], v["values"]["t"]) for v in preview}) == 4
    for version in made["versions"]:
        u, t = int(version["values"]["u"]), int(version["values"]["t"])
        assert version["answer"] == f"{u * t}.00"
        draft = ok(client.get(f"{QUESTIONS}/{version['question_id']}", headers=headers))
        assert draft["content"]["answer"] == {"mode": "exact", "value": f"{u * t}.00"}
        assert "[[" not in str(draft["content"])
        act(client, team, "author", draft, "submit")  # a version is a finished question


def test_the_template_itself_cannot_be_sent_for_review(
    client: TestClient, team: dict[str, Member], catalogue: Catalogue
) -> None:
    question = make_template(client, team, catalogue)
    codes = [f["code"] for f in question["findings"]]
    assert "TEMPLATE_PLACEHOLDER" in codes


def test_a_bad_formula_and_another_coaching_are_refused(
    client: TestClient, owner_db: Database, team: dict[str, Member], catalogue: Catalogue
) -> None:
    question = make_template(client, team, catalogue)
    url = f"{QUESTIONS}/{question['id']}/template"
    headers = as_(client, team, "author")
    response = client.put(url, json={**TEMPLATE, "formula": "u * v"}, headers=headers)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "TEMPLATE_INVALID"

    stranger = make_member(owner_db, "OWNER")
    assert client.get(url, headers=sign_in(client, stranger.email)).status_code == 404
