# ruff: noqa: F811  - the fixtures are imported by name from the extras tests, as pytest needs
"""M14 14j (L-02): flags and extras in the bank's own list.

Admins and the Owner can narrow the bank by a label, a note or a flag, see each question's flags,
and count the flags in use. Faculty get a 403 for the filters and see no flags at all. Another
coaching's flags are never counted.
"""

from typing import Any

from fastapi.testclient import TestClient

from tests.integration.conftest import Member, sign_in
from tests.integration.test_question_extras import (  # noqa: F401 (fixtures used by name)
    client,
    put,
    settings,
    start,
    team,
    three,
)

BANK = "/api/v1/bank/questions"


def _bank(client: TestClient, member: Member, query: str = "") -> Any:
    return client.get(f"{BANK}?{query}", headers=sign_in(client, member.email))


def _codes(response: Any) -> set[str]:
    assert response.status_code == 200, response.text
    return {row["code"] for row in response.json()["data"]}


def test_the_bank_filters_by_flag_and_label_and_shows_each_rows_flags(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    one, two, none = (q["code"] for q in three)
    admin = team["admin"]
    assert _codes(_bank(client, admin, "flag=no_answer")) == {two}
    assert _codes(_bank(client, admin, "no_flag=no_answer")) >= {one, none}
    assert _codes(_bank(client, admin, "extra=calc.use:HIGH")) == {one}
    assert _codes(_bank(client, admin, "has_extra=calc.use&question_type=SCQ")) == {one, two}
    found = _bank(client, admin, "has_extra=calc.use&q=the").json()  # with a search too
    assert {row["code"] for row in found["data"]} <= {one, two}

    rows = {row["code"]: row for row in _bank(client, admin).json()["data"]}
    assert rows[two]["flags"] == [{"name": "no_answer", "blocking": True}]
    assert rows[one]["flags"] == [{"name": "tags_unreviewed", "blocking": False}]
    assert rows[none]["flags"] == []

    counts = client.get("/api/v1/bank/flags", headers=sign_in(client, admin.email))
    assert counts.status_code == 200, counts.text
    assert counts.json()["data"] == [
        {"name": "no_answer", "questions": 1, "blocking": 1},
        {"name": "tags_unreviewed", "questions": 1, "blocking": 0},
    ]


def test_faculty_neither_filter_by_flags_nor_see_them(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    faculty = team["faculty"]
    assert _bank(client, faculty, "flag=no_answer").status_code == 403
    assert _bank(client, faculty, "extra=calc.use:HIGH").status_code == 403
    plain = _bank(client, faculty)
    assert plain.status_code == 200 and all(row["flags"] == [] for row in plain.json()["data"])
    counts = client.get("/api/v1/bank/flags", headers=sign_in(client, faculty.email))
    assert counts.status_code == 403
    unknown = _bank(client, team["admin"], "has_extra=calc.usage")
    assert (unknown.status_code, unknown.json()["error"]["code"]) == (422, "EXTRA_KEY_UNKNOWN")


def test_another_coaching_counts_none_of_these_flags(
    client: TestClient, team: dict[str, Member], three: list[dict[str, Any]]
) -> None:
    stranger = team["stranger"]
    question = start(client, stranger)["question"]
    put(client, stranger, question, "flag.no_answer", {"blocking": True})
    counts = client.get("/api/v1/bank/flags", headers=sign_in(client, stranger.email)).json()
    assert counts["data"] == [{"name": "no_answer", "questions": 1, "blocking": 1}]
    assert _codes(_bank(client, stranger, "flag=tags_unreviewed")) == set()
